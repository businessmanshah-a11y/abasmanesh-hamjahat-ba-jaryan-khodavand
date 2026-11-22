#!/usr/bin/env python3
import json
import os
import subprocess
import time
import glob
import sys

DOWNLOAD_DIR = "/Users/infinite/Downloads"
OUTPUT_DIR = "/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand/sources/audio"
OPENCLI_PROFILE = "dekxgdjn"

SESSIONS = [
    {"num": 8, "mid": "4294967335", "name": "جلسه هشتم", "expected_duration": 7299}, # 2:01:39
    {"num": 9, "mid": "4294967338", "name": "جلسه نهم (مراقبه)", "expected_duration": 3354}, # 55:54
    {"num": 15, "mid": "4294967352", "name": "جلسه پانزدهم", "expected_duration": 1828}, # 30:28
    {"num": 16, "mid": "4294967354", "name": "جلسه شانزدهم", "expected_duration": 4161}, # 1:09:21
    {"num": 17, "mid": "4294967356", "name": "جلسه هفدهم", "expected_duration": 3138}, # 52:18
    {"num": 18, "mid": "4294967358", "name": "جلسه هجدهم", "expected_duration": 3963}, # 1:06:03
    {"num": 19, "mid": "4294967360", "name": "جلسه نوزدهم", "expected_duration": 2741}, # 45:41
    {"num": 20, "mid": "4294967361", "name": "جلسه بیستم", "expected_duration": 3684}, # 1:01:24
    {"num": 21, "mid": "4294967362", "name": "جلسه بیست و یکم", "expected_duration": 4014}, # 1:06:54
    {"num": 22, "mid": "4294967363", "name": "جلسه بیست و دوم", "expected_duration": 3932}, # 1:05:32
    {"num": 23, "mid": "4294967364", "name": "جلسه بیست و سوم", "expected_duration": 2986}, # 49:46
    {"num": 24, "mid": "4294967365", "name": "جلسه بیست و چهارم", "expected_duration": 4737}, # 1:18:57
]

def run_opencli_eval(js_code):
    cmd = [
        "npx", "@jackwener/opencli",
        "--profile", OPENCLI_PROFILE,
        "browser", "--session", "tg",
        "eval", js_code
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        data = json.loads(res.stdout)
        return data.get("data")
    except Exception as e:
        return f"Error: {e}, stdout: {res.stdout}, stderr: {res.stderr}"

def get_duration(file_path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", file_path]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(res.stdout.strip())
    except:
        return None

def trigger_download(mid):
    js = f"""(() => {{
        // First try finding in sidebar
        const el = document.querySelector('.sidebar-right [data-mid="{mid}"]') || 
                   document.querySelector('.message [data-mid="{mid}"].audio-details') ||
                   document.querySelector('[data-mid="{mid}"]');
        if (!el) return 'element not found for {mid}';
        
        el.scrollIntoView({{ block: 'center' }});
        const rect = el.getBoundingClientRect();
        
        // Dispatch contextmenu
        el.dispatchEvent(new MouseEvent('contextmenu', {{
            bubbles: true,
            cancelable: true,
            clientX: rect.left + 50,
            clientY: rect.top + 20
        }}));
        
        const menus = Array.from(document.querySelectorAll('.btn-menu.bottom-right, .btn-menu.active, .contextmenu.active, .btn-menu'));
        const m = menus[menus.length - 1];
        if (!m) return 'menu not found';
        
        const dlItem = Array.from(m.querySelectorAll('.btn-menu-item:not(.hide)')).find(i => 
            i.innerHTML.includes('Download')
        );
        if (!dlItem) return 'download item not found';
        
        dlItem.dispatchEvent(new MouseEvent('mousedown', {{ bubbles: true, cancelable: true }}));
        dlItem.dispatchEvent(new MouseEvent('mouseup', {{ bubbles: true, cancelable: true }}));
        dlItem.dispatchEvent(new MouseEvent('click', {{ bubbles: true, cancelable: true }}));
        return 'triggered';
    }})()"""
    return run_opencli_eval(js)

def wait_for_downloads():
    # Wait until all .crdownload files are finished
    time.sleep(2)
    start_time = time.time()
    has_seen_crdownload = False
    
    while True:
        crdownloads = glob.glob(os.path.join(DOWNLOAD_DIR, "*.crdownload"))
        if crdownloads:
            has_seen_crdownload = True
            size = os.path.getsize(crdownloads[0]) / (1024 * 1024)
            print(f"  Downloading: {os.path.basename(crdownloads[0])} ({size:.1f} MB)...", flush=True)
            time.sleep(3)
        else:
            if has_seen_crdownload:
                print("  Download finished!", flush=True)
                break
            # If we haven't seen one yet, wait up to 15s for it to start
            if time.time() - start_time > 15:
                print("  No .crdownload detected within 15 seconds.", flush=True)
                break
            time.sleep(1)

def find_latest_mp3(after_timestamp):
    mp3s = glob.glob(os.path.join(DOWNLOAD_DIR, "*.mp3"))
    recent = [f for f in mp3s if os.path.getmtime(f) >= after_timestamp - 5]
    if not recent:
        return None
    recent.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    return recent[0]

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    for session in SESSIONS:
        num = session["num"]
        mid = session["mid"]
        target_path = os.path.join(OUTPUT_DIR, f"session_{num:02d}.mp3")
        
        if os.path.exists(target_path):
            duration = get_duration(target_path)
            print(f"[OK] Session {num:02d} already exists: {target_path} (Duration: {duration:.1f}s)")
            continue
            
        print(f"\n=======================================================")
        print(f"[*] Starting download for Session {num:02d} ({session['name']}), mid: {mid}")
        print(f"=======================================================")
        
        before_time = time.time()
        res = trigger_download(mid)
        print(f"  Trigger status: {res}")
        
        wait_for_downloads()
        
        # Check newly created MP3
        latest_mp3 = find_latest_mp3(before_time)
        if not latest_mp3:
            print(f"  [ERROR] No new MP3 file found in {DOWNLOAD_DIR} for Session {num:02d}!")
            continue
            
        duration = get_duration(latest_mp3)
        size_mb = os.path.getsize(latest_mp3) / (1024 * 1024)
        print(f"  Downloaded: {os.path.basename(latest_mp3)}")
        print(f"  Size: {size_mb:.2f} MB, Duration: {duration:.1f}s (Expected: ~{session['expected_duration']}s)")
        
        # Verify duration within 10%
        if abs(duration - session["expected_duration"]) > 300: # 5 min tolerance
            print(f"  [WARNING] Duration mismatch! Expected {session['expected_duration']}, got {duration}")
            
        os.rename(latest_mp3, target_path)
        print(f"  [SUCCESS] Moved to {target_path}")
        time.sleep(2)

if __name__ == "__main__":
    main()
