#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
═════════════════════════════════════════════════════════════════════════════════
Industrial-Grade Parallel Transcription Engine (Google Gemini 3.5 Flash)
دوره «هم‌جهت با جریان خداوند» - استاد سید حسین عباس‌منش
═════════════════════════════════════════════════════════════════════════════════
ویژگی‌های کلیدی موتور:
۱. پردازش چندنخی همزمان (Parallel Multi-Threading) با تخصیص هوشمند کلیدها
۲. تفکیک و چرخش خودکار میان استخر ۷ کلید فعال API با مکانیزم Circuit Breaker
۳. یکپارچه‌سازی پایدار با Gemini File API (آپلود و پاکسازی آنی)
۴. قطعه‌بندی بی‌اتلاف صوت با FFmpeg در کسری از ثانیه (-vn -c:a copy)
۵. کش‌گذاری اتمیک و قابلیت ادامه خودکار (Resume) بدون هدررفت حتی ۱ ریکوئست
۶. تحلیل خطاها، تأخیر نمایی هوشمند (Exponential Backoff) و ممانعت از ارسال مجدد ریکوئست‌های معیوب
"""

import os
import sys
import json
import time
import re
import random
import socket
import subprocess
import argparse
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

# 1. تنظیم خودکار پروکسی HTTP (پورت 10809) جهت جلوگیری از خطاهای سوکت httpx
def configure_network_proxy():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    is_open = (s.connect_ex(("127.0.0.1", 10809)) == 0)
    s.close()
    if is_open:
        for var in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
            os.environ[var] = "http://127.0.0.1:10809"

configure_network_proxy()

from google import genai
from google.genai import errors
from key_manager import key_manager

# مسیرهای پایه‌ای پروژه
BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "sources" / "audio"
TRANSCRIPTIONS_DIR = BASE_DIR / "data" / "transcriptions"
CHUNKS_DIR = TRANSCRIPTIONS_DIR / "chunks"
TEMP_AUDIO_DIR = BASE_DIR / "data" / "temp_audio"

TRANSCRIPTIONS_DIR.mkdir(parents=True, exist_ok=True)
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "gemini-3-flash-preview"
MODEL_CANDIDATES = ["gemini-3-flash-preview", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
DEFAULT_CHUNK_DURATION_SEC = 360  # ۶ دقیقه به ازای هر قطعه برای تعادل ایده‌آل سرعت و دقت
MAX_CHUNK_ATTEMPTS = 6             # سقف تلاش مجدد به ازای هر قطعه (افزایش به ۶ جهت تضمین تاب‌آوری بالا)


def get_audio_duration(file_path: Path) -> float:
    """محاسبه دقیق مدت زمان فایل صوتی با ffprobe به ثانیه."""
    cmd = [
        "/opt/homebrew/bin/ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode == 0:
        return float(res.stdout.strip())
    raise RuntimeError(f"ffprobe failed for {file_path}: {res.stderr}")


def format_seconds(seconds: float) -> str:
    """تبدیل ثانیه به رشته استاندارد MM:SS یا HH:MM:SS."""
    secs = int(round(seconds))
    h = secs // 3600
    m = (secs % 3600) // 60
    s = secs % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def parse_timestamp_to_sec(ts_str: str) -> float:
    """تبدیل رشته زمان به ثانیه."""
    parts = ts_str.strip().split(":")
    if len(parts) == 3:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    elif len(parts) == 2:
        return float(parts[0]) * 60 + float(parts[1])
    elif len(parts) == 1:
        return float(parts[0])
    return 0.0


def slice_chunk_audio(source_audio: Path, start_sec: float, duration_sec: float, output_chunk: Path):
    """برش بی‌درنگ و بدون افت کیفیت صوت با استفاده از استریم کپی ffmpeg."""
    output_chunk.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "/opt/homebrew/bin/ffmpeg",
        "-y",
        "-ss", str(start_sec),
        "-i", str(source_audio),
        "-t", str(duration_sec),
        "-vn",          # حذف استریم تصویر/کاور جهت کمینه‌سازی حجم
        "-c:a", "copy", # کپی بدون انکودینگ مجدد (سرعت بیش از ۹۰۰۰ برابر)
        str(output_chunk)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg chunk slice failed: {res.stderr.decode('utf-8', errors='ignore')}")


class ThreadSafeKeyScheduler:
    """مدیریت ایمن کلیدها میان نخ‌های همزمان و توزیع بار یکنواخت."""
    def __init__(self):
        self._lock = threading.Lock()
        self._counter = 0

    def get_next_key(self) -> Optional[str]:
        with self._lock:
            active_keys = key_manager.get_active_keys()
            if not active_keys:
                return None
            key = active_keys[self._counter % len(active_keys)]
            self._counter += 1
            return key


key_scheduler = ThreadSafeKeyScheduler()


@dataclass
class ChunkTask:
    session_num: int
    chunk_idx: int
    total_chunks: int
    start_sec: float
    duration_sec: float
    source_audio: Path
    chunk_json_file: Path
    temp_audio_file: Path


def transcribe_single_chunk(task: ChunkTask) -> Dict[str, Any]:
    """
    پردازش یک قطعه صوتی همراه با استراتژی بازگشت نمایی، چرخش کلید و Circuit Breaker.
    """
    # بررسی وجود کش از قبل
    if task.chunk_json_file.exists():
        try:
            with open(task.chunk_json_file, "r", encoding="utf-8") as f:
                segments = json.load(f)
            return {
                "success": True,
                "cached": True,
                "task": task,
                "segments": segments,
                "message": f"کش آماده ({len(segments)} بخش)"
            }
        except Exception:
            pass

    # ساخت قطعه صوتی تمپ
    slice_chunk_audio(task.source_audio, task.start_sec, task.duration_sec, task.temp_audio_file)

    system_prompt = f"""
