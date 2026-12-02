import React from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ShieldCheck,
  Cpu,
  Sparkles,
  UserCheck,
  FileText,
  AlertTriangle,
  Lock,
  Layers,
  CheckCircle2,
  ExternalLink,
  BookOpen,
  ArrowRight,
  Sliders,
  Award,
} from 'lucide-react';

export const AIGovernancePage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <div>
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-purple-50 rounded-xl border border-purple-200 text-purple-700">
              <Cpu className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                EU AI Act Governance & Compliance Center
              </h1>
              <span className="text-xs font-mono font-semibold text-purple-700">
                Regulation (EU) 2024/1689 · Harmonized AI Quality Management
              </span>
            </div>
          </div>
          <p className="text-sm text-slate-500 mt-2">
            Independent AI governance monitoring, human oversight (Art. 14), transparency disclosures (Art. 50), and technical documentation (Art. 11/12).
          </p>
        </div>

        <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-purple-50 text-purple-800 border border-purple-200 text-xs font-semibold">
          <Sparkles className="w-4 h-4 text-purple-600" />
          <span>High-Risk Tier (Annex III)</span>
        </div>
      </div>

      {/* Primary 4-Pillar EU AI Act Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Classification</span>
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500"></span>
          </div>
          <div className="text-xl font-extrabold text-slate-900">High-Risk (Annex III)</div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Regulated GxP Computerized System Quality Component under Article 6 & Annex III Section 5.
          </p>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Human Oversight</span>
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
          </div>
          <div className="text-xl font-extrabold text-emerald-700">100% Enforced</div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Article 14 Human-in-the-Loop. All AI outputs are strictly draft candidates requiring human acceptance.
          </p>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Transparency</span>
            <span className="w-2.5 h-2.5 rounded-full bg-teal-500"></span>
          </div>
          <div className="text-xl font-extrabold text-teal-700">Article 50 Labeled</div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Machine-readable metadata and user-facing badges identify every AI-generated requirement and risk.
          </p>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Autonomous Signing</span>
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500"></span>
          </div>
          <div className="text-xl font-extrabold text-rose-700">Zero Authority (0%)</div>
          <p className="text-xs text-slate-500 leading-relaxed">
            Automated code-level lock prevents AI agents from executing electronic approvals or signatures.
          </p>
        </div>
      </div>

      {/* Article 14: Human Oversight & Four-Eyes Segregation Audit */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-5 h-5 text-teal-600" />
              <span>Article 14 Human-in-the-Loop Oversight Controls</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Verification evidence ensuring human engineers retain ultimate authority over all validation outputs.
            </p>
          </div>
          <span className="text-xs font-semibold px-2.5 py-1 rounded-md bg-emerald-50 text-emerald-800 border border-emerald-200">
            Audit Verified
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
            <span className="text-xs font-medium text-slate-500">Four-Eyes Verification</span>
            <p className="text-sm font-semibold text-slate-800">Author & Approver Segregation</p>
            <p className="text-xs text-slate-600 mt-1">
              CSV engineers cannot accept their own requirements or risks. QA Reviewer role strictly enforced.
            </p>
          </div>

          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
            <span className="text-xs font-medium text-slate-500">Approval Revocation on Edit</span>
            <p className="text-sm font-semibold text-slate-800">Automatic Invalidation</p>
            <p className="text-xs text-slate-600 mt-1">
              Modifying an accepted item immediately resets status to 'draft' and increments the version number.
            </p>
          </div>

          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-1">
            <span className="text-xs font-medium text-slate-500">Deviation Closure Guard</span>
            <p className="text-sm font-semibold text-slate-800">Reporter Cannot Self-Close</p>
            <p className="text-xs text-slate-600 mt-1">
              Enforced HTTP 400 rejection preventing the deviation reporter from closing their own discrepancies.
            </p>
          </div>
        </div>
      </div>

      {/* Article 11 & 12: Technical Model Documentation & Provenance Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Layers className="w-5 h-5 text-purple-600" />
              <span>Article 11 Technical Documentation & Model Cards</span>
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Formal record of algorithms, prompt IDs, token boundaries, and deterministic fallbacks.
            </p>
          </div>
          <span className="text-xs font-mono text-slate-400">ISO/IEC 42001 Aligned</span>
        </div>

        <div className="divide-y divide-slate-100">
          <div className="py-3 flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-700">Active Extraction Prompt Identifier</span>
            <span className="font-mono bg-slate-100 px-2 py-1 rounded text-slate-800">requirements_analyst_v1 (v1.0.0)</span>
          </div>
          <div className="py-3 flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-700">Supported LLM Gateways</span>
            <span className="font-mono bg-slate-100 px-2 py-1 rounded text-slate-800">MockLLM (Air-Gapped) · OpenAI · Anthropic · Azure OpenAI</span>
          </div>
          <div className="py-3 flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-700">Data Minimization Token Guard</span>
            <span className="font-mono bg-slate-100 px-2 py-1 rounded text-slate-800">40,000 characters hard-boundary truncate</span>
          </div>
          <div className="py-3 flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-700">Source Anchor Verifier</span>
            <span className="font-mono bg-slate-100 px-2 py-1 rounded text-slate-800">PyMuPDF Text Boundary Coordinate Mapping</span>
          </div>
          <div className="py-3 flex justify-between items-center text-xs">
            <span className="font-semibold text-slate-700">Cryptographic Document Provenance</span>
            <span className="font-mono bg-slate-100 px-2 py-1 rounded text-slate-800">SHA-256 Digest Verification on Ingestion</span>
          </div>
        </div>
      </div>

      {/* Navigation Quick Links */}
      <div className="flex justify-between items-center bg-purple-900 text-white p-6 rounded-2xl shadow-md">
        <div className="space-y-1">
          <h3 className="font-bold text-base">View GAMP 5 Lifecycle Kanban</h3>
          <p className="text-xs text-purple-200">
            Inspect all active validation tasks, drafts, and approved baselines in the multi-column board.
          </p>
        </div>
        <Link
          to={`/projects/${projectId}/kanban`}
          className="inline-flex items-center space-x-2 px-4 py-2.5 bg-white text-purple-900 rounded-xl font-semibold text-xs hover:bg-purple-50 transition-all shadow-sm"
        >
          <span>Open Kanban Board</span>
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
};

