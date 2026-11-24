#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_oracle_nav.py — تولید ناوبری سرفصل‌ها و فالنامه/الهامات معنوی روز
برگرفته از دوره «هم‌جهت با جریان خداوند» — سید مرتضی (حسین) عباس‌منش
"""

import json
import re
from pathlib import Path

BASE_DIR = Path("/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand")
JS_PAGES = BASE_DIR / "assets" / "js" / "book-pages-data.js"
OUTPUT_ORACLE = BASE_DIR / "assets" / "js" / "oracle-quotes-data.js"

def main():
    with open(JS_PAGES, "r", encoding="utf-8") as f:
        content = f.read()
    
    match = re.search(r'const BOOK_PAGES_DATA = (\[[\s\S]*?\]);\s*if', content)
    if not match:
        print("❌ دیتا پیدا نشد!")
        return
        
    pages = json.loads(match.group(1))

    # ۱. استخراج ساختار سرفصل‌ها برای BOOK_CHAPTERS_NAV
    chapters_dict = {}
    for p in pages:
        c_idx = p.get("chapterIndex", 0)
        c_title = p.get("chapter", "")
        if c_idx not in chapters_dict:
            chapters_dict[c_idx] = {
                "num": p.get("sectionBadge", f"جلسه {c_idx}") if c_idx > 0 else "مقدمه",
                "title": c_title,
                "startPage": p["pageIndex"],
                "sections": []
            }
        # اضافه کردن سکشن
        if p["type"] in ["section_start", "exercise"] or (p["type"] == "content" and p["pageIndex"] % 5 == 0):
            chapters_dict[c_idx]["sections"].append({
                "title": p.get("title", f"صفحه {p['pageIndex']}"),
                "page": p["pageIndex"]
            })

    book_chapters_nav = list(chapters_dict.values())

    # ۲. دسته‌بندی‌های الهام شهودی
    oracle_categories = {
        "all": {"title": "تمامی ابعاد آگاهی", "icon": "sparkles", "badge": "کل دوره"},
        "surrender": {"title": "تسلیم و هماهنگی با خداوند", "icon": "heart", "badge": "اتصال توحیدی"},
        "momentum": {"title": "قانون مومنتوم و ذهنیت", "icon": "compass", "badge": "شتاب مثبت"},
        "abundance": {"title": "باور به فضل و فراوانی بی‌نهایت", "icon": "feather", "badge": "ثروت الهی"},
        "faith": {"title": "ایمان، شجاعت و رهایی از ترس", "icon": "mountain", "badge": "توکل محض"},
        "peace": {"title": "آرامش درون و سکوت ذهن", "icon": "sun", "badge": "حضور در اکنون"}
    }

    # ۳. استخراج نقل‌قول‌های الهام‌بخش
    oracle_quotes = []
    
    # نقل‌قول‌های دست‌چین و محوری از متن صفحات
    for p in pages:
        if p["type"] != "content" or not p.get("paragraphs"):
            continue
            
        m_quote = p.get("marginQuote", "")
        if len(m_quote) < 15 or len(m_quote) > 120:
            continue
            
        # تعیین کتگوری
        cat = "all"
        if any(w in m_quote for w in ["خدا", "تسلیم", "جریان", "هدایت"]):
            cat = "surrender"
        elif any(w in m_quote for w in ["مومنتوم", "حرکت", "مقاومت", "عادت"]):
            cat = "momentum"
        elif any(w in m_quote for w in ["فراوانی", "نعمت", "ثروت", "کمبود"]):
            cat = "abundance"
        elif any(w in m_quote for w in ["ایمان", "ترس", "شجاعت", "توکل"]):
            cat = "faith"
        elif any(w in m_quote for w in ["آرامش", "سکوت", "مراقبه", "احساس"]):
            cat = "peace"

        revelation = f"این پیام به شما یادآوری می‌کند که کنترل حقیقی زمانی حاصل می‌شود که رها کنید و به دست پروردگار بسپارید."
        if cat == "momentum":
            revelation = "امروز همان نقطه عطف است؛ با یک تغییر فکری کوچک اما مداوم، مومنتوم خیر را در مدار زندگیتان روشن کنید."
        elif cat == "abundance":
            revelation = "خزائن خداوند بی‌پایان است؛ به جای نگرانی از سهم خود، ظرف ذهنتان را برای پذیرش فراوانی گسترش دهید."
        elif cat == "faith":
            revelation = "قدم اول را با ایمان بردارید؛ نیاز نیست کل مسیر را از قبل ببینید، نور الهی گام‌به‌گام جاده را روشن خواهد کرد."
        elif cat == "peace":
            revelation = "در هیاهوی ذهن، به سکون قلبتان پناه ببرید؛ راه حل در شلوغی افکار نیست، در آرامش اتصال نهفته است."

        oracle_quotes.append({
            "id": len(oracle_quotes) + 1,
            "page": p["pageIndex"],
            "chapter": p["chapter"],
            "category": cat,
            "badge": p.get("sectionBadge", "هم‌جهت با جریان خداوند"),
            "quote": m_quote,
            "revelation": revelation,
            "date": "هم‌اکنون"
        })
        if len(oracle_quotes) >= 80:
            break

    # ذخیره در فایل js
    with open(OUTPUT_ORACLE, "w", encoding="utf-8") as f:
        f.write("/**\n")
        f.write(" * ناوبری سرفصل‌ها و الهامات شهودی دوره «هم‌جهت با جریان خداوند»\n")
        f.write(" * اثر سید مرتضی (حسین) عباس‌منش\n")
        f.write(" */\n\n")
        f.write("const BOOK_CHAPTERS_NAV = ")
        json.dump(book_chapters_nav, f, ensure_ascii=False, indent=2)
        f.write(";\n\n")
        f.write("const ORACLE_CATEGORIES = ")
        json.dump(oracle_categories, f, ensure_ascii=False, indent=2)
        f.write(";\n\n")
        f.write("const ORACLE_QUOTES = ")
        json.dump(oracle_quotes, f, ensure_ascii=False, indent=2)
        f.write(";\n\n")
        f.write("if (typeof window !== 'undefined') {\n")
        f.write("  window.BOOK_CHAPTERS_NAV = BOOK_CHAPTERS_NAV;\n")
        f.write("  window.ORACLE_CATEGORIES = ORACLE_CATEGORIES;\n")
        f.write("  window.ORACLE_QUOTES = ORACLE_QUOTES;\n")
        f.write("}\n")

    print(f"✅ با موفقیت {len(book_chapters_nav)} فصل و {len(oracle_quotes)} نقل‌قول شهودی در {OUTPUT_ORACLE} ثبت شد.")

if __name__ == "__main__":
    main()
