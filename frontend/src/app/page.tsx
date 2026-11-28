import Link from "next/link";
import {
  Upload,
  Search,
  FileText,
  CheckCircle,
  Shield,
  BookOpen,
  Lock,
  ArrowRight,
  Scale,
} from "lucide-react";
import { PublicNav, PublicFooter } from "@/components/layout/public-nav";

const steps = [
  {
    icon: FileText,
    title: "Create a case",
    description:
      "Describe your consumer dispute — product, seller, issue, and what outcome you need. No legal knowledge required.",
  },
  {
    icon: Upload,
    title: "Upload your evidence",
    description:
      "Add invoices, warranty cards, service reports, emails, and photos. Everything stays private to you.",
  },
  {
    icon: Search,
    title: "Review extracted facts",
    description:
      "ResolveAI reads your documents and shows what it found — dates, amounts, warranty terms. You confirm or correct each fact.",
  },
  {
    icon: BookOpen,
    title: "Get a cited assessment",
    description:
      "Receive a structured analysis linking your evidence to relevant consumer-protection provisions, with clear sources.",
  },
  {
    icon: CheckCircle,
    title: "Prepare your complaint",
    description:
      "Generate and edit a draft escalation email or formal complaint letter. Review it, then act.",
  },
];

const capabilities = [
  "PDF, JPEG, and PNG document processing",
  "Automatic text and fact extraction with OCR",
  "Chronological timeline from your documents",
  "India Consumer Protection Act, 2019 coverage",
  "Evidence-linked case assessment",
  "Contradiction and gap detection",
  "Editable escalation and complaint drafts",
  "Evidence index and case summary export",
];

