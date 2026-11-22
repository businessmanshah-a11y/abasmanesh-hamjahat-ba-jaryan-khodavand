#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Transcribe Audio Sessions with Exact Timestamps using Gemini 3.5 Flash
- Splits long sessions into ~6-minute lossless chunks with ffmpeg
- Uploads chunks via Gemini File API for 100% stability and zero body-overflow errors
- Transcribes each chunk verbatim to Persian text with dense segment timestamps
- Combines chunks into data/transcriptions/session_XX.json
- Automatically rotates across the 7 Gemini API keys via key_manager.py
"""

import os
import sys
import json
import time
import re
import subprocess
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Set proxy to HTTP port 10809 if available to avoid httpx socksio handshake timeouts
def configure_proxy():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    result = s.connect_ex(("127.0.0.1", 10809))
    s.close()
    if result == 0:
        os.environ["HTTP_PROXY"] = "http://127.0.0.1:10809"
        os.environ["HTTPS_PROXY"] = "http://127.0.0.1:10809"
        os.environ["ALL_PROXY"] = "http://127.0.0.1:10809"
        os.environ["http_proxy"] = "http://127.0.0.1:10809"
        os.environ["https_proxy"] = "http://127.0.0.1:10809"
        os.environ["all_proxy"] = "http://127.0.0.1:10809"

configure_proxy()

from google import genai
from google.genai import errors
from key_manager import key_manager

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "sources" / "audio"
TRANSCRIPTIONS_DIR = BASE_DIR / "data" / "transcriptions"
CHUNKS_DIR = TRANSCRIPTIONS_DIR / "chunks"
TEMP_AUDIO_DIR = BASE_DIR / "data" / "temp_audio"

TRANSCRIPTIONS_DIR.mkdir(parents=True, exist_ok=True)
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "gemini-3.5-flash"
CHUNK_DURATION_SEC = 360  # 6 minutes per chunk for optimal speed, precision, and dense timestamps


def get_audio_duration(file_path: Path) -> float:
    """Gets total duration in seconds using ffprobe."""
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
    """Formats seconds into MM:SS or HH:MM:SS."""
    secs = int(round(seconds))
    h = secs // 3600
    m = (secs % 3600) // 60
    s = secs % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def parse_timestamp_to_sec(ts_str: str) -> float:
    """Converts MM:SS or HH:MM:SS string to seconds."""
    parts = ts_str.strip().split(":")
    if len(parts) == 3:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    elif len(parts) == 2:
        return float(parts[0]) * 60 + float(parts[1])
    elif len(parts) == 1:
        return float(parts[0])
    return 0.0


def slice_chunk_audio(source_audio: Path, start_sec: float, duration_sec: float, output_chunk: Path):
    """Slices a segment of audio with ffmpeg stream copy."""
    output_chunk.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "/opt/homebrew/bin/ffmpeg",
        "-y",
        "-ss", str(start_sec),
        "-i", str(source_audio),
        "-t", str(duration_sec),
        "-c:a", "copy",
        str(output_chunk)
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg chunk slice failed: {res.stderr.decode('utf-8', errors='ignore')}")


def transcribe_audio_chunk_with_gemini(audio_path: Path, session_num: int, chunk_idx: int, chunk_start_sec: float) -> list:
    """
    Uploads audio chunk to Gemini File API and transcribes verbatim with timestamps.
    Automatically rotates keys on rate limit.
    """
    system_prompt = f"""
شما یک رونویس و پیاده‌ساز بسیار حرفه‌ای صوت به متن هستید.
این فایل صوتی مربوط به جلسه {session_num} دوره آموزشی «هم‌جهت با جریان خداوند» با صدای استاد سید حسین عباس‌منش است.

