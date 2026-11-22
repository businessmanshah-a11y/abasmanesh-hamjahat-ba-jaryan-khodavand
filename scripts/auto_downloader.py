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
    js = f"""(async () => {{
        // Ensure music tab is loaded
        const audios = document.querySelectorAll('.sidebar-right .audio');
        if (audios.length === 0 && window.appSidebarRight?.sharedMediaTab?.searchSuper) {{
            window.appSidebarRight.sharedMediaTab.searchSuper.selectTab(3);
        }}
        
        const el = document.querySelector('.sidebar-right [data-mid="{mid}"]');
        if (!el) return 'el not found';
        
        el.scrollIntoView({{ block: 'center' }});
        el.dispatchEvent(new MouseEvent('contextmenu', {{ bubbles: true, cancelable: true }}));
        
        return await new Promise(resolve => {{
            setTimeout(() => {{
                const items = Array.from(document.querySelectorAll('.btn-menu-item:not(.hide)'));
                const dl = items.find(m => m.innerHTML.includes('Download') && !m.innerHTML.includes('selected'));
                if (dl) {{
                    dl.click();
                    resolve('clicked');
                }} else {{
                    resolve('download item not found in ' + items.length + ' items');
                }}
            }}, 400);
        }});
    }})()"""
    return run_opencli_eval(js)

def wait_for_downloads():
    time.sleep(2)
    start_time = time.time()
    has_seen_crdownload = False
    
    while True:
        crdownloads = glob.glob(os.path.join(DOWNLOAD_DIR, "*.crdownload"))
        if crdownloads:
            has_seen_crdownload = True
            current_size = os.path.getsize(crdownloads[0])
            size_mb = current_size / (1024 * 1024)
            print(f"  Downloading: {os.path.basename(crdownloads[0])} ({size_mb:.1f} MB)...", flush=True)
            time.sleep(3)
        else:
            if has_seen_crdownload:
                print("  Download finished!", flush=True)
                break
            # If no .crdownload seen, check if an MP3 appeared directly (fast download)
            mp3s = glob.glob(os.path.join(DOWNLOAD_DIR, "*.mp3"))
            recent_mp3 = [f for f in mp3s if os.path.getmtime(f) >= start_time - 1]
            if recent_mp3:
                print(f"  Fast download completed directly: {os.path.basename(recent_mp3[0])}", flush=True)
                break
            if time.time() - start_time > 15:
                print("  No active download detected within 15 seconds.", flush=True)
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
            print(f"[OK] Session {num:02d} already exists: {target_path} (Duration: {duration:.1f}s)", flush=True)
            continue
            
        print(f"\n=======================================================", flush=True)
        print(f"[*] Starting download for Session {num:02d} ({session['name']}), mid: {mid}", flush=True)
        print(f"=======================================================", flush=True)
        
        before_time = time.time()
        res = trigger_download(mid)
        print(f"  Trigger status: {res}", flush=True)
        
        wait_for_downloads()
        time.sleep(2)
        
        latest_mp3 = find_latest_mp3(before_time)
        if not latest_mp3:
            print(f"  [ERROR] No new MP3 file found in {DOWNLOAD_DIR} for Session {num:02d}!", flush=True)
            # Try once more
            print(f"  Retrying trigger for Session {num:02d}...", flush=True)
            before_time = time.time()
            trigger_download(mid)
            wait_for_downloads()
            time.sleep(2)
            latest_mp3 = find_latest_mp3(before_time)
            
        if not latest_mp3:
            print(f"  [FAILED] Could not download Session {num:02d} after retry.", flush=True)
            continue
            
        duration = get_duration(latest_mp3)
        size_mb = os.path.getsize(latest_mp3) / (1024 * 1024)
        print(f"  Downloaded: {os.path.basename(latest_mp3)}", flush=True)
        print(f"  Size: {size_mb:.2f} MB, Duration: {duration:.1f}s (Expected: ~{session['expected_duration']}s)", flush=True)
        
        os.rename(latest_mp3, target_path)
        print(f"  [SUCCESS] Successfully moved to {target_path}", flush=True)
        time.sleep(3)
        
    print("\n=======================================================", flush=True)
    print("[ALL DONE] Checking final sources/audio directory:", flush=True)
    print("=======================================================", flush=True)
    subprocess.run(["ls", "-lh", OUTPUT_DIR])

if __name__ == "__main__":
    main()
