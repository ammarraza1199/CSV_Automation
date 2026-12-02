import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  AlertTriangle,
  Plus,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Search,
  Check,
  Clock,
  ShieldCheck,
  Layers,
} from 'lucide-react';
import { deviationsApi } from '../../lib/api';
import type { Deviation } from '../../types';

export const DeviationsPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [deviations, setDeviations] = useState<Deviation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');

  // Create Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [impactAssessment, setImpactAssessment] = useState('');
  const [rootCause, setRootCause] = useState('');

  // CAPA Modal
  const [activeDevForCapa, setActiveDevForCapa] = useState<Deviation | null>(null);
  const [capaType, setCapaType] = useState('corrective');
  const [capaDescription, setCapaDescription] = useState('');

  // Close Modal
  const [activeDevForClose, setActiveDevForClose] = useState<Deviation | null>(null);
  const [closureNotes, setClosureNotes] = useState('');

  const [submitting, setSubmitting] = useState(false);

  const fetchDeviations = () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    deviationsApi
      .list(projectId)
      .then((data) => setDeviations(data))
      .catch((err) => {
        console.error('Failed to load deviations:', err);
        setError(err.response?.data?.detail || 'Failed to load deviation records');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchDeviations();
  }, [projectId]);

  const handleCreateDeviation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setSubmitting(true);
    setError(null);

    try {
      await deviationsApi.create(projectId, {
        title,
        description,
        impact_assessment: impactAssessment,
        root_cause: rootCause,
      });
      setShowCreateModal(false);
      setTitle('');
      setDescription('');
      setImpactAssessment('');
      setRootCause('');
      fetchDeviations();
    } catch (err: any) {
      console.error('Create deviation failed:', err);
      setError(err.response?.data?.detail || 'Failed to log deviation');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddCapa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !activeDevForCapa) return;
    setSubmitting(true);
    setError(null);

    try {
      await deviationsApi.addCapa(projectId, activeDevForCapa.id, {
        action_type: capaType,
        description: capaDescription,
      });
      setActiveDevForCapa(null);
      setCapaDescription('');
      fetchDeviations();
    } catch (err: any) {
      console.error('Add CAPA failed:', err);
      setError(err.response?.data?.detail || 'Failed to attach CAPA action');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCloseDeviation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !activeDevForClose) return;
    setSubmitting(true);
    setError(null);

    try {
      await deviationsApi.close(projectId, activeDevForClose.id, closureNotes || 'QA Quality Closure');
      setActiveDevForClose(null);
      setClosureNotes('');
      fetchDeviations();
    } catch (err: any) {
      console.error('Close deviation failed:', err);
      setError(err.response?.data?.detail || 'Failed to close deviation');
    } finally {
      setSubmitting(false);
    }
  };

  const filteredDeviations = deviations.filter(
    (d) =>
      d.deviation_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      d.title.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Deviations & CAPA Management
          </h1>
          <p className="text-sm text-slate-500">
            Log non-conformances identified during qualification, conduct root cause & impact analysis, assign CAPA actions, and enforce QA closure.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={fetchDeviations}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-xl shadow-xs transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold rounded-xl shadow-xs transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>Log Deviation</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center space-x-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{deviations.length}</div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Total Logged Deviations
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
            <Clock className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {deviations.filter((d) => d.status !== 'closed').length}
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Open / In-Remediation
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {deviations.filter((d) => d.status === 'closed').length}
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              QA Closed & Verified
            </div>
          </div>
        </div>
      </div>

      {/* Deviations List */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
            Deviation & CAPA Register
          </h2>
          <div className="w-64">
            <input
              type="text"
              placeholder="Search deviations..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-xl"
            />
          </div>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500">Loading deviations...</div>
        ) : filteredDeviations.length === 0 ? (
          <div className="p-12 text-center text-slate-500">
            <CheckCircle2 className="w-12 h-12 mx-auto text-emerald-400 mb-2" />
            <p className="text-sm font-medium text-slate-700">No open deviations recorded.</p>
            <p className="text-xs text-slate-500 mt-1">
              All qualification test runs are currently executing without active non-conformances.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3.5 px-6">Deviation ID</th>
                  <th className="py-3.5 px-6">Title & Root Cause</th>
                  <th className="py-3.5 px-6">Impact Assessment</th>
                  <th className="py-3.5 px-6">CAPA Actions</th>
                  <th className="py-3.5 px-6">Status</th>
                  <th className="py-3.5 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredDeviations.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-4 px-6 font-mono font-bold text-xs text-navy-800 align-top">
                      {d.deviation_id}
                    </td>
                    <td className="py-4 px-6 align-top max-w-xs">
                      <div className="text-xs font-bold text-slate-900 leading-snug">
                        {d.title}
                      </div>
                      {d.root_cause && (
                        <div className="text-[11px] text-slate-600 mt-1">
                          <span className="font-semibold text-slate-700">Root Cause:</span> {d.root_cause}
                        </div>
                      )}
                    </td>
                    <td className="py-4 px-6 text-xs text-slate-700 align-top max-w-xs">
                      {d.impact_assessment || 'Pending assessment'}
                    </td>
                    <td className="py-4 px-6 align-top">
                      {d.capa_actions && d.capa_actions.length > 0 ? (
                        <div className="space-y-1">
                          {d.capa_actions.map((c) => (
                            <div key={c.id} className="text-xs">
                              <span className="font-mono text-[10px] bg-slate-100 px-1.5 py-0.5 rounded text-slate-700 uppercase font-semibold">
                                {c.action_type}
                              </span>
                              <div className="text-[11px] text-slate-600 truncate mt-0.5 max-w-[180px]">
                                {c.description}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400 italic">No CAPA assigned</span>
                      )}
                    </td>
                    <td className="py-4 px-6 align-top">
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                          d.status === 'closed'
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-rose-50 text-rose-700 border-rose-200'
                        }`}
                      >
                        {d.status}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-right align-top space-x-2">
                      {d.status !== 'closed' && (
                        <>
                          <button
                            onClick={() => setActiveDevForCapa(d)}
                            className="inline-flex items-center space-x-1 px-2.5 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg transition-colors"
                          >
                            <span>+ CAPA</span>
                          </button>
                          <button
                            onClick={() => setActiveDevForClose(d)}
                            className="inline-flex items-center space-x-1 px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-xs font-semibold rounded-lg border border-emerald-200 transition-colors"
                          >
                            <Check className="w-3.5 h-3.5" />
                            <span>QA Close</span>
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create Deviation Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Log Qualification Deviation</h3>
            <form onSubmit={handleCreateDeviation} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-700">Deviation Title *</label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Audit trail record missing UTC offset notation"
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Observed Condition / Description</label>
                <textarea
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="During OQ-004 execution, timestamp was recorded in local time without timezone identifier."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Impact Assessment</label>
                <textarea
                  rows={2}
                  value={impactAssessment}
                  onChange={(e) => setImpactAssessment(e.target.value)}
                  placeholder="Potential ambiguity in multi-site cross-facility audit trail inspections under 21 CFR § 11.10(e)."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Initial Root Cause Analysis</label>
                <input
                  type="text"
                  value={rootCause}
                  onChange={(e) => setRootCause(e.target.value)}
                  placeholder="Default logger configuration omitted ISO 8601 'Z' suffix."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-navy-800 text-white text-xs font-semibold rounded-xl hover:bg-navy-900 disabled:opacity-50"
                >
                  {submitting ? 'Logging...' : 'Log Deviation'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add CAPA Modal */}
      {activeDevForCapa && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">
              Attach CAPA Action — {activeDevForCapa.deviation_id}
            </h3>
            <form onSubmit={handleAddCapa} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-700">CAPA Action Type</label>
                <select
                  value={capaType}
                  onChange={(e) => setCapaType(e.target.value)}
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                >
                  <option value="corrective">Corrective Action</option>
                  <option value="preventive">Preventive Action</option>
                  <option value="remediation">Configuration Remediation</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Action Description *</label>
                <textarea
                  required
                  rows={3}
                  value={capaDescription}
                  onChange={(e) => setCapaDescription(e.target.value)}
                  placeholder="Update datetime formatter in backend logger service and verify with automated regression test."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setActiveDevForCapa(null)}
                  className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-navy-800 text-white text-xs font-semibold rounded-xl hover:bg-navy-900 disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : 'Attach Action'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Close Deviation Modal */}
      {activeDevForClose && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">
              QA Quality Closure — {activeDevForClose.deviation_id}
            </h3>
            <p className="text-xs text-slate-600">
              Verify that corrective actions have been fully verified and that retesting satisfies all applicable acceptance criteria.
            </p>
            <form onSubmit={handleCloseDeviation} className="space-y-3">
              <textarea
                required
                rows={3}
                value={closureNotes}
                onChange={(e) => setClosureNotes(e.target.value)}
                placeholder="Enter QA verification evidence and sign-off rationale..."
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setActiveDevForClose(null)}
                  className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-emerald-600 text-white text-xs font-semibold rounded-xl hover:bg-emerald-700 disabled:opacity-50"
                >
                  {submitting ? 'Closing...' : 'Confirm QA Closure'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
