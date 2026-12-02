import React, { useState, useEffect } from 'react';
import { BookOpen, Headphones, Sparkles, ArrowUpRight, Menu, X, PenLine } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export const Navbar: React.FC = () => {
  const [scrolled, setScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 30);
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 px-4 md:px-8 py-4 transition-all duration-300">
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
        className={`liquid-glass max-w-5xl mx-auto px-3.5 sm:px-5 md:px-6 py-2.5 sm:py-3 rounded-full flex items-center justify-between gap-2 transition-all duration-500 ${
          scrolled ? 'bg-black/85 backdrop-blur-xl shadow-2xl shadow-black/90' : 'bg-black/40 backdrop-blur-md'
        }`}
      >
        {/* Right: Brand Title */}
        <a href="index.html#hero" className="flex items-center gap-2 sm:gap-2.5 group min-w-0">
          <div className="w-7 h-7 sm:w-8 sm:h-8 rounded-full bg-white/10 flex items-center justify-center text-white transition-transform duration-300 group-hover:scale-105 shrink-0">
            <Sparkles className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gold-400" />
          </div>
          <span className="text-white font-semibold text-xs sm:text-base tracking-normal whitespace-nowrap truncate">
            هم‌جهت با جریان خداوند
          </span>
        </a>

        {/* Center: Desktop Navigation Links (Clean Persian, No clutter) */}
        <div className="hidden md:flex items-center gap-6">
          <a
            href="index.html#audiobook"
            className="text-white/75 hover:text-white text-xs font-medium transition-colors flex items-center gap-1.5"
          >
            <Headphones className="w-3.5 h-3.5 text-gold-400" />
            <span>۲۴ جلسه صوتی</span>
          </a>
          <a
            href="exercises.html"
            className="text-white/75 hover:text-white text-xs font-medium transition-colors flex items-center gap-1.5"
          >
            <PenLine className="w-3.5 h-3.5 text-gold-400" />
            <span>تمارین ۲۴ جلسه</span>
          </a>
          <a
            href="index.html#about"
            className="text-white/75 hover:text-white text-xs font-medium transition-colors"
          >
            درباره دوره
          </a>
          <a
            href="index.html#philosophy"
            className="text-white/75 hover:text-white text-xs font-medium transition-colors"
          >
            قانون جریان خیر
          </a>
        </div>

        {/* Left: Direct Reader Link */}
        <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
          <a
            href="reader.html"
            className="liquid-glass liquid-glass-interactive rounded-full px-3 sm:px-4 md:px-5 py-1.5 sm:py-2 text-white text-[11px] sm:text-xs font-medium flex items-center gap-1.5 group whitespace-nowrap"
          >
            <BookOpen className="w-3.5 h-3.5 text-gold-400 shrink-0" />
            <span>کتابخوان آنلاین</span>
            <ArrowUpRight className="hidden sm:block w-3 h-3 text-white/50 group-hover:text-white transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
          </a>

          {/* Mobile hamburger */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-1.5 sm:p-2 text-white/80 hover:text-white transition-colors shrink-0"
            aria-label="منو"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </motion.div>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.98 }}
            transition={{ duration: 0.2 }}
            className="md:hidden mt-3 max-w-5xl mx-auto liquid-glass rounded-2xl p-4 flex flex-col gap-3 text-right bg-black/95 backdrop-blur-2xl border border-white/10"
          >
            <a
              href="index.html#audiobook"
              onClick={() => setMobileMenuOpen(false)}
              className="text-white/90 hover:text-white py-2.5 text-sm flex items-center justify-between border-b border-white/5"
            >
              <span>دوره صوتی ۲۴ جلسه (کامل)</span>
              <Headphones className="w-4 h-4 text-gold-400" />
            </a>
            <a
              href="exercises.html"
              onClick={() => setMobileMenuOpen(false)}
              className="text-white/90 hover:text-white py-2.5 text-sm flex items-center justify-between border-b border-white/5"
            >
              <span>تمارین و دفترچه خودآگاهی ۲۴ جلسه</span>
              <PenLine className="w-4 h-4 text-gold-400" />
            </a>
            <a
              href="index.html#about"
              onClick={() => setMobileMenuOpen(false)}
              className="text-white/90 hover:text-white py-2.5 text-sm border-b border-white/5"
            >
              درباره هم‌جهت با جریان خداوند
            </a>
            <a
              href="index.html#philosophy"
              onClick={() => setMobileMenuOpen(false)}
              className="text-white/90 hover:text-white py-2.5 text-sm border-b border-white/5"
            >
              قانون جریان خیر
            </a>
            <a
              href="reader.html"
              className="liquid-glass rounded-xl py-3 px-4 text-center text-white text-sm font-medium flex items-center justify-center gap-2 mt-1"
            >
              <BookOpen className="w-4 h-4 text-gold-400" />
              <span>ورود به کتابخوان آنلاین (۷۳۶ صفحه)</span>
            </a>
          </motion.div>
        )}
      </AnimatePresence>
    </nav>
  );
};
