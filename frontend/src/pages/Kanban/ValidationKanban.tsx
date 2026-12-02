import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  FolderKanban,
  Sparkles,
  CheckCircle2,
  Clock,
  ShieldCheck,
  AlertTriangle,
  Lock,
  ArrowRight,
  UserCheck,
  Filter,
  RefreshCw,
  FileText,
  PlayCircle,
  Eye,
  Layers,
  ChevronRight,
  ShieldAlert,
} from 'lucide-react';
import { requirementsApi, risksApi, testCasesApi, deviationsApi } from '../../lib/api';
import type { Requirement, Risk, TestCase, Deviation } from '../../types';

interface KanbanItem {
  id: string;
  code: string;
  title: string;
  type: 'requirement' | 'risk' | 'test' | 'deviation';
  columnId: string;
  isAiGenerated: boolean;
  version: number;
  owner?: string;
  category?: string;
  severity?: string;
}

const KANBAN_STAGES = [
  {
    id: 'intake',
    title: '1. AI Intake & Drafts',
    badge: 'bg-purple-100 text-purple-800 border-purple-200',
    headerBg: 'bg-purple-50/70 border-purple-200',
    desc: 'Unreviewed AI candidate extracts & raw drafts',
  },
  {
    id: 'authoring',
    title: '2. Engineering Authoring',
    badge: 'bg-blue-100 text-blue-800 border-blue-200',
    headerBg: 'bg-blue-50/70 border-blue-200',
    desc: 'CSV engineers refining statements and mitigations',
  },
  {
    id: 'review',
    title: '3. Four-Eyes QA Review',
    badge: 'bg-amber-100 text-amber-800 border-amber-200',
    headerBg: 'bg-amber-50/70 border-amber-200',
    desc: 'Independent QA Reviewer verification (Segregation of Duties)',
  },
  {
    id: 'baseline',
    title: '4. Approved Baseline',
    badge: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    headerBg: 'bg-emerald-50/70 border-emerald-200',
    desc: 'Formally approved, immutable validation baseline',
  },
  {
    id: 'testing',
    title: '5. Testing & Evidence',
    badge: 'bg-indigo-100 text-indigo-800 border-indigo-200',
    headerBg: 'bg-indigo-50/70 border-indigo-200',
    desc: 'Test protocols executing with SHA-256 evidence attachments',
  },
  {
    id: 'deviations',
    title: '6. Deviations & CAPA',
    badge: 'bg-rose-100 text-rose-800 border-rose-200',
    headerBg: 'bg-rose-50/70 border-rose-200',
    desc: 'Active discrepancies undergoing root-cause investigation',
  },
  {
    id: 'qualified',
    title: '7. Release Qualified',
    badge: 'bg-teal-100 text-teal-800 border-teal-200',
    headerBg: 'bg-teal-50/70 border-teal-200',
    desc: '100% RTM covered, Part 11 verified and closed',
  },
];

