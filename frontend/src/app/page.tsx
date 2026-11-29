import type { Metadata } from "next";
import Image from "next/image";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  FileCheck2,
  FileText,
  Lock,
  Search,
  ShieldCheck,
  Upload,
} from "@/components/icons";
import { PublicNav, PublicFooter } from "@/components/layout/public-nav";
import SpecularButton from "@/components/ui/specular-button";

export const metadata: Metadata = {
  title: "ResolveAI — Know your rights. Find your way forward.",
  description:
    "Understand your consumer issues, organise your evidence, and discover practical next steps with AI powered assistance.",
  openGraph: {
    title: "ResolveAI — Know your rights. Find your way forward.",
    description:
      "Understand your consumer issues, organise your evidence, and discover practical next steps with AI powered assistance.",
    type: "website",
  },
};

const steps = [
  {
    number: "01",
    title: "Describe your issue",
    description:
      "Explain what happened in ordinary language. Add purchase details, seller information, and what outcome you want.",
  },
  {
    number: "02",
    title: "Add relevant documents",
    description:
      "Upload invoices, warranty cards, service reports, emails, or photos. Accepted formats include PDF, JPEG, PNG, and TXT.",
  },
  {
    number: "03",
    title: "Let ResolveAI analyse the information",
    description:
      "ResolveAI extracts key dates, amounts, and terms from your files, then builds a clear timeline for your review.",
  },
  {
    number: "04",
    title: "Understand relevant rights and findings",
    description:
      "See how your evidence relates to consumer protection provisions, with direct source references and clear uncertainty notes.",
  },
  {
    number: "05",
    title: "Prepare your next action",
    description:
      "Generate an editable complaint draft or escalation message, review every detail yourself, and decide how to proceed.",
  },
];

const capabilities = [
  {
    icon: Upload,
    title: "Document understanding",
    description:
      "Reads uploaded invoices, warranty cards, and service reports using OCR so you do not have to retype every detail.",
  },
  {
    icon: FileCheck2,
    title: "Evidence organisation",
    description:
      "Extracts dates, amounts, and claims into a structured timeline where you confirm or correct every single fact.",
  },
  {
    icon: BookOpen,
    title: "Consumer rights research",
    description:
      "Retrieves relevant provisions from the Consumer Protection Act, 2019 and related rules based on your situation.",
  },
  {
    icon: Search,
    title: "Source references",
    description:
      "Links findings back to your uploaded documents and specific legal sections so nothing feels like a black box.",
  },
  {
    icon: FileText,
    title: "Complaint drafting",
    description:
      "Prepares clear escalation emails and formal complaint drafts that you can edit, copy, and verify before sending.",
  },
  {
    icon: CheckCircle2,
    title: "Practical next steps",
    description:
      "Highlights missing information, contradictions between documents, and concrete actions you can take next.",
  },
];

const trustPrinciples = [
  {
    icon: FileCheck2,
    title: "Evidence before conclusions",
    description:
      "Every finding shows which user document or confirmed fact supports it, separated clearly from AI interpretation.",
  },
  {
    icon: BookOpen,
    title: "Traceable legal references",
    description:
      "Relevant statutory provisions are cited with section numbers. If no reliable source is found, ResolveAI says so.",
  },
  {
    icon: ShieldCheck,
    title: "Honest about uncertainty",
    description:
      "Missing dates, conflicting service reports, or unclear warranty terms are flagged openly instead of being glossed over.",
  },
  {
    icon: Lock,
    title: "You stay in control",
    description:
      "You review extracted facts, edit every draft, and choose when to act. Cases are private to your account.",
  },
];