const privacyPoints = [
  {
    icon: Lock,
    title: "Your documents stay private",
    description:
      "Cases are private by default. No public sharing, no social feed. Your evidence is yours.",
  },
  {
    icon: Shield,
    title: "Secure uploads",
    description:
      "Files are encrypted in transit and at rest. Processing runs in isolated workers.",
  },
  {
    icon: FileText,
    title: "Export and delete any time",
    description:
      "Export your case data or permanently delete everything — your documents, extracted text, and all derived data.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex flex-col min-h-screen bg-white">
      <PublicNav />

      {/* Hero */}
      <section className="border-b border-slate-100 bg-white">
        <div className="mx-auto max-w-6xl px-6 py-20 md:py-28">
          <div className="max-w-3xl">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-blue-100 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
              <Scale size={12} />
              India Consumer Protection · Evidence-first
            </div>
            <h1 className="text-4xl md:text-5xl font-bold text-slate-900 leading-tight mb-5">
              Turn scattered evidence into a
              <span className="text-blue-600"> clear consumer case</span>
            </h1>
            <p className="text-lg text-slate-600 leading-relaxed mb-8 max-w-2xl">
              ResolveAI helps you organise invoices, warranty documents, emails,
              and service reports into a structured complaint — with facts
              extracted, contradictions identified, and relevant consumer-law
              provisions cited.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700 transition-colors"
              >
                Start a case
                <ArrowRight size={16} />
              </Link>
              <Link
                href="/#how-it-works"
                className="inline-flex items-center gap-2 rounded-md border border-slate-200 bg-white px-6 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
              >
                How it works
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Disclaimer banner */}
      <div className="bg-amber-50 border-b border-amber-100">
        <div className="mx-auto max-w-6xl px-6 py-3">
          <p className="text-xs text-amber-800">
            <strong>Important:</strong> ResolveAI is an information and
            case-preparation tool. It is not a law firm, lawyer, or regulator.
            It does not guarantee any outcome. Always review generated content
            before submitting or sharing it.
          </p>
        </div>
      </div>

      {/* How it works */}
      <section id="how-it-works" className="py-20 bg-white">
        <div className="mx-auto max-w-6xl px-6">
          <div className="mb-12">
            <h2 className="text-2xl font-bold text-slate-900 mb-3">
              How it works
            </h2>
            <p className="text-slate-600 max-w-xl">
              A structured workflow from first upload to complaint-ready draft.
              Every step keeps you in control.
            </p>
          </div>
          <div className="grid md:grid-cols-5 gap-0">
            {steps.map((step, i) => {
              const Icon = step.icon;
              return (
                <div key={i} className="relative flex flex-col">
                  {/* Connector line */}
                  {i < steps.length - 1 && (
                    <div className="hidden md:block absolute top-5 left-1/2 w-full h-px bg-slate-100 z-0" />
                  )}
                  <div className="relative z-10 flex flex-col items-start px-4 py-6">
                    <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-50 border border-blue-100 mb-4">
                      <Icon size={18} className="text-blue-600" />
                    </div>
                    <span className="text-xs font-medium text-slate-400 mb-1">
                      Step {i + 1}
                    </span>
                    <h3 className="text-sm font-semibold text-slate-900 mb-2">
                      {step.title}
                    </h3>
                    <p className="text-xs text-slate-500 leading-relaxed">
                      {step.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="py-20 bg-slate-50 border-y border-slate-100">
        <div className="mx-auto max-w-6xl px-6">
          <div className="grid md:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-2xl font-bold text-slate-900 mb-3">
                What ResolveAI handles
              </h2>
              <p className="text-slate-600 mb-6">
                Built for the Indian consumer context — from warranty disputes
                to e-commerce refund denials.
              </p>
              <ul className="space-y-3">
                {capabilities.map((cap, i) => (
                  <li key={i} className="flex items-start gap-3 text-sm text-slate-700">
                    <CheckCircle
                      size={16}
                      className="text-green-500 mt-0.5 shrink-0"
                    />
                    {cap}
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="mb-4 flex items-center gap-2">
                <div className="h-2.5 w-2.5 rounded-full bg-green-400" />
                <span className="text-xs text-slate-500">
                  Example: Warranty rejection case
                </span>
              </div>
              <div className="space-y-3">
                <div className="rounded-md bg-slate-50 border border-slate-100 p-3">
                  <p className="text-xs font-medium text-slate-500 mb-1">
                    Confirmed fact — from Invoice.pdf, page 1
                  </p>
                  <p className="text-sm text-slate-900">
                    Purchase date: 14 March 2026 · Amount: ₹1,34,990
                  </p>
                </div>
                <div className="rounded-md bg-amber-50 border border-amber-100 p-3">
                  <p className="text-xs font-medium text-amber-600 mb-1">
                    Needs review — from Warranty_Card.jpg
                  </p>
                  <p className="text-sm text-slate-900">
                    Warranty duration: &ldquo;1 year comprehensive warranty&rdquo;
                  </p>
                </div>
                <div className="rounded-md bg-blue-50 border border-blue-100 p-3">
                  <p className="text-xs font-medium text-blue-600 mb-1">
                    Legal reference — Consumer Protection Act, 2019 · §2(10)
                  </p>
                  <p className="text-sm text-slate-900">
                    &ldquo;Defect&rdquo; means any fault, imperfection or shortcoming in
                    quality, quantity, potency, purity or standard…
                  </p>
                </div>
                <div className="rounded-md bg-red-50 border border-red-100 p-3">
                  <p className="text-xs font-medium text-red-600 mb-1">
                    Contradiction detected
                  </p>
                  <p className="text-sm text-slate-900">
                    Service report attributes fault to physical damage. Consumer
                    disputes this. Independent assessment not yet available.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Privacy */}
      <section id="privacy" className="py-20 bg-white">
        <div className="mx-auto max-w-6xl px-6">
          <div className="mb-12">
            <h2 className="text-2xl font-bold text-slate-900 mb-3">
              Private by design
            </h2>
            <p className="text-slate-600 max-w-xl">
              Your complaint documents contain sensitive personal and financial
              information. We treat them accordingly.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {privacyPoints.map((pt, i) => {
              const Icon = pt.icon;
              return (
                <div
                  key={i}
                  className="rounded-lg border border-slate-200 bg-white p-6"
                >
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-full bg-slate-50 border border-slate-100">
                    <Icon size={18} className="text-slate-600" />
                  </div>
                  <h3 className="font-semibold text-slate-900 mb-2">
                    {pt.title}
                  </h3>
                  <p className="text-sm text-slate-600">{pt.description}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-8 text-xs text-slate-500">
            Your documents are not used to train AI models by default. Processing
            by external AI providers is disclosed before analysis. You can export
            or delete your data at any time.
          </p>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 bg-blue-600">
        <div className="mx-auto max-w-6xl px-6 text-center">
          <h2 className="text-2xl font-bold text-white mb-3">
            Ready to organise your complaint?
          </h2>
          <p className="text-blue-100 mb-8 max-w-lg mx-auto">
            Create a free private case workspace. Upload your documents and see
            what ResolveAI finds.
          </p>
          <Link
            href="/register"
            className="inline-flex items-center gap-2 rounded-md bg-white px-6 py-3 text-sm font-semibold text-blue-700 hover:bg-blue-50 transition-colors"
          >
            Start your first case
            <ArrowRight size={16} />
          </Link>
          <p className="mt-4 text-xs text-blue-200">
            Free to use during beta · No credit card required
          </p>
        </div>
      </section>

      <PublicFooter />
    </div>
  );
}
