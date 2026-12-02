#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_missing_audio.py — تولید صوت گوینده برای ۳۴ صفحه ساختاری و کارگاهی کتاب
«هم‌جهت با جریان خداوند» با استفاده از موتور Gemini TTS و گوینده Bodi (همانند معجزه‌گر خاموش)
"""

import os
import sys
import json
import re
import base64
import struct
import time
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from google import genai
from google.genai import types
from google.genai import errors

BASE_DIR = Path("/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand")
SCRIPT_DIR = BASE_DIR / "scripts"
JS_PAGES = BASE_DIR / "assets" / "js" / "book-pages-data.js"
AUDIO_PAGES_DIR = BASE_DIR / "assets" / "audio" / "pages"
CLIENT_MANIFEST = AUDIO_PAGES_DIR / "manifest.json"
TEMP_DIR = BASE_DIR / "data" / "temp_audio"

sys.path.insert(0, str(SCRIPT_DIR))
from key_manager import key_manager
import threading

_key_lock = threading.Lock()
_key_rr_idx = 0

def get_next_key():
    global _key_rr_idx
    with _key_lock:
        active = key_manager.get_active_keys()
        if not active:
            return None
        k = active[_key_rr_idx % len(active)]
        _key_rr_idx += 1
        return k
TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"]
VOICE_NAME = "Bodi"

def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r'<br\s*/?>', '، ', text, flags=re.IGNORECASE)
    text = re.sub(r'</?(?:strong|b|em|span|div|p)[^>]*>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'[\s\t\n]+', ' ', text)
    text = re.sub(r'\s+([،.؛؟!])', r'\1', text)
    return text.strip()

def prepare_narration_text(page_data: dict) -> str:
    p_num = page_data.get("pageIndex", 1)
    p_type = page_data.get("type", "content")
    title = clean_html(page_data.get("title", ""))
    subtitle = clean_html(page_data.get("subtitle", ""))
    section_badge = clean_html(page_data.get("sectionBadge", ""))
    paragraphs = [clean_html(p) for p in (page_data.get("paragraphs") or []) if clean_html(p)]
    callout = clean_html(page_data.get("callout", ""))

    if p_num == 1 or p_type == "cover":
        return (
            "کتاب صوتی و دیجیتال هم‌جهت با جریان خداوند. "
            "راهنمای جامع تسلیم به هدایت الهی، رهایی از مقاومت ذهن و هم‌مدار شدن با ثروت و آرامش. "
            "اثر سید مرتضی عباس‌منش. "
            "خوش آمدید به یکی از بنیادین‌ترین و دگرگون‌کننده‌ترین آموزش‌های تحول درون و هماهنگی با کائنات."
        )

    if p_type == "toc":
        return (
            "فهرست جلسات و سرفصل‌های دوره هم‌جهت با جریان خداوند. "
            "این کتاب دیجیتال شامل بیست و چهار جلسه کامل آموزشی و کارگاه‌های عملی است. "
            "می‌توانید از منوی فهرست مستقیماً به هر جلسه مراجعه کرده و همزمان متن ویراستاری‌شده و صدای اصل استاد عباس‌منش را دنبال کنید."
        )

    parts = []
    if p_type == "section_start":
        if title:
            parts.append(f"{title}.")
        if subtitle:
            parts.append(f"{subtitle}.")
        for p in paragraphs:
            if not p.endswith((".", "!", "؟", "؛")):
                p += "."
            parts.append(p)
    elif p_type == "exercise":
        if title:
            parts.append(f"{title}.")
        # خلاصه تمرینات تا حداکثر ۶ پاراگراف برای خوانش روان و رسا
        for p in paragraphs[:6]:
            if not p.endswith((".", "!", "؟", "؛")):
                p += "."
            parts.append(p)
        if callout:
            c = callout.strip('«»"\' ')
            parts.append(f"نکته کلیدی: {c}.")
    else:
        if title:
            parts.append(f"{title}.")
        for p in paragraphs:
            parts.append(p)

    return " ".join(parts).strip()

def pcm_to_wav(pcm_bytes: bytes, rate: int = 24000, bits: int = 16, channels: int = 1) -> bytes:
    data_size = len(pcm_bytes)
    byte_rate = rate * channels * (bits // 8)
    block_align = channels * (bits // 8)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE", b"fmt ", 16, 1,
        channels, rate, byte_rate, block_align, bits, b"data", data_size
    )
    return header + pcm_bytes

def generate_single_page_audio(page_data: dict) -> tuple:
    p_num = page_data["pageIndex"]
    out_mp3 = AUDIO_PAGES_DIR / f"page-{p_num:03d}.mp3"
    if out_mp3.exists() and out_mp3.stat().st_size > 10000:
        dur_res = subprocess.run(
            ["ffprobe", str(out_mp3), "-show_entries", "format=duration", "-v", "quiet", "-of", "csv=p=0"],
            capture_output=True, text=True
        )
        dur = round(float(dur_res.stdout.strip() or 0), 2)
        return p_num, True, dur, "cached"

    text = prepare_narration_text(page_data)
    if len(text) > 1200:
        text = text[:1200].rsplit(".", 1)[0] + "."

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    tmp_wav = TEMP_DIR / f"tts_page_{p_num:03d}.wav"

    last_err = ""
    model_idx = 0
    for attempt in range(1, 7):
        model = TTS_MODELS[model_idx % len(TTS_MODELS)]
        api_key = get_next_key()
        if not api_key:
            time.sleep(5)
            api_key = get_next_key()
            if not api_key:
                last_err = "No active API keys"
                continue

        try:
            client = genai.Client(api_key=api_key)
            resp = client.models.generate_content(
                model=model,
                contents=text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=VOICE_NAME
                            )
                        )
                    )
                )
            )
            audio_bytes = None
            mime = "audio/pcm"
            if resp.candidates and resp.candidates[0].content and resp.candidates[0].content.parts:
                for part in resp.candidates[0].content.parts:
                    if getattr(part, "inline_data", None) and part.inline_data.data:
                        audio_bytes = part.inline_data.data
                        mime = part.inline_data.mime_type or "audio/pcm"
                        break

            if not audio_bytes:
                raise ValueError("Empty audio data from TTS")

            if "wav" in mime.lower():
                tmp_wav.write_bytes(audio_bytes)
            else:
                # Parse sample rate if provided e.g. audio/L16;rate=24000
                rate = 24000
                m = re.search(r"rate=(\d+)", mime)
                if m:
                    rate = int(m.group(1))
                tmp_wav.write_bytes(pcm_to_wav(audio_bytes, rate=rate))

            # Convert to 64k Mono 44.1kHz MP3 matching other pages
            cmd = [
                "ffmpeg", "-i", str(tmp_wav),
                "-ac", "1", "-b:a", "64k", "-ar", "44100",
                "-y", str(out_mp3)
            ]
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if tmp_wav.exists():
                tmp_wav.unlink()

            if res.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 1000:
                dur_res = subprocess.run(
                    ["ffprobe", str(out_mp3), "-show_entries", "format=duration", "-v", "quiet", "-of", "csv=p=0"],
                    capture_output=True, text=True
                )
                dur = round(float(dur_res.stdout.strip() or 0), 2)
                key_manager.mark_success(api_key)
                return p_num, True, dur, f"{model} ({key_manager.mask_key(api_key)})"
            else:
                last_err = res.stderr[-150:]

        except errors.ClientError as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                if "per minute" in err_str.lower() or "rpm" in err_str.lower():
                    key_manager.mark_rate_limited(api_key, cooldown_sec=25)
                else:
                    key_manager.mark_exhausted(api_key)
            elif "403" in err_str or "PERMISSION_DENIED" in err_str:
                key_manager.mark_exhausted(api_key)
            elif "503" in err_str or "404" in err_str:
                model_idx += 1
            last_err = err_str[:120]
            time.sleep(2 + attempt)
        except Exception as e:
            err_str = str(e)
            if "503" in err_str or "UNAVAILABLE" in err_str:
                model_idx += 1
            last_err = err_str[:120]
            time.sleep(2 + attempt)

    return p_num, False, 0.0, last_err

def main():
    print("=" * 65)
    print(f"🎙️ تولید صوت گوینده ({VOICE_NAME}) برای صفحات ساختاری و کارگاهی")
    print("=" * 65)

    txt = JS_PAGES.read_text(encoding="utf-8")
    pages = json.loads(re.search(r"const BOOK_PAGES_DATA = (\[[\s\S]*?\]);\s*if", txt).group(1))
    manifest = json.loads(CLIENT_MANIFEST.read_text(encoding="utf-8"))

    missing_pages = [p for p in pages if str(p["pageIndex"]) not in manifest]
    print(f"📦 تعداد صفحات بدون صوت: {len(missing_pages)} صفحه")

    success = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(generate_single_page_audio, p): p for p in missing_pages}
        for future in as_completed(futures):
            p_data = futures[future]
            p_num, ok, dur, msg = future.result()
            if ok:
                success += 1
                manifest[str(p_num)] = {
                    "page": p_num,
                    "duration": dur,
                    "session": p_data.get("chapterIndex", 0),
                    "start": 0,
                    "end": dur,
                    "title": p_data.get("title", f"صفحه {p_num}")
                }
                print(f"  🟢 صفحه {p_num:03d} ({dur}s): {msg}")
            else:
                failed += 1
                print(f"  🔴 صفحه {p_num:03d} ناموفق: {msg}")

    # مرتب‌سازی و ذخیره manifest.json
    sorted_manifest = {str(k): manifest[str(k)] for k in sorted(manifest.keys(), key=int)}
    CLIENT_MANIFEST.write_text(json.dumps(sorted_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 65)
    print(f"🎉 تکمیل شد! موفق: {success} | ناموفق: {failed} | مجموع کل صفحات صوت‌دار: {len(sorted_manifest)}")
    print("=" * 65)

if __name__ == "__main__":
    main()