وظایف شما:
۱. تمامی جملات و کلمات گوینده را بدون هیچ‌گونه خلاصه، حذف یا تحریف، کلمه به کلمه و با رعایت دقیق نگارش فارسی بنویسید.
۲. سخنان را به جملات یا بخش‌های معنادار منطقی (حدود ۱۰ الی ۳۰ ثانیه برای هر بخش) تقسیم کنید.
۳. برای هر بخش، زمان شروع (start) و پایان (end) دقیق را به صورت دقیقه و ثانیه (MM:SS) قید کنید.
۴. خروجی را صرفاً در قالب یک آرایه JSON خالص از آبجکت‌ها برگردانید:
[
  {{
    "start": "00:00",
    "end": "00:22",
    "text": "متن دقیق سخنان در این بازه زمانی..."
  }}
]
هیچ توضیح اضافه، متن مارک‌داون یا مقدمه‌ای ننویسید. فقط و فقط آرایه JSON معتبر برگردانید.
"""

    max_key_attempts = 14
    for attempt in range(max_key_attempts):
        active_keys = key_manager.get_active_keys()
        if not active_keys:
            print("[!] همه کلیدهای API موقتاً سقف سهمیه روزانه را پر کرده‌اند.")
            time.sleep(10)
            continue

        api_key = active_keys[attempt % len(active_keys)]
        masked = key_manager.mask_key(api_key)
        uploaded_file = None

        try:
            client = genai.Client(api_key=api_key)
            
            # Upload chunk to File API
            uploaded_file = client.files.upload(file=str(audio_path))
            
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=[uploaded_file, system_prompt]
            )

            # Cleanup uploaded file immediately
            try:
                client.files.delete(name=uploaded_file.name)
            except Exception:
                pass

            raw_text = response.text.strip()
            # Clean markdown wrapping if present
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)

            segments = json.loads(raw_text)
            if not isinstance(segments, list):
                raise ValueError("Response is not a JSON list")

            processed_segments = []
            for seg in segments:
                rel_start = parse_timestamp_to_sec(str(seg.get("start", "00:00")))
                rel_end = parse_timestamp_to_sec(str(seg.get("end", "00:00")))
                abs_start = chunk_start_sec + rel_start
                abs_end = chunk_start_sec + rel_end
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

            key_manager.mark_success(api_key)
            return processed_segments

        except errors.ClientError as e:
            err_str = str(e)
            if uploaded_file:
                try:
                    client.files.delete(name=uploaded_file.name)
                except Exception:
                    pass
            if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                print(f"[!] کلید {masked} به سقف سهمیه رسید. چرخش به کلید بعدی...")
                key_manager.mark_exhausted(api_key)
            else:
                print(f"[!] خطای کلاینت با کلید {masked}: {e}")
                time.sleep(2)
        except Exception as e:
            if uploaded_file:
                try:
                    client.files.delete(name=uploaded_file.name)
                except Exception:
                    pass
            print(f"[!] خطا در پردازش با کلید {masked}: {e}")
            time.sleep(3)

    raise RuntimeError(f"Failed to transcribe chunk {chunk_idx} of session {session_num} after retries.")


def transcribe_session(session_num: int, force: bool = False):
    """Processes a single session end-to-end."""
    session_file = AUDIO_DIR / f"session_{session_num:02d}.mp3"
    if not session_file.exists():
        print(f"[!] فایل جلسه یافت نشد: {session_file}")
        return

    output_file = TRANSCRIPTIONS_DIR / f"session_{session_num:02d}.json"
    if output_file.exists() and not force:
        print(f"[✓] جلسه {session_num} قبلاً پیاده‌سازی شده است: {output_file}")
        return

    duration = get_audio_duration(session_file)
    dur_str = format_seconds(duration)
    print(f"\n=======================================================")
    print(f"🎙️ در حال پردازش جلسه {session_num:02d} (مدت: {dur_str})")
    print(f"=======================================================")

    num_chunks = int(duration // CHUNK_DURATION_SEC) + (1 if duration % CHUNK_DURATION_SEC > 0 else 0)
    all_segments = []

    for chunk_idx in range(num_chunks):
        chunk_start = chunk_idx * CHUNK_DURATION_SEC
        chunk_dur = min(CHUNK_DURATION_SEC, duration - chunk_start)
        chunk_cache_file = CHUNKS_DIR / f"session_{session_num:02d}_chunk_{chunk_idx:02d}.json"

        print(f"  ➜ پارت {chunk_idx + 1}/{num_chunks} [{format_seconds(chunk_start)} تا {format_seconds(chunk_start + chunk_dur)}]...", end="", flush=True)

        if chunk_cache_file.exists() and not force:
            with open(chunk_cache_file, "r", encoding="utf-8") as f:
                chunk_segments = json.load(f)
            print(f" [کش]")
        else:
            temp_chunk_mp3 = TEMP_AUDIO_DIR / f"temp_{session_num:02d}_{chunk_idx:02d}.mp3"
            slice_chunk_audio(session_file, chunk_start, chunk_dur, temp_chunk_mp3)

            t0 = time.time()
            chunk_segments = transcribe_audio_chunk_with_gemini(temp_chunk_mp3, session_num, chunk_idx, chunk_start)
            elapsed = time.time() - t0

            with open(chunk_cache_file, "w", encoding="utf-8") as f:
                json.dump(chunk_segments, f, ensure_ascii=False, indent=2)

            if temp_chunk_mp3.exists():
                temp_chunk_mp3.unlink()

            print(f" [انجام شد در {elapsed:.1f}ثانیه - {len(chunk_segments)} بخش]")

        all_segments.extend(chunk_segments)

    # Re-index all segments sequentially
    for idx, seg in enumerate(all_segments):
        seg["index"] = idx + 1

    session_data = {
        "session": session_num,
        "title": f"جلسه {session_num}",
        "audio_file": f"session_{session_num:02d}.mp3",
        "duration_seconds": round(duration, 2),
        "duration_formatted": dur_str,
        "total_segments": len(all_segments),
        "segments": all_segments
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)

    print(f"\n[✓✓] جلسه {session_num:02d} با موفقیت به پایان رسید ({len(all_segments)} بخش ذخیره شد: {output_file})\n")


def print_status():
    """Prints the status of all 24 sessions."""
    print("\n=======================================================")
    print("📊 وضعیت پیاده‌سازی جلسات دوره هم‌جهت با جریان خداوند")
    print("=======================================================")
    for s in range(1, 25):
        audio_file = AUDIO_DIR / f"session_{s:02d}.mp3"
        trans_file = TRANSCRIPTIONS_DIR / f"session_{s:02d}.json"
        
        has_audio = audio_file.exists()
        has_trans = trans_file.exists()
        
        if has_trans:
            with open(trans_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            seg_count = data.get("total_segments", 0)
            status_str = f"🟢 تکمیل شده ({seg_count} بخش)"
        elif has_audio:
            chunk_files = list(CHUNKS_DIR.glob(f"session_{s:02d}_chunk_*.json"))
            if chunk_files:
                status_str = f"🟡 در حال انجام ({len(chunk_files)} پارت پیاده‌سازی شده)"
            else:
                status_str = "⚪ فایل صوتی موجود (آماده پیاده‌سازی)"
        else:
            status_str = "❌ فایل صوتی یافت نشد"

        print(f"جلسه {s:02d}: {status_str}")
    print("=======================================================\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcribe course sessions with timestamps")
    parser.add_argument("--session", type=int, help="Session number (1 to 24)")
    parser.add_argument("--all", action="store_true", help="Transcribe all sessions 1 through 24")
    parser.add_argument("--status", action="store_true", help="Show transcription status")
    parser.add_argument("--force", action="store_true", help="Force re-transcription even if exists")

    args = parser.parse_args()

    if args.status:
        print_status()
    elif args.session:
        transcribe_session(args.session, force=args.force)
    elif args.all:
        for s in range(1, 25):
            transcribe_session(s, force=args.force)
    else:
        print_status()
        print("💡 راهنما: برای شروع از آرگومان --session X یا --all استفاده کنید.")
