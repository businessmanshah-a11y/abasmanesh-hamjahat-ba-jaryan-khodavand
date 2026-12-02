import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  PenLine,
  CheckCircle2,
  XCircle,
  BookOpen,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Save,
} from 'lucide-react';
import { Navbar } from './components/Navbar';
import { Footer } from './components/Footer';
import { SESSION_EXERCISES, SessionExercise } from './data/exercisesData';

const STORAGE_QUIZ_KEY = 'hamjahat_quiz_answers_v1';
const STORAGE_REFLECT_KEY = 'hamjahat_reflections_v1';

export const ExercisesApp: React.FC = () => {
  const [activeSessionNum, setActiveSessionNum] = useState<number>(1);
  const [quizAnswers, setQuizAnswers] = useState<Record<string, number>>({});
  const [reflections, setReflections] = useState<Record<string, string>>({});
  const [saveToast, setSaveToast] = useState<string>('');

  useEffect(() => {
    try {
      const q = JSON.parse(localStorage.getItem(STORAGE_QUIZ_KEY) || '{}');
      const r = JSON.parse(localStorage.getItem(STORAGE_REFLECT_KEY) || '{}');
      setQuizAnswers(q);
      setReflections(r);
    } catch {
      // ignore storage errors
    }

    const params = new URLSearchParams(window.location.search);
    const sParam = parseInt(params.get('session') || '1', 10);
    if (sParam >= 1 && sParam <= SESSION_EXERCISES.length) {
      setActiveSessionNum(sParam);
    }
  }, []);

  const currentExercise: SessionExercise =
    SESSION_EXERCISES.find((s) => s.session === activeSessionNum) || SESSION_EXERCISES[0];

  const handleSelectQuiz = (qId: string, optionIdx: number) => {
    const next = { ...quizAnswers, [qId]: optionIdx };
    setQuizAnswers(next);
    try {
      localStorage.setItem(STORAGE_QUIZ_KEY, JSON.stringify(next));
    } catch {}
  };

  const handleReflectionChange = (rId: string, value: string) => {
    const next = { ...reflections, [rId]: value };
    setReflections(next);
    try {
      localStorage.setItem(STORAGE_REFLECT_KEY, JSON.stringify(next));
      setSaveToast('ذخیره خودکار در دفترچه شخصی شما انجام شد');
      setTimeout(() => setSaveToast(''), 2000);
    } catch {}
  };

  const completedSessionsCount = SESSION_EXERCISES.filter((s) =>
    s.reflections.some((r) => (reflections[r.id] || '').trim().length > 0)
  ).length;

  const handleExportNotes = () => {
    const lines: string[] = [
      'دفترچه تمارین و خودآگاهی — دوره هم‌جهت با جریان خداوند',
      '================================================================',
      '',
    ];
    SESSION_EXERCISES.forEach((s) => {
      const hasAny = s.reflections.some((r) => (reflections[r.id] || '').trim().length > 0);
      if (!hasAny) return;
      lines.push(`### ${s.title}`);
      lines.push(`اصل محوری: ${s.corePrinciple}`);
      s.reflections.forEach((r) => {
        const val = (reflections[r.id] || '').trim();
        if (val) {
          lines.push(`\n- ${r.title}:`);
          lines.push(val);
        }
      });
      lines.push('\n----------------------------------------------------------------\n');
    });

    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'hamjahat-exercises-journal.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-black min-h-screen text-white selection:bg-gold-500/30 selection:text-white flex flex-col" dir="rtl">
      <Navbar />

      <main className="flex-1 pt-28 md:pt-36 pb-20 px-4 md:px-6 max-w-6xl mx-auto w-full">
        {/* Page Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-10"
        >
          <div className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 mb-4 bg-gold-500/10 border border-gold-500/30 text-gold-400 text-xs font-bold">
            <PenLine className="w-3.5 h-3.5" />
            <span>کارگاه عملی ۲۴ جلسه • شخصی‌سازی‌شده برای رشد فردی شما</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight mb-3">
            تمارین و دفترچه خودآگاهی دوره
          </h1>
          <p className="text-white/65 text-xs sm:text-sm max-w-2xl mx-auto font-light leading-relaxed">
            این فضا متعلق به خودِ شماست؛ بدون نمره و قضاوت بیرونی. با پاسخ صادقانه به پرسش‌ها و ثبت تاملات شخصی در دفترچه، آگاهی‌های هر جلسه را در عمق وجودتان نهادینه کنید.
          </p>

          {/* Progress & Export Bar */}
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <div className="liquid-glass rounded-full px-4 py-2 text-xs text-white/80 flex items-center gap-2">
              <Sparkles className="w-3.5 h-3.5 text-gold-400" />
              <span>پیشرفت دفترچه شما: {completedSessionsCount} از ۲۴ جلسه</span>
            </div>
            <button
              onClick={handleExportNotes}
              className="liquid-glass liquid-glass-interactive rounded-full px-4 py-2 text-xs text-white flex items-center gap-2 cursor-pointer"
            >
              <Download className="w-3.5 h-3.5 text-gold-400" />
              <span>دریافت خروجی متنی نوشته‌های من</span>
            </button>
          </div>
        </motion.div>

        {/* Session Selector Pills (1..24) */}
        <div className="liquid-glass rounded-3xl p-4 md:p-5 mb-8 border border-white/10">
          <div className="flex items-center justify-between mb-3 px-1">
            <span className="text-xs font-bold text-gold-400">انتخاب جلسه (۱ تا ۲۴):</span>
            {saveToast && (
              <span className="text-[11px] text-emerald-400 flex items-center gap-1">
                <Save className="w-3 h-3" />
                {saveToast}
              </span>
            )}
          </div>
          <div className="grid grid-cols-6 sm:grid-cols-12 gap-2">
            {SESSION_EXERCISES.map((s) => {
              const isActive = s.session === activeSessionNum;
              const isDone = s.reflections.some((r) => (reflections[r.id] || '').trim().length > 0);
              return (
                <button
                  key={s.session}
                  onClick={() => setActiveSessionNum(s.session)}
                  className={`py-2 rounded-xl text-xs font-bold transition-all cursor-pointer relative border ${
                    isActive
                      ? 'bg-gold-500 text-black border-gold-400 shadow-lg shadow-gold-500/20'
                      : isDone
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40 hover:bg-emerald-500/25'
                      : 'bg-white/5 text-white/75 border-white/10 hover:bg-white/15'
                  }`}
                >
                  جلسه {s.session}
                </button>
              );
            })}
          </div>
        </div>

        {/* Active Session Workspace */}
        <motion.div
          key={currentExercise.session}
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="space-y-6"
        >
          {/* Session Overview Banner */}
          <div className="liquid-glass rounded-3xl p-6 md:p-8 border border-white/10 bg-zinc-950/80">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <span className="px-3 py-1 rounded-full bg-gold-500/15 text-gold-400 text-[11px] font-bold">
                    جلسه {currentExercise.session} از ۲۴
                  </span>
                  {currentExercise.hasOfficialPdf && (
                    <span className="px-3 py-1 rounded-full bg-white/10 text-white/75 text-[11px] flex items-center gap-1">
                      <FileText className="w-3 h-3 text-gold-400" />
                      <span>منطبق با PDF رسمی جلسه</span>
                    </span>
                  )}
                </div>
                <h2 className="text-xl sm:text-2xl font-extrabold text-white">
                  {currentExercise.title}
                </h2>
              </div>

              <a
                href={`reader.html?page=${currentExercise.startPage}`}
                className="liquid-glass liquid-glass-interactive rounded-full px-5 py-2.5 text-xs font-semibold text-white flex items-center gap-2 self-start md:self-auto shrink-0"
              >
                <BookOpen className="w-4 h-4 text-gold-400" />
                <span>مرور متن و صوت جلسه در کتابخوان</span>
              </a>
            </div>

            <div className="rounded-2xl p-4 bg-black/50 border border-gold-500/20 text-white/85 text-xs sm:text-sm leading-relaxed">
              <strong className="text-gold-400 ml-1">اصل کلیدی:</strong>
              {currentExercise.corePrinciple}
            </div>
          </div>

          {/* Part 1: Comprehension Self-Check Quiz */}
          <div className="liquid-glass rounded-3xl p-6 md:p-8 border border-white/10">
            <div className="flex items-center gap-2 text-gold-400 mb-5">
              <CheckCircle2 className="w-5 h-5" />
              <h3 className="text-lg font-bold text-white">
                بخش اول: سنجش درک و تثبیت قانون جلسه
              </h3>
            </div>

            <div className="space-y-6">
              {currentExercise.quiz.map((q, qIdx) => {
                const selected = quizAnswers[q.id];
                const hasAnswered = selected !== undefined;
                return (
                  <div key={q.id} className="rounded-2xl p-5 bg-black/40 border border-white/10">
                    <p className="text-sm sm:text-base font-semibold text-white mb-4 leading-relaxed">
                      {qIdx + 1}. {q.question}
                    </p>
                    <div className="space-y-2.5">
                      {q.options.map((opt, optIdx) => {
                        const isSelected = selected === optIdx;
                        const isCorrect = optIdx === q.correctIndex;
                        let btnStyle =
                          'bg-white/5 border-white/10 text-white/80 hover:bg-white/10 hover:border-white/25';
                        if (hasAnswered) {
                          if (isCorrect) {
                            btnStyle = 'bg-emerald-500/15 border-emerald-500/60 text-emerald-200';
                          } else if (isSelected) {
                            btnStyle = 'bg-rose-500/15 border-rose-500/60 text-rose-200';
                          } else {
                            btnStyle = 'bg-white/[0.02] border-white/5 text-white/40';
                          }
                        }

                        return (
                          <button
                            key={optIdx}
                            onClick={() => handleSelectQuiz(q.id, optIdx)}
                            className={`w-full text-right p-3.5 rounded-xl border text-xs sm:text-sm transition-all flex items-center justify-between gap-3 cursor-pointer ${btnStyle}`}
                          >
                            <span>{opt}</span>
                            {hasAnswered && isCorrect && (
                              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                            )}
                            {hasAnswered && isSelected && !isCorrect && (
                              <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                            )}
                          </button>
                        );
                      })}
                    </div>

                    {hasAnswered && (
                      <div className="mt-4 p-3.5 rounded-xl bg-gold-500/10 border border-gold-500/25 text-xs sm:text-sm text-white/90 leading-relaxed">
                        <span className="text-gold-400 font-bold ml-1">نکته آگاهی:</span>
                        {q.explanation}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Part 2: Personal Reflection & Awareness Journal */}
          <div className="liquid-glass rounded-3xl p-6 md:p-8 border border-white/10">
            <div className="flex items-center gap-2 text-gold-400 mb-2">
              <PenLine className="w-5 h-5" />
              <h3 className="text-lg font-bold text-white">
                بخش دوم: تمرین شخصی خودآگاهی (فقط برای خودتان)
              </h3>
            </div>
            <p className="text-white/55 text-xs mb-6">
              این بخش برای نمره‌دهی نیست؛ با خودتان روراست باشید و احساسات و تعهدات قلبی‌تان را بنویسید. تمام نوشته‌ها روی دستگاه خودتان ذخیره می‌شوند.
            </p>

            <div className="space-y-6">
              {currentExercise.reflections.map((r) => (
                <div key={r.id} className="rounded-2xl p-5 bg-black/40 border border-white/10">
                  <h4 className="text-sm sm:text-base font-bold text-gold-400 mb-2">{r.title}</h4>
                  <p className="text-xs sm:text-sm text-white/80 leading-relaxed mb-4">{r.prompt}</p>
                  <textarea
                    rows={4}
                    value={reflections[r.id] || ''}
                    onChange={(e) => handleReflectionChange(r.id, e.target.value)}
                    placeholder={r.placeholder}
                    className="w-full rounded-xl bg-zinc-950/90 border border-white/15 focus:border-gold-400/60 outline-none p-3.5 text-xs sm:text-sm text-white placeholder:text-white/30 leading-relaxed transition-colors resize-y"
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Bottom Prev / Next Session Navigation */}
          <div className="flex items-center justify-between pt-2">
            <button
              disabled={activeSessionNum <= 1}
              onClick={() => {
                setActiveSessionNum((n) => Math.max(1, n - 1));
                window.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              className="liquid-glass rounded-full px-5 py-2.5 text-xs font-semibold flex items-center gap-2 disabled:opacity-30 cursor-pointer"
            >
              <ChevronRight className="w-4 h-4 text-gold-400" />
              <span>جلسه قبل</span>
            </button>

            <button
              disabled={activeSessionNum >= SESSION_EXERCISES.length}
              onClick={() => {
                setActiveSessionNum((n) => Math.min(SESSION_EXERCISES.length, n + 1));
                window.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              className="liquid-glass rounded-full px-5 py-2.5 text-xs font-semibold flex items-center gap-2 disabled:opacity-30 cursor-pointer"
            >
              <span>جلسه بعد</span>
              <ChevronLeft className="w-4 h-4 text-gold-400" />
            </button>
          </div>
        </motion.div>
      </main>

      <Footer />
    </div>
  );
};

export default ExercisesApp;
