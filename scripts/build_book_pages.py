#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_book_pages.py — موتور جامع تولید صفحات کتاب دیجیتال و مانفیست صوتی دوره
«هم‌جهت با جریان خداوند» اثر سید مرتضی (حسین) عباس‌منش

قابلیت‌ها:
۱. ادغام و ویراستاری تخصصی ۱۰ جلسه کامل (جلسات ۱، ۲، ۳، ۴، ۵، ۶، ۷، ۹، ۱۰، ۱۲)
۲. رعایت دقیق تایپوگرافی فارسی، نیم‌فاصله‌ها، اعراب‌گذاری و نگارش توحیدی
۳. خوشه‌بندی سگمنت‌ها به صفحات ۲ تا ۳.۵ دقیقه‌ای با انطباق ۱۰۰٪ متنی و صوتی
۴. تعبیه خودکار تمارین عملی و تعهدات برگرفته از فایل‌های PDF دوره
۵. تولید assets/js/book-pages-data.js و data/pages_manifest.json برای برشگر صوتی FFmpeg
"""

import json
import re
import os
import subprocess
from pathlib import Path

BASE_DIR = Path("/Users/infinite/abasmanesh-hamjahat-ba-jaryan-khodavand")
TRANSCRIPTION_DIR = BASE_DIR / "data" / "transcriptions"
PDF_DIR = BASE_DIR / "sources" / "pdf"
JS_OUTPUT = BASE_DIR / "assets" / "js" / "book-pages-data.js"
MANIFEST_OUTPUT = BASE_DIR / "data" / "pages_manifest.json"

SESSIONS_TO_PROCESS = list(range(1, 25))

# اطلاعات هویتی و سرفصل هر جلسه
SESSION_METADATA = {
    1: {
        "title": "جلسه اول: مومنتوم و تعهدات بنیادین هم‌جهت شدن با جریان خداوند",
        "subtitle": "شروع قدرتمند، درک قانون مومنتوم و غلبه بر مقاومت اولیه ذهن",
        "badge": "جلسه ۱",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه اول",
        "overview": (
            "در این جلسه آغازین، استاد عباس‌منش چند تعهد حیاتی برای ورود به مدار هم‌جهت شدن با جریان خداوند را تبیین می‌کند. "
            "مفهوم بنیادین «مومنتوم» در فیزیک و ذهن، چگونگی غلبه بر اصطکاک و مقاومت اولیه در تغییر باورها، و چرایی ضرورت "
            "تمرکز صددرصدی بر خود و پرهیز از تلاش برای تغییر دیگران، ستون‌های این جلسه سرنوشت‌ساز هستند."
        ),
        "pdf": "جلسه_اول_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    2: {
        "title": "جلسه دوم: مدیریت غرور کاذب و تکنیک‌های پایدارسازی مدار مثبت",
        "subtitle": "فوت کوزه‌گری برای نتایج پایدار و قطع مومنتوم منفی در نطفه",
        "badge": "جلسه ۲",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه دوم",
        "overview": (
            "شناسایی و مهار غرور کاذب و مخربی که اتصال انسان با منبع هدایت و حمایت الهی را قطع می‌کند. "
            "در این جلسه، فوت کوزه‌گری خلق نتایج مستمر، راهکار ریشه‌ای برای پیشگیری از شکل‌گیری مومنتوم منفی "
            "و تکنیک‌های اضطراری برای متوقف کردن ارتعاشات نامناسب پیش از فراگیر شدن تشریح می‌شود."
        ),
        "pdf": "جلسه_دوم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    3: {
        "title": "جلسه سوم: مهارت در بهره‌برداری از قدرت مومنتوم و تحلیل آیات قرآن",
        "subtitle": "بررسی افعال مضارع در قرآن کریم و جهت‌دهی آگاهانه جریان افکار",
        "badge": "جلسه ۳",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه سوم",
        "overview": (
            "قانون اصلی حاکم بر هستی این است: تنها یک جریان خیر در جهان وجود دارد که شامل آرامش، فراوانی و سلامتی است. "
            "استاد با کالبدشکافی اعجازآمیز آیاتی از قرآن با افعال مضارع (استمرار در مدار)، پیوند ناگسستنی استمرار ذهنی "
            "و ایجاد مومنتوم خیر یا شر را به زیبایی هرچه تمام‌تر رمزگشایی می‌کند."
        ),
        "pdf": "جلسه_سوم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    4: {
        "title": "جلسه چهارم: کالبدشکافی تجربیات و تثبیت درک قوانین کیهانی",
        "subtitle": "بررسی نمونه‌های عینی، مقاومت‌های پنهان ذهن و مسیرهای گشایش",
        "badge": "جلسه ۴",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه چهارم",
        "overview": (
            "تحلیل دقیق بازخوردها و تمرینات دانشجویان دوره؛ بررسی نقاط کور ذهنی که مانع دریافت جریان نعمت می‌شوند "
            "و ارائه راهکارهای عملی برای تثبیت باورها در چالش‌های روزمره زندگی."
        ),
        "pdf": "جلسه_چهارم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    5: {
        "title": "جلسه پنجم: هماهنگی احساس و ارتعاش؛ قطب‌نمای درونی ارتباط با منبع",
        "subtitle": "شناسایی زبان احساسات و تنظیم فرکانس ارتعاشی با جریان خیر الهی",
        "badge": "جلسه ۵",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه پنجم",
        "overview": (
            "چگونه قطب‌نمای احساسی ما دقیقاً مشخص می‌کند که در هر لحظه در جهت جریان خداوند شنا می‌کنیم یا برخلاف آن؟ "
            "تبدیل ذهن به ابزاری آرام و هم‌راستا با نجواهای الهی و رهایی از فرسودگی ارتعاشی."
        ),
        "pdf": None
    },
    6: {
        "title": "جلسه ششم: یادآوری آگاهی‌های پیش از تولد و فلسفه هبوط به ماده",
        "subtitle": "هدف غایی روح از تجربه این جهان و لذت آفرینش آگاهانه خواسته‌ها",
        "badge": "جلسه ۶",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه ششم",
        "overview": (
            "یکی از شگفت‌انگیزترین جلسات دوره: یادآوری میثاق و آگاهی‌های پیش از ورود به این کالبد مادی. "
            "فهم این حقیقت که هدف اصلی ما تنها رسیدن به مقصد نیست، بلکه لذت بردن از فرایند خودشناسی و خلق خواسته‌هاست."
        ),
        "pdf": None
    },
    7: {
        "title": "جلسه هفتم: مدار بی‌نهایت فراوانی در برابر توهم کمبود",
        "subtitle": "اصلاح ریشه‌ای باورهای بنیادین مالی و باور به فضل نامحدود پروردگار",
        "badge": "جلسه ۷",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه هفتم",
        "overview": (
            "واکاوی ریشه‌های باور مخرب کمبود در ناخودآگاه و جایگزینی آن با باور استوار به فراوانی بی‌پایان نعمات، ثروت‌ها و فرصت‌ها "
            "بر اساس مشیت و رحمت عامه پروردگار عالم."
        ),
        "pdf": "جلسه_هفتم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    8: {
        "title": "جلسه هشتم: تعمیق باور فراوانی و زدودن ریشه‌های ذهنی کمبود",
        "subtitle": "ادامه مبحث ثروت و فراوانی، و چگونگی هم‌مدار شدن با جریان بی‌انتهای رزق الهی",
        "badge": "جلسه ۸",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه هشتم",
        "overview": (
            "در این جلسه، استاد عباس‌منش مبحث بنیادین باور فراوانی را ادامه داده و ریشه‌های پنهان ترس از کمبود را در ناخودآگاه "
            "بررسی می‌کند تا ذهن به پذیرش بی‌حدوحصر فضل خداوند برسد."
        ),
        "pdf": None
    },
    9: {
        "title": "جلسه نهم: مراقبه عمیق وصل به منبع و تسلیم محض به جریان الهی",
        "subtitle": "سکوت ذهن، تجربه آرامش درونی و سپردن تمامی امور به ید قدرت خدا",
        "badge": "جلسه ۹",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه نهم",
        "overview": (
            "جلسه مراقبه هدایت‌شده صوتی؛ سفری معنوی به اعماق سکون درون برای شستشوی ذهن از تمامی قضاوت‌ها، نگرانی‌ها و "
            "سپردن کامل سکان زندگی به دستان امن و توانمند پروردگار."
        ),
        "pdf": None
    },
    10: {
        "title": "جلسه دهم: ایمان توحیدی، شجاعت در ابهام و رهایی از بند ترس‌ها",
        "subtitle": "پیمودن مسیر با توکل مطلق، حتی وقتی مسیر مه گرفته و نامعلوم است",
        "badge": "جلسه ۱۰",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه دهم",
        "overview": (
            "معنای حقیقی توکل و ایمان در عمل. چگونه قدم اول را برداریم بدون اینکه تمام مسیر پیش رو روشن باشد؟ "
            "غلبه بر ترس‌های فلج‌کننده نجواهای ذهنی و دریافت الهامات گام‌به‌گام."
        ),
        "pdf": "جلسه_دهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    11: {
        "title": "جلسه یازدهم: تثبیت ایمان عملی و عبور از آزمون‌های مدار جدید",
        "subtitle": "شناخت نشانه‌های هدایت، صبر توحیدی و پایداری در فرکانس مثبت",
        "badge": "جلسه ۱۱",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه یازدهم",
        "overview": (
            "بررسی چالش‌های طبیعی ذهن هنگام ورود به مدارهای بالاتر؛ چگونه در برابر وسوسه‌های تردید و ناامیدی بایستیم "
            "و با تکیه بر نشانه‌های عینی، ایمان خود را مستحکم‌تر کنیم."
        ),
        "pdf": None
    },
    12: {
        "title": "جلسه دوازدهم: مناجات قلبی، شکرگزاری عمیق و تثبیت اتصال با ذات لایتناهی",
        "subtitle": "لذت بردن از فرایند خلقت و همنوازی با ارکستر کائنات",
        "badge": "جلسه ۱۲",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه دوازدهم",
        "overview": (
            "فصل مناجات و هماهنگی کامل ارتعاشی؛ تمرکز بر شکرگزاری بابت اصل وجود و درک شکوه حضور خداوند "
            "در تک‌تک ذرات هستی و تجلی خواسته‌ها در صلح و سرور درونی."
        ),
        "pdf": "جلسه_دوازدهم_از_دوره_هم_جهت_با_جریان_خداوند1.pdf"
    },
    13: {
        "title": "جلسه سیزدهم: رهایی از کنترل‌گری ذهن و اعتماد به زمان‌بندی الهی",
        "subtitle": "فهم سازوکار تکامل در خلق خواسته‌ها و ترک عجله و تقلا",
        "badge": "جلسه ۱۳",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه سیزدهم",
        "overview": (
            "چرا اصرار بر زمان و نحوه تحقق خواسته‌ها مانع جریان طبیعی آن‌ها می‌شود؟ "
            "در این جلسه می‌آموزیم چگونه خواسته را رها کنیم و در آرامش، نظاره‌گر چینش حیرت‌انگیز کائنات باشیم."
        ),
        "pdf": "جلسه_سیزدهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    14: {
        "title": "جلسه چهاردهم: شهود، الهامات درونی و شنیدن صدای هدایت پروردگار",
        "subtitle": "تمایز میان نجواهای ترس‌آلود ذهن و الهامات آرامش‌بخش الهی",
        "badge": "جلسه ۱۴",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه چهاردهم",
        "overview": (
            "آغاز فصل فایل‌های صوتی متمرکز و عمیق؛ آموزش تشخیص الهامات ناب قلبی از هیاهوی فکری "
            "و عمل به نشانه‌هایی که در لحظه به ما وحی می‌شود."
        ),
        "pdf": None
    },
    15: {
        "title": "جلسه پانزدهم: تمرینات عملی هم‌جهت شدن در موقعیت‌های روزمره",
        "subtitle": "کاربرد قانون جریان خیر در چالش‌های شغلی، مالی و روابط",
        "badge": "جلسه ۱۵",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه پانزدهم",
        "overview": (
            "فراگیری فنون عملی برای تبدیل لحظات تنش روزمره به فرصت‌هایی برای بازگشت به مدار آرامش و اتصال با منبع."
        ),
        "pdf": "جلسه_پانزدهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    16: {
        "title": "جلسه شانزدهم: تحلیل تجربیات دانشجویان و تعمیق آگاهی از جریان خیر",
        "subtitle": "پاسخ به پرسش‌های بنیادین و بررسی نتایج واقعی عمل به قانون",
        "badge": "جلسه ۱۶",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه شانزدهم",
        "overview": (
            "مرور بازخوردها و نتایج شگفت‌انگیز دانشجویان دوره در سایت عباس‌منش و تبیین ظرافت‌های فکری که باعث جهش‌های ناگهانی می‌شود."
        ),
        "pdf": "جلسه_شانزدهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    17: {
        "title": "جلسه هفدهم: رهایی از قضاوت، مقاومت و جنگ با واقعیت موجود",
        "subtitle": "پذیرش هوشمندانه اکنون به عنوان سکوی پرتاب به مدار بالاتر",
        "badge": "جلسه ۱۷",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه هفدهم",
        "overview": (
            "چگونه دست از جنگیدن با تضادها برداریم، تضاد را به عنوان پیام‌آور وضوح خواسته‌ها ببینیم "
            "و انرژی خود را تماماً صرف حرکت رو به جلو کنیم."
        ),
        "pdf": "جلسه_هفدهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    18: {
        "title": "جلسه هجدهم: هم‌جهت شدن در روابط انسانی و رهایی از وابستگی",
        "subtitle": "عشق بی‌قیدوشرط، تنظیم رابطه با خود و جذب هم‌مدارها",
        "badge": "جلسه ۱۸",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه هجدهم",
        "overview": (
            "تبیین قانون جریان خداوند در حوزه روابط؛ چگونه با برقراری رابطه عاشقانه و هماهنگ با خود و پروردگار، "
            "بهترین و هماهنگ‌ترین انسان‌ها را به زندگی خود جذب کنیم."
        ),
        "pdf": "جلسه_هجدهم_از_دوره_هم_جهت_با_جریان_خداوند.pdf"
    },
    19: {
        "title": "جلسه نوزدهم: قانون هماهنگی کامل و زیستن در فرکانس شکرگزاری",
        "subtitle": "نگاه توحیدی به نعمت‌ها و حفظ مومنتوم صعودی در تمامی ابعاد زندگی",
        "badge": "جلسه ۱۹",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه نوزدهم",
        "overview": (
            "بررسی تجربیات عمیق‌تر و تثبیت حالت ذهنی شکرگزاری آگاهانه به عنوان قوی‌ترین آهنربای جذب خیر و برکت."
        ),
        "pdf": None
    },
    20: {
        "title": "جلسه بیستم: جمع‌بندی اصول کلیدی و یکپارچه‌سازی قوانین آفرینش",
        "subtitle": "مرور نقشه راه کامل هم‌جهت شدن با جریان خداوند در عمل",
        "badge": "جلسه ۲۰",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه بیستم",
        "overview": (
            "تلفیق تمام آموزه‌های بیست جلسه گذشته در یک الگوی منسجم و زیست‌پذیر برای تبدیل قانون به سبک دائمی زندگی."
        ),
        "pdf": None
    },
    21: {
        "title": "جلسه بیست‌ویکم: ورود به لایه‌های عمیق‌تر توحید عملی و شهود ناب",
        "subtitle": "رفع موانع ظریف ذهنی و سپردن کامل تدبیر امور به پروردگار",
        "badge": "جلسه ۲۱",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه بیست‌ویکم",
        "overview": (
            "ادامه تکمیلی دوره برای شفاف‌سازی ظریف‌ترین گره‌های ذهنی که مانع تسلیم کامل و تجربه سرور پیوسته می‌شوند."
        ),
        "pdf": None
    },
    22: {
        "title": "جلسه بیست‌ودوم: پایداری در مسیر تکامل و غلبه بر افت‌های فرکانسی",
        "subtitle": "ابزارهای نگهداری ارتعاش بالا و بازگشت سریع به مدار اتصال",
        "badge": "جلسه ۲۲",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه بیست‌ودوم",
        "overview": (
            "چگونگی مدیریت نوسانات طبیعی ذهن، بازگشت فوری به آرامش منبع و حفظ پیوستگی جریان خیر در فراز و نشیب‌ها."
        ),
        "pdf": None
    },
    23: {
        "title": "جلسه بیست‌وسوم: زیستن در صلح درونی و هماهنگی با ارکستر هستی",
        "subtitle": "حذف اصطکاک‌های ذهنی و هم‌نوا شدن با مشیت الهی",
        "badge": "جلسه ۲۳",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه بیست‌وسوم",
        "overview": (
            "درک عمیق‌تر این حقیقت که جهان همواره در حال حمایت و هدایت ماست، به شرط آنکه با رهایی و اعتماد، در مسیر جریان بایستیم."
        ),
        "pdf": None
    },
    24: {
        "title": "جلسه بیست‌وچهارم: حسن ختام دوره، عهد همیشگی و زیستن در جریان خداوند",
        "subtitle": "تثبیت ابدی آگاهی‌ها و آغاز فصل نوین زندگی در پناه الله یکتا",
        "badge": "جلسه ۲۴",
        "ribbon": "هم‌جهت با جریان خداوند — جلسه بیست‌وچهارم",
        "overview": (
            "جلسه پایانی دوره «هم‌جهت با جریان خداوند»؛ جمع‌بندی نهایی، عهد قلبی برای ادامه مسیر آگاهی و هدایت، "
            "و ورود به زندگی سرشار از آرامش، سلامتی، ثروت و سعادت در پناه الله یکتا."
        ),
        "pdf": None
    }
}

# قوانین ویراستاری فارسی و نیم‌فاصله
def polish_persian_text(text: str) -> str:
    if not text:
        return ""
    
    # استانداردسازی حروف عربی به فارسی
    t = text.replace("ي", "ی").replace("ك", "ک").replace("ة", "ه")
    
    # استانداردسازی علائم نگارشی
    t = t.replace("?", "؟").replace(";", "؛")
    t = re.sub(r",(?!\d)", "،", t)
    
    # اصلاح نیم‌فاصله‌های پیشوندی
    t = re.sub(r'\bمی\s+([^\s]+)', r'می‌\1', t)
    t = re.sub(r'\bنمی\s+([^\s]+)', r'نمی‌\1', t)
    t = re.sub(r'\bبی\s+([^\s]+)', r'بی‌\1', t)
    
    # اصلاح نیم‌فاصله‌های پسوندی
    t = re.sub(r'([^\s]+)\s+ها\b', r'\1‌ها', t)
    t = re.sub(r'([^\s]+)\s+های\b', r'\1‌های', t)
    t = re.sub(r'([^\s]+)\s+تر\b', r'\1‌تر', t)
    t = re.sub(r'([^\s]+)\s+ترین\b', r'\1‌ترین', t)
    t = re.sub(r'([^\s]+)\s+مان\b', r'\1‌مان', t)
    t = re.sub(r'([^\s]+)\s+تان\b', r'\1‌تان', t)
    t = re.sub(r'([^\s]+)\s+شان\b', r'\1‌شان', t)
    t = re.sub(r'([^\s]+)\s+ای\b', r'\1‌ای', t)
    t = re.sub(r'([^\s]+)\s+گی\b', r'\1‌گی', t)
    
    # اصلاح اصطلاحات پرکاربرد دوره
    terms_map = [
        (r'\bهم جهت\b', 'هم‌جهت'),
        (r'\bهم مدار\b', 'هم‌مدار'),
        (r'\bهم راستا\b', 'هم‌راستا'),
        (r'\bرویاپردازی\b', 'رؤیاپردازی'),
        (r'\bرویاهایمان\b', 'رؤیاهایمان'),
        (r'\bرویاهایتان\b', 'رؤیاهایتان'),
        (r'\bرویاها\b', 'رؤیاها'),
        (r'\bرویا\b', 'رؤیا'),
        (r'\bمساله\b', 'مسئله'),
        (r'\bمسایل\b', 'مسائل'),
        (r'\bعباس منش\b', 'عباس‌منش'),
        (r'\bخدایاندا\b', 'خداوندا'),
        (r'\bایه\b', 'آیه'),
        (r'\bایات\b', 'آیات'),
        (r'\bقران\b', 'قرآن'),
        (r'\bان شاء الله\b', 'ان‌شاءالله'),
        (r'\bانشاءالله\b', 'ان‌شاءالله'),
        (r'\bفوق العاده\b', 'فوق‌العاده'),
        (r'\bبه نام خدای مهربان\b', 'به نام خدای مهربان'),
        (r'\bعلی بی غمه\b', 'علی‌بی‌غمه'),
        (r'\bنهادینه شده\b', 'نهادینه‌شده'),
        (r'\bپیش از تولدمان\b', 'پیش از تولدمان')
    ]
    for pattern, rep in terms_map:
        t = re.sub(pattern, rep, t)
        
    # تمیزکاری فواصل تکراری
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\s+([،؛.؟!])', r'\1', t)
    return t.strip()

def extract_pdf_exercise(pdf_path: Path) -> dict:
    """استخراج بخش تمرینات و تعهدات از فایل PDF جلسه"""
    if not pdf_path.exists():
        return None
    try:
        res = subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True)
        txt = res.stdout.strip()
        lines = [line.strip() for line in txt.split("\n") if line.strip()]
        
        # استخراج خطوط مربوط به تعهدات یا تمرینات
        exercise_paras = []
        capture = False
        for line in lines:
            if any(k in line for k in ["تمرین", "تعهد", "بخش اول:", "موضوعات این جلسه"]):
                capture = True
            if capture and len(line) > 5:
                exercise_paras.append(polish_persian_text(line))
                
        if exercise_paras:
            # حداکثر ۱۵ پاراگراف اساسی
            return {
                "title": "تمرینات عملی و راهنمای تفکر",
                "paragraphs": exercise_paras[:12]
            }
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
    return None

def generate_page_title(text: str, session_num: int, page_num_in_session: int) -> str:
    """تولید تیتر جذاب و معنادار برای هر صفحه بر اساس کلمات کلیدی آن"""
    keywords = [
        ("مومنتوم", "قانون مومنتوم و شتاب فکری"),
        ("مقاومت", "شناسایی و شکستن مقاومت‌های ذهنی"),
        ("فرکانس", "فرکانس غالب و مدار ارتعاشی"),
        ("باور", "نقش بنیادین باورها در خلق واقعیت"),
        ("خداوند", "اتصال و تسلیم به جریان الهی"),
        ("غرور", "مهار غرور کاذب و تواضع در برابر قانون"),
        ("قرآن", "الهام از کلام وحی و آیات قرآن"),
        ("تعهد", "تعهد صددرصدی به مسیر تغییر"),
        ("تمرکز", "تمرکز مطلق بر خود و رهایی از دیگران"),
        ("فراوانی", "دیدن فراوانی نعمات و فضل الهی"),
        ("مراقبه", "سکون درون و همنوایی با منبع"),
        ("توکل", "توکل راستین در قلب تاریکی و ابهام"),
        ("شکرگزاری", "شکرگزاری عمیق و سرور درونی"),
        ("احساس", "قطب‌نمای احساس و هدایت لحظه‌ای"),
        ("لیاقت", "احساس عمیق لیاقت و ارزشمندی")
    ]
    for word, title in keywords:
        if word in text:
            return title
    return f"آگاهی‌های بخش {page_num_in_session} جلسه {session_num}"

def find_golden_sentence(text: str) -> str:
    """پیدا کردن عمیق‌ترین جمله در صفحه جهت برجسته‌سازی با تگ strong"""
    sentences = re.split(r'[.؟!]\s+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 35]
    if not sentences:
        return ""
    
    # اولویت به جملاتی که واژگان کلیدی دارند
    priority_words = ["قانون", "خداوند", "مومنتوم", "باور", "فرکانس", "تسلیم", "فراوانی", "مهم‌ترین", "هم‌جهت"]
    for s in sentences:
        for w in priority_words:
            if w in s:
                return s
    return sentences[0]

def find_margin_quote(text: str) -> str:
    """انتخاب یک نقل‌قول موجز (حداکثر ۱۲ کلمه) برای حاشیه صفحه"""
    sentences = re.split(r'[.؟!]\s+', text)
    valid = [s.strip() for s in sentences if 20 < len(s.strip()) < 85]
    if valid:
        return valid[0]
    return "هم‌جهت با جریان خداوند باشید تا درها گشوده شوند."

def build_all_pages():
    print("=" * 65)
    print("🚀 آغاز تدوین، ویراستاری و تولید صفحات کتاب دیجیتال")
    print("=" * 65)

    all_pages = []
    slice_manifest = {}
    
    # صفحه ۱: جلد رسمی کتاب دیجیتال
    all_pages.append({
        "pageIndex": 1,
        "bookPageNum": "",
        "type": "cover",
        "chapter": "هم‌جهت با جریان خداوند",
        "chapterIndex": 0,
        "marginRibbon": "دوره اختصاصی هم‌جهت با جریان خداوند",
        "marginQuote": "در پناه الله یکتا، شاد، سالم، ثروتمند و سعادتمند باشید.",
        "sectionBadge": "نسخه نفیس",
        "title": "هم‌جهت با جریان خداوند",
        "subtitle": "راهنمای جامع تسلیم به هدایت الهی، رهایی از مقاومت ذهن و هم‌مدار شدن با ثروت و آرامش",
        "author": "سید مرتضی (حسین) عباس‌منش",
        "publisher": "گروه تحقیقاتی عباس‌منش",
        "paragraphs": [
            "خوش آمدید به یکی از بنیادین‌ترین و دگرگون‌کننده‌ترین آموزش‌های تحول درون و هماهنگی با کائنات.",
            "این کتاب دیجیتال حاصل پیاده‌سازی مو به مو، کلمه به کلمه و ویراستاری موشکافانه دوره ۲۴ جلسه‌ای «هم‌جهت با جریان خداوند» است.",
            "در این نسخه تعاملی، شما همزمان با مطالعه متن پالوده و چشم‌نواز با تایپوگرافی اصیل ایران‌سنس، صدای اصل و زنده استاد عباس‌منش را به صورت هماهنگ و صفحه به صفحه با دقت میلی‌ثانیه‌ای خواهید شنید."
        ],
        "callout": "«تنها یک جریان خیر در جهان جاری است؛ هر آنچه بدی، رنج و کمبود می‌بینید ناشی از بستن راه این جریان به روی خود است.»"
    })

    # صفحه ۲: فهرست عناوین و سرفصل‌ها
    all_pages.append({
        "pageIndex": 2,
        "bookPageNum": "",
        "type": "toc",
        "chapter": "فهرست",
        "chapterIndex": 0,
        "marginRibbon": "فهرست سرفصل‌های دوره",
        "marginQuote": "هر گام به سوی هدایت، شما را به سرچشمه نزدیک‌تر می‌کند.",
        "sectionBadge": "فهرست",
        "title": "فهرست جلسات و سرفصل‌ها",
        "subtitle": "دسترسی مستقیم به جلسات دوره «هم‌جهت با جریان خداوند»",
        "author": "سید حسین عباس‌منش",
        "publisher": "",
        "paragraphs": [],
        "callout": ""
    })
    
    toc_items = []
    
    current_page_idx = 3 # شروع جلسات از صفحه ۳

    for s_num in SESSIONS_TO_PROCESS:
        s_meta = SESSION_METADATA[s_num]
        s_file = TRANSCRIPTION_DIR / f"session_{s_num:02d}.json"
        
        if not s_file.exists():
            print(f"⚠️ فایل سشن {s_file} یافت نشد، رد می‌شود.")
            continue
            
        with open(s_file, "r", encoding="utf-8") as f:
            session_data = json.load(f)
            
        raw_segments = session_data.get("segments", [])
        dur_limit = float(session_data.get("duration_seconds", 999999))
        segments = []
        for seg in raw_segments:
            if seg["start_sec"] >= dur_limit - 1.0:
                continue
            if seg["end_sec"] > dur_limit:
                seg = dict(seg)
                seg["end_sec"] = round(dur_limit, 2)
            segments.append(seg)
        if not segments:
            continue

        session_start_page = current_page_idx
        toc_items.append(f"<strong>{s_meta['badge']}: {s_meta['title']}</strong> ... {session_start_page}")

        # ۱. صفحه شروع جلسه (Section Start)
        all_pages.append({
            "pageIndex": current_page_idx,
            "bookPageNum": str(current_page_idx),
            "type": "section_start",
            "chapter": s_meta["title"],
            "chapterIndex": s_num,
            "marginRibbon": s_meta["ribbon"],
            "marginQuote": s_meta["subtitle"],
            "sectionBadge": s_meta["badge"],
            "title": s_meta["title"],
            "subtitle": s_meta["subtitle"],
            "author": "سید حسین عباس‌منش",
            "publisher": "",
            "paragraphs": [
                s_meta["overview"],
                f"مدت کل آموزش این جلسه: <strong>{session_data.get('duration_formatted', '')}</strong>",
                "لطفاً با قلبی باز، در مکانی آرام و با هماهنگی کامل ارتعاشی مطالعه این بخش را آغاز کنید."
            ],
            "callout": f"«آموزه‌های این جلسه به شما کمک می‌کند تا مقاومت‌های ذهنی را شناسایی کرده و خود را به آغوش جریان خیر هدایت بسپارید.»"
        })
        current_page_idx += 1

        # ۲. خوشه‌بندی سگمنت‌ها به صفحات متنی و صوتی (Content Pages)
        curr_segs = []
        curr_words = 0
        page_in_sess = 1

        for seg in segments:
            t = seg["text"].strip()
            words = len(t.split())
            curr_segs.append(seg)
            curr_words += words
            dur = curr_segs[-1]["end_sec"] - curr_segs[0]["start_sec"]

            # معیار شکست صفحه: حداقل ۱۵۰ ثانیه و دست‌کم ۲۵۰ کلمه، پایان جمله با نقطه یا علامت تعجب
            if dur >= 150 and (dur >= 210 or curr_words >= 320 or t.endswith(".") or t.endswith("!")):
                p_text = " ".join([s["text"] for s in curr_segs])
                p_polished = polish_persian_text(p_text)
                
                # تبدیل متن به پاراگراف‌های دلنشین
                raw_sentences = re.split(r'(?<=[.؟!])\s+', p_polished)
                paragraphs = []
                temp_p = []
                for s in raw_sentences:
                    temp_p.append(s)
                    if len(" ".join(temp_p).split()) >= 80:
                        paragraphs.append(" ".join(temp_p))
                        temp_p = []
                if temp_p:
                    paragraphs.append(" ".join(temp_p))

                # نشان‌گذاری جمله طلایی
                golden = find_golden_sentence(p_polished)
                if golden and paragraphs:
                    # جایگزینی با نگارش برجسته
                    for i_p, prg in enumerate(paragraphs):
                        if golden in prg:
                            paragraphs[i_p] = prg.replace(golden, f'<strong style="display: block; text-align: center; margin: 1.2rem 0; font-size: 1.08em; color: var(--ink-primary); line-height: 1.85;">{golden}</strong>')
                            break

                p_start = curr_segs[0]["start_sec"]
                p_end = curr_segs[-1]["end_sec"]
                p_dur = p_end - p_start
                p_title = generate_page_title(p_polished, s_num, page_in_sess)
                m_quote = find_margin_quote(p_polished)

                # ثبت در دیتای کتاب
                all_pages.append({
                    "pageIndex": current_page_idx,
                    "bookPageNum": str(current_page_idx),
                    "type": "content",
                    "chapter": s_meta["title"],
                    "chapterIndex": s_num,
                    "marginRibbon": f"{s_meta['ribbon']} — ص {current_page_idx}",
                    "marginQuote": m_quote,
                    "sectionBadge": s_meta["badge"],
                    "title": p_title,
                    "subtitle": f"بخش {page_in_sess} ({curr_segs[0]['start_time']} تا {curr_segs[-1]['end_time']})",
                    "author": "سید حسین عباس‌منش",
                    "publisher": "",
                    "paragraphs": paragraphs,
                    "callout": ""
                })

                # ثبت مشخصات برش صوت
                slice_manifest[current_page_idx] = {
                    "page": current_page_idx,
                    "session": s_num,
                    "start_sec": p_start,
                    "end_sec": p_end,
                    "duration": p_dur,
                    "source_audio": f"sources/audio/session_{s_num:02d}.mp3",
                    "output_audio": f"assets/audio/pages/page-{current_page_idx:03d}.mp3",
                    "title": p_title
                }

                current_page_idx += 1
                page_in_sess += 1
                curr_segs = []
                curr_words = 0

        # اگر سگمنت‌هایی در انتهای جلسه باقی مانده باشد
        if curr_segs:
            p_text = " ".join([s["text"] for s in curr_segs])
            p_polished = polish_persian_text(p_text)
            raw_sentences = re.split(r'(?<=[.؟!])\s+', p_polished)
            paragraphs = []
            temp_p = []
            for s in raw_sentences:
                temp_p.append(s)
                if len(" ".join(temp_p).split()) >= 70:
                    paragraphs.append(" ".join(temp_p))
                    temp_p = []
            if temp_p:
                paragraphs.append(" ".join(temp_p))

            golden = find_golden_sentence(p_polished)
            if golden and paragraphs:
                for i_p, prg in enumerate(paragraphs):
                    if golden in prg:
                        paragraphs[i_p] = prg.replace(golden, f'<strong style="display: block; text-align: center; margin: 1.2rem 0; font-size: 1.08em; color: var(--ink-primary); line-height: 1.85;">{golden}</strong>')
                        break

            p_start = curr_segs[0]["start_sec"]
            p_end = curr_segs[-1]["end_sec"]
            p_dur = p_end - p_start
            p_title = generate_page_title(p_polished, s_num, page_in_sess)
            m_quote = find_margin_quote(p_polished)

            all_pages.append({
                "pageIndex": current_page_idx,
                "bookPageNum": str(current_page_idx),
                "type": "content",
                "chapter": s_meta["title"],
                "chapterIndex": s_num,
                "marginRibbon": f"{s_meta['ribbon']} — ص {current_page_idx}",
                "marginQuote": m_quote,
                "sectionBadge": s_meta["badge"],
                "title": p_title,
                "subtitle": f"بخش {page_in_sess} ({curr_segs[0]['start_time']} تا {curr_segs[-1]['end_time']})",
                "author": "سید حسین عباس‌منش",
                "publisher": "",
                "paragraphs": paragraphs,
                "callout": ""
            })

            slice_manifest[current_page_idx] = {
                "page": current_page_idx,
                "session": s_num,
                "start_sec": p_start,
                "end_sec": p_end,
                "duration": p_dur,
                "source_audio": f"sources/audio/session_{s_num:02d}.mp3",
                "output_audio": f"assets/audio/pages/page-{current_page_idx:03d}.mp3",
                "title": p_title
            }
            current_page_idx += 1
            page_in_sess += 1

        # ۳. صفحه تمرینات عملی (اگر PDF وجود داشته باشد)
        if s_meta.get("pdf"):
            pdf_path = PDF_DIR / s_meta["pdf"]
            ex_data = extract_pdf_exercise(pdf_path)
            if ex_data and ex_data.get("paragraphs"):
                all_pages.append({
                    "pageIndex": current_page_idx,
                    "bookPageNum": str(current_page_idx),
                    "type": "exercise",
                    "chapter": s_meta["title"],
                    "chapterIndex": s_num,
                    "marginRibbon": f"{s_meta['ribbon']} — کارگاه عملی",
                    "marginQuote": "تمرین، شاه‌کلید تثبیت آگاهی‌ها در تار و پود ناخودآگاه است.",
                    "sectionBadge": "تمرین عملی",
                    "title": f"کارگاه و تمرین عملی {s_meta['badge']}",
                    "subtitle": "پاسخ به پرسش‌های خودشناسی و ثبت در دفترچه تمرین",
                    "author": "گروه تحقیقاتی عباس‌منش",
                    "publisher": "",
                    "paragraphs": ex_data["paragraphs"],
                    "callout": "«برای خلق نتایج پایدار، حتماً قلم بردارید و پاسخ‌های صادقانه خود را بنویسید.»"
                })
                current_page_idx += 1

    # اکنون صفحه ۲ (فهرست) را با سرفصل‌های واقعی پر می‌کنیم
    all_pages[1]["paragraphs"] = toc_items

    # نوشتن فایل نهایی assets/js/book-pages-data.js
    JS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with open(JS_OUTPUT, "w", encoding="utf-8") as f:
        f.write("/**\n")
        f.write(" * پایگاه داده دیجیتال کتاب «هم‌جهت با جریان خداوند»\n")
        f.write(" * پیاده‌سازی رسمی و حروف‌چینی دیجیتال با فونت ایران‌سنس\n")
        f.write(" * اثر: سید مرتضی (حسین) عباس‌منش\n")
        f.write(f" * مجموع صفحات: {len(all_pages)} صفحه نفیس\n")
        f.write(" */\n\n")
        f.write("const BOOK_PAGES_DATA = ")
        json.dump(all_pages, f, ensure_ascii=False, indent=2)
        f.write(";\n\n")
        f.write("if (typeof window !== 'undefined') {\n")
        f.write("  window.BOOK_PAGES_DATA = BOOK_PAGES_DATA;\n")
        f.write("}\n")

    # نوشتن مانفیست برش صدا
    MANIFEST_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(slice_manifest, f, ensure_ascii=False, indent=2)

    print(f"✅ با موفقیت {len(all_pages)} صفحه در {JS_OUTPUT} ایجاد شد.")
    print(f"✅ مانفیست برش {len(slice_manifest)} قطعه صوتی در {MANIFEST_OUTPUT} ذخیره گردید.")
    return len(all_pages), len(slice_manifest)

if __name__ == "__main__":
    build_all_pages()
