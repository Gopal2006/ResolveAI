"use client";

import { useState, useEffect, useCallback } from "react";
import {
  ShieldCheck,
  FileSearch,
  Scale,
  Clock,
  ChevronLeft,
  ChevronRight,
  Quote,
  Sparkles,
  CheckCircle2,
} from "@/components/icons";

interface ImpactSlide {
  id: string;
  badge: string;
  title: string;
  description: string;
  stats: {
    label: string;
    value: string;
    subtext: string;
    icon: typeof FileSearch;
  }[];
  testimonial: {
    quote: string;
    author: string;
    role: string;
  };
}

const SLIDES: ImpactSlide[] = [
  {
    id: "case-clarity",
    badge: "Illustrative workflow preview",
    title: "Turn scattered receipts into a structured case",
    description:
      "Upload invoices, emails, and chat logs. ResolveAI extracts timelines, parties, and key facts with source citations.",
    stats: [
      {
        label: "Evidence Extraction",
        value: "Source-Linked",
        subtext: "Every fact tied to your uploaded files",
        icon: FileSearch,
      },
      {
        label: "Preparation Time",
        value: "Minutes",
        subtext: "Instead of hours sorting documents",
        icon: Clock,
      },
    ],
    testimonial: {
      quote:
        "Having all my airline emails and receipts organized into a single timeline made my complaint letter clear and effortless to submit.",
      author: "A. M.",
      role: "Illustrative consumer case",
    },
  },
  {
    id: "consumer-rights",
    badge: "Illustrative workflow preview",
    title: "Grounded in consumer protection standards",
    description:
      "Identify applicable consumer rights, warranty obligations, and escalation paths tailored to your dispute.",
    stats: [
      {
        label: "Case Structure",
        value: "Step-by-Step",
        subtext: "Guided chronologies & demand drafts",
        icon: Scale,
      },
      {
        label: "Workspace Privacy",
        value: "Private",
        subtext: "Your documents stay in your workspace",
        icon: ShieldCheck,
      },
    ],
    testimonial: {
      quote:
        "I didn't know where to start with a disputed contractor invoice. The structured summary helped me present the exact facts.",
      author: "R. K.",
      role: "Illustrative consumer case",
    },
  },
  {
    id: "resolution-ready",
    badge: "Illustrative workflow preview",
    title: "Prepare confident, evidence-backed complaints",
    description:
      "Generate clear, professional summaries and next-step checklists ready for merchant support or consumer forums.",
    stats: [
      {
        label: "Document Formats",
        value: "PDF & Images",
        subtext: "Bills, screenshots, and correspondence",
        icon: Sparkles,
      },
      {
        label: "Actionable Output",
        value: "Ready to Send",
        subtext: "Clear, factual complaint drafts",
        icon: CheckCircle2,
      },
    ],
    testimonial: {
      quote:
        "Instead of emotional back-and-forth emails, I had a concise, fact-checked summary with every date and amount clearly listed.",
      author: "S. T.",
      role: "Illustrative consumer case",
    },
  },
];

export function RegisterImpactPanel() {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  const nextSlide = useCallback(() => {
    setActiveIndex((prev) => (prev + 1) % SLIDES.length);
  }, []);

  const prevSlide = useCallback(() => {
    setActiveIndex((prev) => (prev - 1 + SLIDES.length) % SLIDES.length);
  }, []);

  useEffect(() => {
    if (isPaused) return;
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }
    const timer = setInterval(nextSlide, 6500);
    return () => clearInterval(timer);
  }, [isPaused, nextSlide]);

  const slide = SLIDES[activeIndex];

  return (
    <section
      aria-label="ResolveAI platform highlights"
      className="relative flex h-full w-full flex-col justify-center gap-6 overflow-hidden rounded-2xl bg-gradient-to-br from-[#0F172A] via-[#1E1B4B] to-[#0F766E] p-6 text-white shadow-xl xl:p-8"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
      onFocus={() => setIsPaused(true)}
      onBlur={() => setIsPaused(false)}
    >
      {/* Subtle decorative background accents */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full bg-teal-400/10 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-24 -left-16 h-72 w-72 rounded-full bg-indigo-400/15 blur-3xl"
      />

      {/* Top badge */}
      <div className="relative z-10 flex items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium text-teal-200 backdrop-blur-sm">
          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
          {slide.badge}
        </span>
        <span className="text-xs font-medium text-slate-300">
          {activeIndex + 1} / {SLIDES.length}
        </span>
      </div>

      {/* Center visual cards: Stats + Testimonial */}
      <div
        key={slide.id}
        className="relative z-10 space-y-3 animate-[fadeIn_350ms_ease-out]"
      >
        {/* Stat cards */}
        <div className="grid grid-cols-2 gap-3 xl:gap-4">
          {slide.stats.map((stat) => {
            const Icon = stat.icon;
            return (
              <div
                key={stat.label}
                className="rounded-xl border border-white/15 bg-white/10 p-3 backdrop-blur-md transition-colors duration-200 hover:bg-white/15 xl:p-4"
              >
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-200">
                    {stat.label}
                  </span>
                  <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-teal-400/20 text-teal-200">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                </div>
                <p className="text-xl font-semibold tracking-tight text-white">
                  {stat.value}
                </p>
                <p className="mt-1 text-xs text-slate-300">{stat.subtext}</p>
              </div>
            );
          })}
        </div>

        {/* Testimonial card */}
        <div className="rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-md xl:p-5">
          <Quote
            className="mb-2 h-5 w-5 text-teal-300/80"
            aria-hidden="true"
          />
          <p className="text-sm leading-relaxed text-slate-100">
            &ldquo;{slide.testimonial.quote}&rdquo;
          </p>
          <div className="mt-3 flex items-center gap-2 text-xs text-slate-300">
            <span className="font-semibold text-white">
              {slide.testimonial.author}
            </span>
            <span aria-hidden="true">&middot;</span>
            <span>{slide.testimonial.role}</span>
          </div>
        </div>
      </div>

      {/* Bottom headline + carousel controls */}
      <div className="relative z-10 space-y-3 xl:space-y-4">
        <div
          key={`${slide.id}-copy`}
          className="space-y-1 text-center animate-[fadeIn_350ms_ease-out] lg:text-left xl:space-y-1.5"
        >
          <h2 className="text-xl font-semibold tracking-tight text-white xl:text-2xl">
            {slide.title}
          </h2>
          <p className="text-sm leading-relaxed text-slate-200">
            {slide.description}
          </p>
        </div>

        <div className="flex items-center justify-between pt-2">
          <button
            type="button"
            onClick={prevSlide}
            aria-label="Previous highlight"
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/20 bg-white/10 text-white transition-colors hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </button>

          <div
            className="flex items-center gap-2"
            role="tablist"
            aria-label="Highlight slides"
          >
            {SLIDES.map((s, idx) => (
              <button
                key={s.id}
                type="button"
                role="tab"
                aria-selected={idx === activeIndex}
                aria-label={`Show highlight ${idx + 1}: ${s.title}`}
                onClick={() => setActiveIndex(idx)}
                className={`h-2 rounded-full transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white ${
                  idx === activeIndex
                    ? "w-6 bg-teal-300"
                    : "w-2 bg-white/35 hover:bg-white/60"
                }`}
              />
            ))}
          </div>

          <button
            type="button"
            onClick={nextSlide}
            aria-label="Next highlight"
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/20 bg-white/10 text-white transition-colors hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </section>
  );
}