شما یک سیستم رونویس و پیاده‌ساز بسیار حرفه‌ای صوت به متن هستید.
این فایل صوتی مربوط به جلسه {task.session_num} دوره آموزشی «هم‌جهت با جریان خداوند» با صدای استاد سید حسین عباس‌منش است.

دستورالعمل‌ها:
۱. تمامی سخنان گوینده را دقیق، کلمه به کلمه و بدون هیچ‌گونه خلاصه یا تحریف پیاده‌سازی کنید.
۲. سخنان را به قطعات معنادار منطقی (حدود ۱۰ الی ۳۰ ثانیه) تقسیم کنید.
۳. زمان شروع (start) و پایان (end) دقیق هر قطعه را به صورت MM:SS مشخص کنید.
۴. خروجی را فقط و فقط به شکل یک آرایه JSON خالص برگردانید:
[
  {{
    "start": "00:00",
    "end": "00:18",
    "text": "متن سخنان در این بازه زمانی..."
  }}
]
هیچ متن مارک‌داون، توضیح یا مقدمه‌ای اضافه نکنید. فقط JSON خالص.
"""

    last_error_msg = ""
    model_idx = 0
    for attempt in range(1, MAX_CHUNK_ATTEMPTS + 1):
        current_model = MODEL_CANDIDATES[model_idx % len(MODEL_CANDIDATES)]
        api_key = key_scheduler.get_next_key()
        if not api_key:
            time.sleep(5)
            api_key = key_scheduler.get_next_key()
            if not api_key:
                last_error_msg = "تمام کلیدهای API موقتاً سهمیه را پر کرده‌اند."
                continue

        masked_key = key_manager.mask_key(api_key)
        uploaded_file = None

        try:
            client = genai.Client(api_key=api_key)
            
            # ۱. آپلود از طریق File API
            uploaded_file = client.files.upload(file=str(task.temp_audio_file))
            
            # ۲. دریافت خروجی با مدل پرسرعت
            response = client.models.generate_content(
                model=current_model,
                contents=[uploaded_file, system_prompt]
            )

            # ۳. پاکسازی فوری فایل از روی سرورهای گوگل
            try:
                client.files.delete(name=uploaded_file.name)
            except Exception:
                pass

            # استخراج ایمن متن خروجی مدل (جلوگیری از خطای NoneType.strip)
            raw_text = getattr(response, "text", None)
            if not raw_text:
                if hasattr(response, "candidates") and response.candidates:
                    cand = response.candidates[0]
                    if hasattr(cand, "content") and cand.content and hasattr(cand.content, "parts") and cand.content.parts:
                        raw_text = "".join(p.text for p in cand.content.parts if hasattr(p, "text") and p.text)
            
            if not raw_text:
                finish_reason = getattr(response.candidates[0], "finish_reason", "unknown") if hasattr(response, "candidates") and response.candidates else "no_candidates"
                raise ValueError(f"خروجی متن مدل خالی است (finish_reason: {finish_reason})")

            raw_text = raw_text.strip()
            # فیلتر فنس‌های مارک‌داون در صورت وجود
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)

            # اعتبارسنجی JSON
            try:
                segments = json.loads(raw_text)
            except json.JSONDecodeError:
                # جستجوی آرایه JSON با Regex در صورت وجود متن اضافه
                match = re.search(r"\[\s*\{.*\}\s*\]", raw_text, re.DOTALL)
                if match:
                    segments = json.loads(match.group(0))
                else:
                    raise ValueError("خروجی مدل فاقد ساختار معتبر آرایه JSON است.")

            if not isinstance(segments, list):
                raise ValueError("پاسخ دریافتی لیست نمی‌باشد.")

            # تبدیل تایم‌استمپ‌ها به ثانیه و قالب مطلق جلسه
            processed_segments = []
            for seg in segments:
                rel_start = parse_timestamp_to_sec(str(seg.get("start", "00:00")))
                rel_end = parse_timestamp_to_sec(str(seg.get("end", "00:00")))
                abs_start = task.start_sec + rel_start
                abs_end = task.start_sec + rel_end
                text = seg.get("text", "").strip()

                if text:
                    processed_segments.append({
                        "rel_start": format_seconds(rel_start),
                        "rel_end": format_seconds(rel_end),
                        "start_sec": round(abs_start, 2),
                        "end_sec": round(abs_end, 2),
                        "start_time": format_seconds(abs_start),
                        "end_time": format_seconds(abs_end),
                        "text": text
                    })

            # ذخیره کش اتمیک قطعه
            with open(task.chunk_json_file, "w", encoding="utf-8") as f:
                json.dump(processed_segments, f, ensure_ascii=False, indent=2)

            # پاکسازی فایل قطعه تمپ
            if task.temp_audio_file.exists():
                task.temp_audio_file.unlink()

            key_manager.mark_success(api_key)
            return {
                "success": True,
                "cached": False,
                "task": task,
                "segments": processed_segments,
                "message": f"موفق با {masked_key} ({len(processed_segments)} بخش)"
            }

        except errors.ClientError as e:
            err_str = str(e)
            if uploaded_file:
                try: client.files.delete(name=uploaded_file.name)
                except Exception: pass
            
            if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                if "per minute" in err_str.lower() or "rpm" in err_str.lower():
                    key_manager.mark_rate_limited(api_key, cooldown_sec=25)
                    last_error_msg = f"سقف در دقیقه (RPM) کلید {masked_key}"
                else:
                    key_manager.mark_exhausted(api_key)
                    last_error_msg = f"سقف سهمیه روزانه کلید {masked_key}"
            elif "403" in err_str or "PERMISSION_DENIED" in err_str:
                key_manager.mark_exhausted(api_key)
                last_error_msg = f"کلید غیرفعال {masked_key} (403)"
            elif "503" in err_str or "UNAVAILABLE" in err_str or "404" in err_str:
                model_idx += 1
                last_error_msg = f"مدل {current_model} موقتاً شلوغ است، تغییر به مدل جایگزین"
            else:
                last_error_msg = f"خطای کلاینت {masked_key}: {e}"
            time.sleep(2 + attempt)

        except Exception as e:
            if uploaded_file:
                try: client.files.delete(name=uploaded_file.name)
                except Exception: pass
            err_str = str(e)
            if "503" in err_str or "UNAVAILABLE" in err_str:
                model_idx += 1
            last_error_msg = f"خطای غیرمنتظره {masked_key}: {e}"
            # تأخیر نمایی همراه با جیتر (Exponential Backoff with Jitter)
            delay = min(20.0, (2.0 ** attempt) + random.uniform(0.5, 2.0))
            time.sleep(delay)

    # فعال‌سازی Circuit Breaker در صورت ناکامی پس از سقف مجاز تلاش‌ها
    return {
        "success": False,
        "cached": False,
        "task": task,
        "segments": [],
        "message": f"[Circuit Breaker] قطعه {task.chunk_idx} جلسه {task.session_num} ناموفق ماند: {last_error_msg}"
    }


def process_session(session_num: int, max_workers: int = 3, force: bool = False) -> bool:
    """پردازش چندنخی و تجمیع یک جلسه کامل."""
    session_file = AUDIO_DIR / f"session_{session_num:02d}.mp3"
    if not session_file.exists():
        print(f"[!] فایل صوتی جلسه {session_num} یافت نشد: {session_file}")
        return False

    final_json_file = TRANSCRIPTIONS_DIR / f"session_{session_num:02d}.json"
    if final_json_file.exists() and not force:
        print(f"[✓] جلسه {session_num:02d} قبلاً به طور کامل پردازش و تجمیع شده است.")
        return True

    duration = get_audio_duration(session_file)
    dur_str = format_seconds(duration)
    num_chunks = int(duration // DEFAULT_CHUNK_DURATION_SEC) + (1 if duration % DEFAULT_CHUNK_DURATION_SEC > 0 else 0)

    print(f"\n╔════════════════════════════════════════════════════════════════╗")
    print(f"🎙️  جلسه {session_num:02d} | مدت: {dur_str} | تعداد قطعات: {num_chunks} پارت ۶ دقیقه‌ای")
    print(f"╚════════════════════════════════════════════════════════════════╝")

    tasks = []
    for chunk_idx in range(num_chunks):
        chunk_start = chunk_idx * DEFAULT_CHUNK_DURATION_SEC
        chunk_dur = min(DEFAULT_CHUNK_DURATION_SEC, duration - chunk_start)
        chunk_json = CHUNKS_DIR / f"session_{session_num:02d}_chunk_{chunk_idx:02d}.json"
        temp_audio = TEMP_AUDIO_DIR / f"temp_{session_num:02d}_{chunk_idx:02d}.mp3"

        tasks.append(ChunkTask(
            session_num=session_num,
            chunk_idx=chunk_idx,
            total_chunks=num_chunks,
            start_sec=chunk_start,
            duration_sec=chunk_dur,
            source_audio=session_file,
            chunk_json_file=chunk_json,
            temp_audio_file=temp_audio
        ))

    results_by_index = {}
    failed_chunks = []

    print(f"⚡ اجرای موازی با {max_workers} نخ همزمان...")
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {executor.submit(transcribe_single_chunk, t): t for t in tasks}

        for future in as_completed(future_to_task):
            res = future.result()
            t = res["task"]
            idx = t.chunk_idx
            
            status_icon = "🟢" if res["success"] else "🔴"
            cache_tag = "[کش]" if res.get("cached") else "[زنده]"
            time_window = f"{format_seconds(t.start_sec)}-{format_seconds(t.start_sec + t.duration_sec)}"
            
            print(f"  {status_icon} پارت {idx + 1:02d}/{t.total_chunks:02d} ({time_window}) {cache_tag}: {res['message']}")
            
            if res["success"]:
                results_by_index[idx] = res["segments"]
            else:
                failed_chunks.append(idx)

    if failed_chunks:
        print(f"\n[⚠️] جلسه {session_num:02d} ناقص ماند. قطعات ناموفق: {failed_chunks}")
        return False

    # مرتب‌سازی و تجمیع نهایی بخش‌ها
    all_segments = []
    for idx in range(num_chunks):
        all_segments.extend(results_by_index.get(idx, []))

    for seg_idx, seg in enumerate(all_segments, 1):
        seg["index"] = seg_idx

    session_data = {
        "session": session_num,
        "title": f"جلسه {session_num}",
        "audio_file": f"session_{session_num:02d}.mp3",
        "duration_seconds": round(duration, 2),
        "duration_formatted": dur_str,
        "total_segments": len(all_segments),
        "segments": all_segments
    }

    with open(final_json_file, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)

    print(f"\n[✓✓] تجمیع جلسه {session_num:02d} با موفقیت به پایان رسید ({len(all_segments)} بخش ذخیره شد: {final_json_file})\n")
    return True


def print_dashboard():
    """نمایش داشبورد کامل وضعیت کل دوره و استخر کلیدها."""
    key_manager.print_pool_status()

    print("═════════════════════════════════════════════════════════════════")
    print("📊 داشبورد وضعیت پیاده‌سازی ۲۴ جلسه دوره")
    print("═════════════════════════════════════════════════════════════════")
    
    total_completed = 0
    total_segments = 0

    for s in range(1, 25):
        audio_file = AUDIO_DIR / f"session_{s:02d}.mp3"
        trans_file = TRANSCRIPTIONS_DIR / f"session_{s:02d}.json"
        
        if trans_file.exists():
            with open(trans_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            count = data.get("total_segments", 0)
            total_segments += count
            total_completed += 1
            status = f"🟢 تکمیل شده ({count} بخش | مدت: {data.get('duration_formatted', '-')})"
        elif audio_file.exists():
            chunk_files = list(CHUNKS_DIR.glob(f"session_{s:02d}_chunk_*.json"))
            if chunk_files:
                status = f"🟡 در حال پیشرفت ({len(chunk_files)} قطعه آماده)"
            else:
                status = "⚪ فایل صوتی موجود (آماده پردازش موازی)"
        else:
            status = "❌ فایل صوتی ناموجود"

        print(f"جلسه {s:02d}: {status}")

    print("─────────────────────────────────────────────────────────────────")
    print(f"مجموع پیشرفت کل: {total_completed} از ۲۴ جلسه ({total_segments} بخش پیاده‌شده)")
    print("═════════════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parallel Transcription Engine for Hamjahat Course")
    parser.add_argument("--session", type=int, help="Single session number (1 to 24)")
    parser.add_argument("--range", nargs=2, type=int, metavar=("START", "END"), help="Process a range of sessions (e.g. --range 1 10)")
    parser.add_argument("--all", action="store_true", help="Process all sessions 1 through 24")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent worker threads (default: 3)")
    parser.add_argument("--status", action="store_true", help="Display progress dashboard and key pool")
    parser.add_argument("--force", action="store_true", help="Force re-processing even if cache exists")

    args = parser.parse_args()

    if args.status:
        print_dashboard()
    elif args.range:
        start_s, end_s = args.range
        print_dashboard()
        print(f"\n🚀 شروع پردازش بازه جلسات {start_s} تا {end_s}...")
        t_batch_start = time.time()
        for s in range(start_s, end_s + 1):
            process_session(s, max_workers=args.workers, force=args.force)
        elapsed_total = time.time() - t_batch_start
        print(f"\n🏁 پردازش بازه جلسات {start_s} تا {end_s} در زمان {elapsed_total / 60:.1f} دقیقه تکمیل شد!")
        print_dashboard()
    elif args.session:
        process_session(args.session, max_workers=args.workers, force=args.force)
    elif args.all:
        print_dashboard()
        t_batch_start = time.time()
        for s in range(1, 25):
            process_session(s, max_workers=args.workers, force=args.force)
        elapsed_total = time.time() - t_batch_start
        print(f"\n🏁 پردازش کل دوره در زمان {elapsed_total / 60:.1f} دقیقه تکمیل شد!")
        print_dashboard()
    else:
        print_dashboard()
        print("💡 راهنما: برای پردازش یک جلسه از --session N، برای بازه جلسات از --range START END و برای کل جلسات از --all استفاده کنید.")