export const ValidationKanbanPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [items, setItems] = useState<KanbanItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterType, setFilterType] = useState<'all' | 'requirement' | 'risk' | 'test' | 'deviation'>('all');
  const [searchTerm, setSearchTerm] = useState('');

  const loadData = async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const [reqs, risks, tests, devs] = await Promise.all([
        requirementsApi.list(projectId).catch(() => []),
        risksApi.list(projectId).catch(() => []),
        testCasesApi.list(projectId).catch(() => []),
        deviationsApi.list(projectId).catch(() => []),
      ]);

      const kanbanItems: KanbanItem[] = [];

      // Process Requirements
      if (Array.isArray(reqs)) {
        reqs.forEach((r: Requirement) => {
          let col = 'authoring';
          if (r.status === 'draft' && r.is_ai_generated) {
            col = 'intake';
          } else if (r.status === 'under_review') {
            col = 'review';
          } else if (r.status === 'accepted') {
            col = 'baseline';
          }

          kanbanItems.push({
            id: r.id,
            code: r.req_id,
            title: r.statement,
            type: 'requirement',
            columnId: col,
            isAiGenerated: r.is_ai_generated,
            version: r.current_version,
            category: r.category,
            owner: r.status === 'accepted' ? 'QA Approved' : 'CSV Engineer',
          });
        });
      }

      // Process Risks
      if (Array.isArray(risks)) {
        risks.forEach((rk: Risk) => {
          let col = 'authoring';
          if (rk.status === 'draft') col = 'authoring';
          if (rk.status === 'accepted') col = 'baseline';

          kanbanItems.push({
            id: rk.id,
            code: rk.risk_id,
            title: rk.failure_mode,
            type: 'risk',
            columnId: col,
            isAiGenerated: rk.is_ai_generated ?? true,
            version: rk.current_version,
            severity: rk.calculated_pre_risk_level || 'Medium',
            owner: 'Risk Assessor',
          });
        });
      }

      // Process Test Cases
      if (Array.isArray(tests)) {
        tests.forEach((tc: TestCase) => {
          let col = 'testing';
          if (tc.status === 'draft') col = 'authoring';
          else if (tc.status === 'approved') col = 'baseline';

          kanbanItems.push({
            id: tc.id,
            code: tc.test_id,
            title: tc.title,
            type: 'test',
            columnId: col,
            isAiGenerated: false,
            version: tc.current_version,
            category: tc.test_type?.toUpperCase() || 'OQ',
            owner: 'Validation Tester',
          });
        });
      }

      // Process Deviations
      if (Array.isArray(devs)) {
        devs.forEach((d: Deviation) => {
          const col = d.status === 'closed' ? 'qualified' : 'deviations';
          kanbanItems.push({
            id: d.id,
            code: d.deviation_id,
            title: d.title,
            type: 'deviation',
            columnId: col,
            isAiGenerated: false,
            version: 1,
            owner: 'Deviation Owner',
          });
        });
      }

      setItems(kanbanItems);
    } catch (err) {
      console.error('Failed to aggregate Kanban data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectId]);

  const filteredItems = items.filter((item) => {
    if (filterType !== 'all' && item.type !== filterType) return false;
    if (searchTerm) {
      const q = searchTerm.toLowerCase();
      return item.code.toLowerCase().includes(q) || item.title.toLowerCase().includes(q);
    }
    return true;
  });

  const getTypeBadge = (type: KanbanItem['type']) => {
    switch (type) {
      case 'requirement':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'risk':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'test':
        return 'bg-indigo-50 text-indigo-700 border-indigo-200';
      case 'deviation':
        return 'bg-rose-50 text-rose-700 border-rose-200';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              GAMP 5 Validation Lifecycle Kanban
            </h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              Four-Eyes Regulated Flow
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Visual progression of computerized system validation artifacts through formal qualification gates.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadData}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-medium text-slate-700 bg-white border border-slate-300 rounded-xl hover:bg-slate-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Sync Board</span>
          </button>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
        <div className="flex items-center space-x-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <span className="text-xs font-semibold text-slate-700 uppercase tracking-wider">Filter:</span>
          {(['all', 'requirement', 'risk', 'test', 'deviation'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setFilterType(t)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize transition-all ${
                filterType === t
                  ? 'bg-navy-800 text-white shadow-xs'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {t === 'all' ? 'All Artifacts' : t + 's'}
            </button>
          ))}
        </div>

        <div className="w-64">
          <input
            type="text"
            placeholder="Search code or text..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full text-xs px-3 py-2 rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
        </div>
      </div>

      {/* Kanban Multi-Column Board */}
      <div className="flex gap-4 overflow-x-auto pb-6 pt-1">
        {KANBAN_STAGES.map((stage) => {
          const stageCards = filteredItems.filter((i) => i.columnId === stage.id);
          return (
            <div
              key={stage.id}
              className="flex-shrink-0 w-80 rounded-2xl border border-slate-200 bg-slate-50/60 p-3 flex flex-col shadow-xs"
            >
              {/* Stage Header */}
              <div className={`p-3 rounded-xl border mb-3 ${stage.headerBg}`}>
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-xs text-slate-900 tracking-tight">{stage.title}</h3>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${stage.badge}`}>
                    {stageCards.length}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 mt-1 line-clamp-1">{stage.desc}</p>
              </div>

              {/* Cards Container */}
              <div className="space-y-3 flex-1 overflow-y-auto max-h-[calc(100vh-320px)] pr-1">
                {stageCards.length === 0 ? (
                  <div className="p-6 text-center border-2 border-dashed border-slate-200 rounded-xl text-slate-400 text-xs">
                    No items in this gate
                  </div>
                ) : (
                  stageCards.map((card) => (
                    <div
                      key={card.id}
                      className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-xs hover:shadow-md transition-all space-y-2 relative group"
                    >
                      {/* Top Header */}
                      <div className="flex items-center justify-between">
                        <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded-md border ${getTypeBadge(card.type)}`}>
                          {card.code}
                        </span>
                        <span className="text-[10px] font-mono text-slate-400">v{card.version}</span>
                      </div>

                      {/* EU AI Act Tag */}
                      {card.isAiGenerated && (
                        <div className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-md bg-purple-50 text-purple-700 font-medium border border-purple-200">
                          <Sparkles className="w-2.5 h-2.5 text-purple-600" />
                          <span>EU AI Act Art. 50 Candidate</span>
                        </div>
                      )}

                      {/* Title */}
                      <p className="text-xs text-slate-800 font-medium leading-relaxed line-clamp-3">
                        {card.title}
                      </p>

                      {/* Severity / Specific Metrics */}
                      {card.severity && (
                        <div className="flex items-center justify-between text-[11px] bg-slate-50 p-1.5 rounded-md border border-slate-100">
                          <span className="text-slate-500">Classification:</span>
                          <span className="font-semibold text-slate-700">{card.severity}</span>
                        </div>
                      )}

                      {/* Card Footer */}
                      <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-slate-500">
                        <span className="flex items-center gap-1">
                          <UserCheck className="w-3 h-3 text-slate-400" />
                          {card.owner}
                        </span>
                        {stage.id === 'baseline' && (
                          <span className="inline-flex items-center gap-0.5 text-emerald-600 font-semibold">
                            <Lock className="w-3 h-3" /> Locked
                          </span>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
