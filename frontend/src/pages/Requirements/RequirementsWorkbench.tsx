import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  CheckSquare,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Sparkles,
  Filter,
  FileText,
  Clock,
  ShieldAlert,
  ChevronRight,
  X,
  MessageSquare,
} from 'lucide-react';
import { requirementsApi } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import type { Requirement, RequirementCategory, RequirementStatus } from '../../types';

export const RequirementsWorkbenchPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const { user } = useAuth();
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [selectedReq, setSelectedReq] = useState<Requirement | null>(null);

  // Review modal state
  const [reviewAction, setReviewAction] = useState<'accept' | 'reject' | null>(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewing, setReviewing] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);

  const isAuditor = user?.role === 'auditor';

  const loadRequirements = () => {
    if (!projectId) return;
    setLoading(true);
    requirementsApi
      .list(projectId, {
        status: statusFilter === 'all' ? undefined : statusFilter,
        category: categoryFilter === 'all' ? undefined : categoryFilter,
      })
      .then((data) => {
        setRequirements(data);
        if (selectedReq) {
          const updated = data.find((r) => r.id === selectedReq.id);
          if (updated) setSelectedReq(updated);
        }
      })
      .catch((err) => console.error('Failed to load requirements:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRequirements();
  }, [projectId, statusFilter, categoryFilter]);

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReq || !projectId || !reviewAction) return;

    if (reviewAction === 'reject' && !reviewNotes.trim()) {
      setReviewError('Review rationale is mandatory when rejecting a requirement (21 CFR Part 11).');
      return;
    }

    setReviewing(true);
    setReviewError(null);
    try {
      if (reviewAction === 'accept') {
        await requirementsApi.accept(projectId, selectedReq.id, reviewNotes || undefined);
      } else {
        await requirementsApi.reject(projectId, selectedReq.id, reviewNotes);
      }
      setReviewAction(null);
      setReviewNotes('');
      loadRequirements();
    } catch (err: any) {
      setReviewError(err.response?.data?.detail || 'Failed to submit review decision');
    } finally {
      setReviewing(false);
    }
  };

  const getStatusBadge = (status: RequirementStatus) => {
    switch (status) {
      case 'accepted':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'rejected':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'under_review':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      default:
        return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };

  const getCategoryBadge = (category: RequirementCategory) => {
    switch (category) {
      case 'data_integrity':
        return 'bg-purple-50 text-purple-700 border-purple-200';
      case 'security':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'regulatory':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      default:
        return 'bg-teal-50 text-teal-700 border-teal-200';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Requirements Engineering Workbench
          </h1>
          <p className="text-sm text-slate-500">
            Human-in-the-loop review of AI-extracted and engineered validation requirements.
          </p>
        </div>
        {isAuditor && (
          <div className="px-3 py-1.5 bg-amber-50 border border-amber-200 text-amber-800 rounded-lg text-xs font-semibold flex items-center space-x-1.5">
            <ShieldAlert className="w-4 h-4 text-amber-600" />
            <span>Auditor Mode: Read-Only Access</span>
          </div>
        )}
      </div>

      {/* Filter Toolbar */}
      <div className="flex flex-wrap items-center gap-3 bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
        <Filter className="w-4 h-4 text-slate-400" />
        <span className="text-xs font-semibold text-slate-600 uppercase tracking-wider">Filters:</span>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg bg-slate-50 text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
        >
          <option value="all">All Statuses</option>
          <option value="draft">Draft</option>
          <option value="under_review">Under Review</option>
          <option value="accepted">Accepted</option>
          <option value="rejected">Rejected</option>
        </select>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg bg-slate-50 text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
        >
          <option value="all">All Categories</option>
          <option value="functional">Functional</option>
          <option value="data_integrity">Data Integrity</option>
          <option value="security">Security</option>
          <option value="regulatory">Regulatory</option>
          <option value="operational">Operational</option>
        </select>

        <span className="ml-auto text-xs text-slate-500 font-medium">
          Showing {requirements.length} requirements
        </span>
      </div>

      {/* Main Grid: Table & Inspector Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Table Column */}
        <div className={`space-y-4 ${selectedReq ? 'lg:col-span-7' : 'lg:col-span-12'}`}>
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
            {loading ? (
              <div className="p-12 text-center text-slate-500">Loading requirements...</div>
            ) : requirements.length === 0 ? (
              <div className="p-12 text-center">
                <CheckSquare className="w-12 h-12 mx-auto text-slate-300 mb-2" />
                <p className="text-sm font-medium text-slate-700">No requirements found.</p>
                <p className="text-xs text-slate-500 mt-1">
                  Upload a document in Document Intelligence to run AI extraction.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {requirements.map((req) => (
                  <div
                    key={req.id}
                    onClick={() => setSelectedReq(req)}
                    className={`p-4 cursor-pointer transition-colors flex items-start justify-between space-x-3 ${
                      selectedReq?.id === req.id ? 'bg-teal-50/50 border-l-4 border-teal-500' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="space-y-1.5 flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-xs font-bold text-navy-800">{req.req_id}</span>
                        <span className="text-[10px] text-slate-400">v{req.current_version}</span>
                        <span
                          className={`text-[10px] px-2 py-0.2 rounded-full uppercase tracking-wider font-semibold border ${getStatusBadge(
                            req.status
                          )}`}
                        >
                          {req.status.replace('_', ' ')}
                        </span>
                        <span
                          className={`text-[10px] px-2 py-0.2 rounded-full uppercase tracking-wider font-semibold border ${getCategoryBadge(
                            req.category
                          )}`}
                        >
                          {req.category.replace('_', ' ')}
                        </span>
                        {req.is_ai_generated && (
                          <span className="text-[10px] px-1.5 py-0.2 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 flex items-center space-x-0.5">
                            <Sparkles className="w-2.5 h-2.5" />
                            <span>AI Draft</span>
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-slate-800 line-clamp-2">{req.statement}</p>
                      {/* Quality Flags */}
                      <div className="flex items-center space-x-2 pt-0.5">
                        {req.ambiguity_flag && (
                          <span className="text-[10px] px-1.5 py-0.2 rounded bg-amber-50 text-amber-700 border border-amber-200 font-medium">
                            Ambiguity
                          </span>
                        )}
                        {req.testability_flag && (
                          <span className="text-[10px] px-1.5 py-0.2 rounded bg-rose-50 text-rose-700 border border-rose-200 font-medium">
                            Low Testability
                          </span>
                        )}
                      </div>
                    </div>
                    <ChevronRight className="w-5 h-5 text-slate-400 flex-shrink-0 mt-2" />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Detail / Inspector Column */}
        {selectedReq && (
          <div className="lg:col-span-5 space-y-4">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-lg p-6 space-y-5 sticky top-24">
              <div className="flex justify-between items-start">
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-sm font-bold text-navy-800">{selectedReq.req_id}</span>
                    <span
                      className={`text-[10px] px-2 py-0.5 rounded-full uppercase tracking-wider font-semibold border ${getStatusBadge(
                        selectedReq.status
                      )}`}
                    >
                      {selectedReq.status.replace('_', ' ')}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500">Version {selectedReq.current_version} • 21 CFR Part 11</span>
                </div>
                <button onClick={() => setSelectedReq(null)} className="text-slate-400 hover:text-slate-600">
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Requirement Statement */}
              <div>
                <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                  Validated Statement
                </h4>
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-sm font-medium text-slate-900 leading-relaxed">
                  {selectedReq.statement}
                </div>
              </div>

              {/* Source Excerpt Provenance */}
              {selectedReq.source_excerpt && (
                <div>
                  <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1 flex items-center space-x-1">
                    <FileText className="w-3.5 h-3.5" />
                    <span>Source Excerpt Provenance</span>
                  </h4>
                  <div className="p-3 bg-navy-50/50 rounded-xl border border-navy-100 text-xs text-slate-700 italic font-mono">
                    "{selectedReq.source_excerpt}"
                  </div>
                </div>
              )}

              {/* AI Quality Analysis & Notes */}
              {selectedReq.ai_notes && (
                <div>
                  <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1 flex items-center space-x-1">
                    <Sparkles className="w-3.5 h-3.5 text-indigo-500" />
                    <span>AI Reasoning & Quality Findings</span>
                  </h4>
                  <div className="p-3 bg-indigo-50/40 rounded-xl border border-indigo-100 text-xs text-indigo-950">
                    {selectedReq.ai_notes}
                  </div>
                </div>
              )}

              {/* Existing Review Notes */}
              {selectedReq.review_notes && (
                <div>
                  <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1 flex items-center space-x-1">
                    <MessageSquare className="w-3.5 h-3.5 text-slate-500" />
                    <span>Electronic Review Log</span>
                  </h4>
                  <div className="p-3 bg-slate-100 rounded-xl text-xs text-slate-700">
                    {selectedReq.review_notes}
                  </div>
                </div>
              )}

              {/* Human Decision Action Buttons */}
              {!isAuditor ? (
                <div className="pt-4 border-t border-slate-100 space-y-3">
                  <p className="text-[11px] uppercase font-semibold text-slate-500 tracking-wider">
                    Electronic Approval Decision
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    <button
                      onClick={() => setReviewAction('accept')}
                      className="py-2.5 px-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-semibold flex items-center justify-center space-x-1.5 shadow-sm transition-colors"
                    >
                      <CheckCircle className="w-4 h-4" />
                      <span>Accept as Validated</span>
                    </button>
                    <button
                      onClick={() => setReviewAction('reject')}
                      className="py-2.5 px-3 bg-rose-600 hover:bg-rose-700 text-white rounded-xl text-xs font-semibold flex items-center justify-center space-x-1.5 shadow-sm transition-colors"
                    >
                      <XCircle className="w-4 h-4" />
                      <span>Reject Requirement</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="pt-3 border-t border-slate-100 text-xs text-slate-400 italic">
                  Read-only mode active. Decisions restricted to CSV Engineers & QA Reviewers.
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Review Confirmation Modal */}
      {reviewAction && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200">
            <h3 className="text-base font-bold text-slate-900 mb-2">
              Confirm {reviewAction === 'accept' ? 'Acceptance' : 'Rejection'} — {selectedReq?.req_id}
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Your decision will increment the requirement version and record an append-only audit trail event.
            </p>

            {reviewError && (
              <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg">
                {reviewError}
              </div>
            )}

            <form onSubmit={handleReviewSubmit} noValidate className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Electronic Signature Rationale {reviewAction === 'reject' ? '*' : '(Optional)'}
                </label>
                <textarea
                  rows={3}
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder={
                    reviewAction === 'reject'
                      ? 'Specify technical or regulatory reason for rejection...'
                      : 'Add verification notes or alignment with GAMP 5 category...'
                  }
                  className="w-full px-3.5 py-2 border border-slate-300 rounded-xl text-xs focus:outline-none focus:ring-2 focus:ring-navy-600"
                />
              </div>

              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setReviewAction(null)}
                  className="px-4 py-2 border border-slate-200 rounded-xl text-xs font-medium text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={reviewing}
                  className={`px-5 py-2 rounded-xl text-xs font-semibold text-white shadow-sm transition-colors ${
                    reviewAction === 'accept'
                      ? 'bg-emerald-600 hover:bg-emerald-700'
                      : 'bg-rose-600 hover:bg-rose-700'
                  }`}
                >
                  {reviewing ? 'Submitting...' : 'Confirm Decision'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