const faqs = [
  {
    q: "What is ResolveAI?",
    a: "ResolveAI is an AI powered consumer rights assistant that helps you organise complaint details, review uploaded evidence, understand potentially applicable consumer laws, and prepare clear communications.",
  },
  {
    q: "How does it analyse my documents?",
    a: "When you upload an invoice, warranty card, or email, ResolveAI extracts the text and identifies key facts such as dates, amounts, and terms. You can confirm or reject each extracted fact before running an analysis.",
  },
  {
    q: "Can it help me understand warranty and refund issues?",
    a: "Yes. ResolveAI is built for common consumer disputes including defective products, warranty rejections, refund delays, and service deficiencies under the Consumer Protection Act, 2019.",
  },
  {
    q: "Does it provide legal advice?",
    a: "No. ResolveAI is an information and case preparation tool, not a law firm or lawyer. It provides structured guidance and source references to help you understand your options, not formal legal advice.",
  },
  {
    q: "Does it file complaints on my behalf?",
    a: "No. ResolveAI helps you prepare your case, timeline, and complaint drafts, but you review and send any communication or file any formal complaint yourself.",
  },
  {
    q: "What documents can I upload?",
    a: "You can upload PDF, JPEG, PNG, and TXT files up to 25 MB each, such as purchase invoices, warranty documents, service centre job sheets, and email screenshots.",
  },
  {
    q: "How reliable are its AI generated findings?",
    a: "Findings are grounded in your uploaded documents and retrieved legal texts, and any gaps or contradictions are highlighted. However, AI output can still be incomplete, so you should always review sources and drafts before acting.",
  },
  {
    q: "What happens to my uploaded documents?",
    a: "Your cases and documents are private to your account. You can delete individual documents or your case data whenever you choose.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex flex-col min-h-screen bg-[#F8FAFC] text-[#111827]">
      <PublicNav />

      <main className="flex-1">
        {/* Section 2 — Hero */}
        <section className="bg-white border-b border-slate-200">
          <div className="mx-auto max-w-6xl px-6 py-16 md:py-24">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
              {/* Left column */}
              <div className="lg:col-span-6">
                <div className="mb-4 inline-flex items-center gap-2 rounded-lg border border-[#3730A3]/20 bg-[#EEF2FF] px-3 py-1.5 text-xs font-medium text-[#3730A3]">
                  <Image src="/icon-192.png" alt="" width={16} height={16} className="rounded" />
                  <span>Consumer Rights Assistant · India</span>
                </div>

                <h1 className="text-4xl md:text-5xl font-semibold tracking-tight text-slate-900 leading-[1.1] max-w-[680px] [text-wrap:balance] mb-5">
                  Know your rights.
                  <br />
                  Find your way forward.
                </h1>

                <p className="text-base md:text-lg text-slate-600 leading-relaxed max-w-[680px] [text-wrap:pretty] mb-8">
                  Understand your consumer issues, organise your evidence and discover practical next steps with AI powered assistance.
                </p>

                <div className="flex flex-wrap items-center gap-3 mb-6">
                  <SpecularButton
                    href="/register"
                    size="md"
                    radius={10}
                    tint="#3730A3"
                    tintOpacity={0.96}
                    textColor="#ffffff"
                    lineColor="#c7d2fe"
                    baseColor="#312E81"
                    intensity={1.1}
                    idleIntensity={0.4}
                    glow={0.85}
                    followMouse
                    proximity={220}
                  >
                    Start a complaint
                    <ArrowRight size={16} />
                  </SpecularButton>
                  <SpecularButton
                    href="/#how-it-works"
                    size="md"
                    radius={10}
                    tint="#64748B"
                    tintOpacity={0.07}
                    textColor="#374151"
                    lineColor="#94a3b8"
                    baseColor="#cbd5e1"
                    intensity={0.9}
                    idleIntensity={0.25}
                    glow={0.5}
                    followMouse
                    proximity={200}
                    style={{ border: "1px solid #e2e8f0" }}
                  >
                    See how it works
                  </SpecularButton>
                </div>

                <p className="text-xs text-slate-500">
                  Private by default · Evidence cited · You stay in control
                </p>
              </div>

              {/* Right column — Realistic ResolveAI application preview */}
              <div className="lg:col-span-6">
                <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4 shadow-sm">
                  <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
                    {/* Preview header */}
                    <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-4 py-3 bg-slate-50/70">
                      <div className="min-w-0">
                        <p className="text-xs font-mono text-slate-500">
                          Illustrative example · CASE-2026-0418
                        </p>
                        <p className="text-sm font-semibold text-slate-900 truncate">
                          Laptop display defect during warranty
                        </p>
                      </div>
                      <span className="shrink-0 rounded-md bg-[#EEF2FF] px-2.5 py-1 text-xs font-medium text-[#3730A3]">
                        Analysis ready
                      </span>
                    </div>

                    {/* Preview body */}
                    <div className="p-4 space-y-3">
                      {/* Documents row */}
                      <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                        <p className="text-xs font-medium text-slate-500 mb-2">
                          Uploaded evidence (3 files)
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {["Invoice_Mar2026.pdf", "Warranty_Card.jpg", "Service_Report.pdf"].map(
                            (file) => (
                              <span
                                key={file}
                                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700"
                              >
                                <FileText size={12} className="text-slate-400" />
                                {file}
                              </span>
                            ),
                          )}
                        </div>
                      </div>

                      {/* Finding */}
                      <div className="rounded-lg border border-slate-200 bg-white p-3">
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <span className="text-xs font-semibold text-[#3730A3]">
                            Supported by uploaded invoice
                          </span>
                          <span className="text-xs font-mono text-slate-500">
                            CPA 2019 · §2(10)
                          </span>
                        </div>
                        <p className="text-sm text-slate-800 leading-relaxed">
                          Purchase dated 14 Mar 2026 (₹1,34,990) falls within the 1 year comprehensive warranty. Service centre claim of physical damage is disputed.
                        </p>
                      </div>

                      {/* Next step */}
                      <div className="rounded-lg border border-[#3730A3]/20 bg-[#EEF2FF]/60 p-3 flex items-center justify-between gap-3">
                        <div>
                          <p className="text-xs font-semibold text-[#3730A3]">
                            Recommended next step
                          </p>
                          <p className="text-xs text-slate-700 mt-0.5">
                            Review draft escalation email to seller support
                          </p>
                        </div>
                        <span className="text-xs font-semibold text-[#3730A3] shrink-0">
                          Open draft →
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Section 3 — Product value proposition */}
        <section className="py-16 md:py-20 bg-[#F8FAFC] border-b border-slate-200">
          <div className="mx-auto max-w-6xl px-6">
            <div className="grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
              <div className="md:col-span-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#3730A3] mb-2">
                  The problem
                </p>
                <h2 className="text-2xl md:text-3xl font-semibold text-slate-900 [text-wrap:balance]">
                  Having the receipts is not the same as knowing what to do next.
                </h2>
              </div>
              <div className="md:col-span-7 space-y-4 text-base text-slate-600 leading-relaxed [text-wrap:pretty]">
                <p>
                  When a product fails or a refund is delayed, most consumers are left with scattered invoices, chat screenshots, and unanswered emails. Knowing which details matter or how consumer law applies can feel overwhelming.
                </p>
                <p>
                  ResolveAI brings your documents and timeline into one calm workspace, highlights what is supported by evidence, and helps you prepare a clear next step.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Section 4 — How it works */}
        <section id="how-it-works" className="py-16 md:py-24 bg-white border-b border-slate-200">
          <div className="mx-auto max-w-6xl px-6">
            <div className="max-w-2xl mb-12">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#3730A3] mb-2">
                How it works
              </p>
              <h2 className="text-2xl md:text-3xl font-semibold text-slate-900 [text-wrap:balance] mb-3">
                Five clear steps from scattered files to a structured plan
              </h2>
              <p className="text-base text-slate-600 [text-wrap:pretty]">
                You do not need to know legal terminology. Move at your own pace and review every detail.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-5 gap-6">
              {steps.map((step) => (
                <div
                  key={step.number}
                  className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-5 flex flex-col"
                >
                  <span className="text-xs font-mono font-semibold text-[#3730A3] mb-3">
                    Step {step.number}
                  </span>
                  <h3 className="text-base font-semibold text-slate-900 mb-2">
                    {step.title}
                  </h3>
                  <p className="text-sm text-slate-600 leading-relaxed">
                    {step.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Section 5 — Product capabilities */}
        <section id="features" className="py-16 md:py-24 bg-[#F8FAFC] border-b border-slate-200">
          <div className="mx-auto max-w-6xl px-6">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
              <div className="lg:col-span-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#3730A3] mb-2">
                  Capabilities
                </p>
                <h2 className="text-2xl md:text-3xl font-semibold text-slate-900 [text-wrap:balance] mb-3">
                  Built to make every part of a complaint manageable
                </h2>
                <p className="text-base text-slate-600 [text-wrap:pretty]">
                  From reading your PDFs to drafting a clear message to the seller, every tool focuses on practical clarity.
                </p>
              </div>

              <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-4">
                {capabilities.map((cap) => {
                  const Icon = cap.icon;
                  return (
                    <div
                      key={cap.title}
                      className="rounded-xl border border-slate-200 bg-white p-5"
                    >
                      <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-[#EEF2FF] text-[#3730A3]">
                        <Icon size={18} />
                      </div>
                      <h3 className="text-base font-semibold text-slate-900 mb-1.5">
                        {cap.title}
                      </h3>
                      <p className="text-sm text-slate-600 leading-relaxed">
                        {cap.description}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </section>

        {/* Section 6 — Trust and transparency */}
        <section id="trust" className="py-16 md:py-24 bg-white border-b border-slate-200">
          <div className="mx-auto max-w-6xl px-6">
            <div className="max-w-2xl mb-12">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#3730A3] mb-2">
                Trust and transparency
              </p>
              <h2 className="text-2xl md:text-3xl font-semibold text-slate-900 [text-wrap:balance] mb-3">
                Clear about what is known, what is cited, and what is uncertain
              </h2>
              <p className="text-base text-slate-600 [text-wrap:pretty]">
                ResolveAI is designed so you can inspect the evidence behind every finding rather than trusting an unexplained answer.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {trustPrinciples.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.title}
                    className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-5"
                  >
                    <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-white border border-slate-200 text-slate-700">
                      <Icon size={18} />
                    </div>
                    <h3 className="text-base font-semibold text-slate-900 mb-2">
                      {item.title}
                    </h3>
                    <p className="text-sm text-slate-600 leading-relaxed">
                      {item.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Section 7 — Distinctive benefit statement */}
        <section className="py-16 md:py-20 bg-[#F8FAFC] border-b border-slate-200">
          <div className="mx-auto max-w-4xl px-6 text-center">
            <p className="text-2xl md:text-4xl font-semibold text-slate-900 [text-wrap:balance] leading-tight">
              Clarity before action. Every fact traced to your evidence, every step explained in plain language.
            </p>
          </div>
        </section>

        {/* Section 8 — FAQ */}
        <section id="faq" className="py-16 md:py-24 bg-white border-b border-slate-200">
          <div className="mx-auto max-w-3xl px-6">
            <div className="mb-10">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#3730A3] mb-2">
                FAQ
              </p>
              <h2 className="text-2xl md:text-3xl font-semibold text-slate-900">
                Common questions
              </h2>
            </div>

            <div className="divide-y divide-slate-200 border-y border-slate-200">
              {faqs.map((item) => (
                <details key={item.q} className="group py-4">
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-base font-medium text-slate-900">
                    <span>{item.q}</span>
                    <ChevronDown
                      className="shrink-0 h-4 w-4 text-slate-400 transition-transform group-open:rotate-180"
                    />
                  </summary>
                  <p className="mt-3 text-sm text-slate-600 leading-relaxed pr-8">
                    {item.a}
                  </p>
                </details>
              ))}
            </div>
          </div>
        </section>

        {/* Section 9 — Final CTA */}
        <section className="py-16 md:py-20 bg-[#3730A3]">
          <div className="mx-auto max-w-4xl px-6 text-center">
            <h2 className="text-2xl md:text-3xl font-semibold text-white [text-wrap:balance] mb-3">
              Ready to organise your complaint?
            </h2>
            <p className="text-base text-indigo-100 max-w-xl mx-auto mb-8 [text-wrap:pretty]">
              Create a private case workspace, upload your documents, and see what ResolveAI finds.
            </p>
            <SpecularButton
              href="/register"
              size="md"
              radius={10}
              tint="#ffffff"
              tintOpacity={0.96}
              textColor="#3730A3"
              lineColor="#ffffff"
              baseColor="#a5b4fc"
              intensity={1}
              idleIntensity={0.35}
              glow={0.9}
              followMouse
              proximity={220}
              className="px-6"
            >
              Start a complaint
              <ArrowRight size={16} />
            </SpecularButton>
          </div>
        </section>
      </main>

      <PublicFooter />
    </div>
  );
}
