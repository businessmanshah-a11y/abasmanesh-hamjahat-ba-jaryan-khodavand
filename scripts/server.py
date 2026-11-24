#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
server.py — سرور محلی اختصاصی با پشتیبانی کامل از HTTP Range Requests (206 Partial Content)
مخصوص پخش روان فایل‌های صوتی و پیمایش بی‌وقفه در کتابخوان تعاملی
"""

import os
import re
import sys
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

BASE_DIR = Path("/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand")
PORT = 8088

# تکمیل انواع MIME
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("font/ttf", ".ttf")
mimetypes.add_type("application/json", ".json")

class RangeHTTPRequestHandler(BaseHTTPRequestHandler):
    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Range, Content-Type")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        self.handle_request(send_body=True)

    def do_HEAD(self):
        self.handle_request(send_body=False)

    def handle_request(self, send_body=True):
        # پاکسازی مسیر
        path = self.path.split("?")[0].lstrip("/")
        if not path or path == "":
            path = "reader.html"

        file_path = (BASE_DIR / path).resolve()

        # بررسی امنیت و عدم خروج از پوشه پروژه
        try:
            file_path.relative_to(BASE_DIR)
        except ValueError:
            self.send_error(403, "Forbidden")
            return

        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, f"File Not Found: {path}")
            return

        file_size = file_path.stat().st_size
        mime_type, _ = mimetypes.guess_type(str(file_path))
        mime_type = mime_type or "application/octet-stream"

        range_header = self.headers.get("Range")
        if range_header:
            match = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if match:
                start = int(match.group(1))
                end = int(match.group(2)) if match.group(2) else file_size - 1
                if start >= file_size or end >= file_size or start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{file_size}")
                    self.end_headers()
                    return

                length = end - start + 1
                self.send_response(206)
                self.send_header("Content-Type", mime_type)
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes")
                self.send_cors_headers()
                self.end_headers()

                if send_body:
                    with open(file_path, "rb") as f:
                        f.seek(start)
                        remaining = length
                        chunk_size = 64 * 1024
                        while remaining > 0:
                            n = min(remaining, chunk_size)
                            data = f.read(n)
                            if not data:
                                break
                            self.wfile.write(data)
                            remaining -= len(data)
                return

        # ارسال عادی کل فایل
        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(file_size))
        self.send_header("Accept-Ranges", "bytes")
        self.send_cors_headers()
        self.end_headers()

        if send_body:
            with open(file_path, "rb") as f:
                chunk_size = 64 * 1024
                while True:
                    data = f.read(chunk_size)
                    if not data:
                        break
                    self.wfile.write(data)

def run():
    server_address = ("127.0.0.1", PORT)
    httpd = HTTPServer(server_address, RangeHTTPRequestHandler)
    print("=" * 60)
    print(f"📖 کتابخوان دیجیتال و صوتی هم‌جهت با جریان خداوند آماده است!")
    print(f"🌐 آدرس دسترسی در مرورگر: http://127.0.0.1:{PORT}/reader.html")
    print(f"⚡ پشتیبانی فعال از HTTP 206 Partial Content برای اسکراب روان صوت")
    print("=" * 60)
    httpd.serve_forever()

if __name__ == "__main__":
    run()
