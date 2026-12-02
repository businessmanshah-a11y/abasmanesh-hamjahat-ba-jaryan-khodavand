import React, { useRef, useEffect, useState } from 'react';
import { motion, useInView } from 'framer-motion';
import { PenLine, CheckCircle2, Sparkles, ArrowLeft, BookOpen } from 'lucide-react';
import { SESSION_EXERCISES } from '../data/exercisesData';

export const ExercisesSection: React.FC = () => {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: '-80px' });
  const [savedCount, setSavedCount] = useState(0);

  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('hamjahat_reflections_v1') || '{}');
      const count = Object.values(saved).filter((v) => typeof v === 'string' && v.trim().length > 0).length;
      setSavedCount(count);
    } catch {
      setSavedCount(0);
    }
  }, []);

  return (
    <section
      id="exercises"
      ref={ref}
      className="bg-black py-20 md:py-28 px-4 md:px-6 overflow-hidden relative border-t border-white/5"
      dir="rtl"
    >
      {/* Subtle Ambient Gold Glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[650px] h-[350px] bg-gold-500/[0.04] blur-[140px] pointer-events-none rounded-full" />

      <div className="max-w-5xl mx-auto relative z-10">
        {/* Header */}
        <div className="text-center mb-12">
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 15 }}
            transition={{ duration: 0.6 }}
            className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 mb-3 bg-gold-500/10 border border-gold-500/30 text-gold-400 text-xs font-bold"
          >
            <PenLine className="w-3.5 h-3.5" />
            <span>کارگاه عملی و دفترچه خودآگاهی ۲۴ جلسه</span>
          </motion.div>

          <motion.h2
            initial={{ opacity: 0, y: 25 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 25 }}
            transition={{ duration: 0.7, delay: 0.1 }}
            className="text-2xl sm:text-4xl md:text-5xl text-white font-extrabold tracking-tight mb-4"
          >
            تمارین و سنجش درک آگاهی‌ها
          </motion.h2>

          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
            transition={{ duration: 0.7, delay: 0.2 }}
            className="text-white/70 text-xs sm:text-sm max-w-2xl mx-auto font-light leading-relaxed"
          >
            شنیدن بدون عمل کافی نیست؛ برای هر ۲۴ جلسه، تست‌های خودسنجی درک مفاهیم و تمرین‌های شخصی‌سازی‌شده خودآگاهی آماده شده تا پاسخ‌هایتان را فقط برای خودتان ثبت کنید و به یقین قلبی برسید.
          </motion.p>
        </div>

        {/* Two Highlight Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-10">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 30 }}
            transition={{ duration: 0.7, delay: 0.2 }}
            className="liquid-glass rounded-3xl p-6 border border-white/10 text-right"
          >
            <div className="flex items-center gap-2.5 text-gold-400 mb-3">
              <CheckCircle2 className="w-5 h-5" />
              <span className="text-xs font-bold">سنجش درک قوانین جلسه</span>
            </div>
            <h3 className="text-lg font-bold text-white mb-2">
              پرسش‌های کلیدی تثبیت مفاهیم
            </h3>
            <p className="text-white/65 text-xs sm:text-sm leading-relaxed font-light">
              تست‌های تعاملی برای هر جلسه تا مطمئن شوید ظرافت‌های قانون مومنتوم، توحید عملی، فراوانی و رهایی از مقاومت ذهن را عمیقاً درک کرده‌اید.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 30 }}
            transition={{ duration: 0.7, delay: 0.3 }}
            className="liquid-glass rounded-3xl p-6 border border-white/10 text-right"
          >
            <div className="flex items-center gap-2.5 text-gold-400 mb-3">
              <Sparkles className="w-5 h-5" />
              <span className="text-xs font-bold">دفترچه شخصی و محرمانه</span>
            </div>
            <h3 className="text-lg font-bold text-white mb-2">
              تمارین خودشناسی فقط برای خودتان
            </h3>
            <p className="text-white/65 text-xs sm:text-sm leading-relaxed font-light">
              تمرین‌های نگارشی شخصی‌سازی‌شده بدون نمره‌دهی؛ پاسخ‌های شما به صورت خودکار و محرمانه در مرورگر خودتان ذخیره می‌شود تا مسیر رشدتان را ببینید.
            </p>
          </motion.div>
        </div>

        {/* CTA Banner */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
          transition={{ duration: 0.7, delay: 0.4 }}
          className="liquid-glass rounded-3xl p-6 md:p-8 flex flex-col sm:flex-row items-center justify-between gap-5 border border-gold-500/20 bg-zinc-950/70"
        >
          <div className="text-center sm:text-right">
            <span className="text-gold-400 text-xs font-semibold block mb-1">
              پوشش کامل {SESSION_EXERCISES.length} جلسه • {savedCount > 0 ? `${savedCount} تمرین ثبت‌شده توسط شما` : 'آماده شروع تمرین اول'}
            </span>
            <h3 className="text-base md:text-xl font-bold text-white">
              ورود به کارگاه تمارین و دفترچه خودآگاهی دوره
            </h3>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <a
              href="exercises.html"
              className="rounded-full px-6 py-3 bg-white text-black text-xs sm:text-sm font-bold hover:bg-white/90 transition-all hover:scale-105 flex items-center gap-2 shadow-lg shadow-white/10"
            >
              <PenLine className="w-4 h-4" />
              <span>مشاهده تمارین ۲۴ جلسه</span>
              <ArrowLeft className="w-4 h-4" />
            </a>
            <a
              href="reader.html"
              className="liquid-glass liquid-glass-interactive rounded-full px-5 py-3 text-white text-xs font-semibold flex items-center gap-2"
            >
              <BookOpen className="w-4 h-4 text-gold-400" />
              <span>کتابخوان آنلاین</span>
            </a>
          </div>
        </motion.div>
      </div>
    </section>
  );
};
