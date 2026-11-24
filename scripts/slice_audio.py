#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
slice_audio.py — موتور برش دقیق و فوق‌سریع فایل‌های صوتی صفحات با FFmpeg
دوره «هم‌جهت با جریان خداوند» — سید مرتضی (حسین) عباس‌منش

ویژگی‌ها:
۱. برش با دقت میلی‌ثانیه‌ای بر اساس مانفیست تولیدشده در data/pages_manifest.json
۲. استفاده از کدگذاری سبک، تمیز و استاندارد پادکست (64kbps Mono 44.1kHz)
۳. اجرای چندنخی (Multithreaded) موازی جهت اتمام در کمتر از ۳۰ ثانیه
۴. تولید خودکار assets/audio/pages/manifest.json برای کتابخوان تعاملی reader.html
"""

import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_DIR = Path("/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand")
MANIFEST_FILE = BASE_DIR / "data" / "pages_manifest.json"
AUDIO_PAGES_DIR = BASE_DIR / "assets" / "audio" / "pages"
CLIENT_MANIFEST = AUDIO_PAGES_DIR / "manifest.json"

def slice_single_page(page_data: dict) -> tuple:
    page_num = page_data["page"]
    start_sec = page_data["start_sec"]
    end_sec = page_data["end_sec"]
    source = BASE_DIR / page_data["source_audio"]
    out_file = AUDIO_PAGES_DIR / f"page-{page_num:03d}.mp3"

    if not source.exists():
        return page_num, False, f"Source missing: {source}"

    # اگر قبلاً برش داده شده و معتبر است، رد شود
    if out_file.exists() and out_file.stat().st_size > 10000:
        return page_num, True, "cached"

    cmd = [
        "ffmpeg",
        "-ss", str(start_sec),
        "-to", str(end_sec),
        "-i", str(source),
        "-vn",
        "-ac", "1",
        "-b:a", "64k",
        "-ar", "44100",
        "-y",
        str(out_file)
    ]

    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0 and out_file.exists() and out_file.stat().st_size > 1000:
            return page_num, True, "sliced"
        else:
            return page_num, False, res.stderr[-200:]
    except Exception as e:
        return page_num, False, str(e)

def main():
    print("=" * 65)
    print("🎙️ موتور برش هوشمند فایل‌های صوتی صفحات کتاب (FFmpeg Engine)")
    print("=" * 65)

    if not MANIFEST_FILE.exists():
        print(f"❌ فایل مانفیست {MANIFEST_FILE} یافت نشد!")
        return

    with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    AUDIO_PAGES_DIR.mkdir(parents=True, exist_ok=True)
    total_items = len(manifest)
    print(f"📦 تعداد کل قطعات صوتی برای برش: {total_items} قطعه")

    start_time = time.time()
    success_count = 0
    fail_count = 0
    client_manifest_data = {}

    # اجرای موازی با ۶ نخ پردازشی
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {
            executor.submit(slice_single_page, p_data): p_data
            for p_data in manifest.values()
        }

        for i, future in enumerate(as_completed(futures), 1):
            p_data = futures[future]
            p_num, ok, status = future.result()
            if ok:
                success_count += 1
                dur = p_data["duration"]
                client_manifest_data[str(p_num)] = {
                    "page": p_num,
                    "duration": dur,
                    "session": p_data["session"],
                    "start": p_data["start_sec"],
                    "end": p_data["end_sec"],
                    "title": p_data.get("title", f"صفحه {p_num}")
                }
            else:
                fail_count += 1
                print(f"❌ خطا در برش صفحه {p_num}: {status}")

            if i % 30 == 0 or i == total_items:
                elapsed = time.time() - start_time
                print(f"  ⚡ پیشرفت: {i}/{total_items} برش انجام شد ({i*100/total_items:.1f}%) — زمان: {elapsed:.1f}s")

    # ذخیره مانفیست وب‌کلاینت برای reader.html
    with open(CLIENT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(client_manifest_data, f, ensure_ascii=False, indent=2)

    total_time = time.time() - start_time
    total_size_bytes = sum(f.stat().st_size for f in AUDIO_PAGES_DIR.glob("page-*.mp3"))
    total_size_mb = total_size_bytes / (1024 * 1024)

    print("=" * 65)
    print(f"🎉 برش کامل صوتی در {total_time:.1f} ثانیه پایان یافت!")
    print(f"✅ موفق: {success_count} قطعه | ❌ ناموفق: {fail_count}")
    print(f"💾 حجم کل فایل‌های صوتی تولید شده: {total_size_mb:.1f} مگابایت")
    print(f"📑 مانفیست پلیر در {CLIENT_MANIFEST} ثبت شد.")
    print("=" * 65)

if __name__ == "__main__":
    main()
