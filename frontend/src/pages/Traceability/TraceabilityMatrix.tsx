import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  GitBranch,
  CheckCircle2,
  AlertCircle,
  FileCheck,
  Layers,
  ShieldAlert,
  PlayCircle,
  AlertTriangle,
  RefreshCw,
  Search,
  Filter,
} from 'lucide-react';
import { traceabilityApi } from '../../lib/api';
import type { RTMResponse, RTMEntry } from '../../types';

export const TraceabilityMatrixPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [rtm, setRtm] = useState<RTMResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterMode, setFilterMode] = useState<'all' | 'covered' | 'gaps'>('all');

  const fetchRtm = () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    traceabilityApi
      .getRtm(projectId)
      .then((data) => setRtm(data))
      .catch((err) => {
        console.error('Failed to load RTM:', err);
        setError(err.response?.data?.detail || 'Failed to compile Requirements Traceability Matrix');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchRtm();
  }, [projectId]);

  const entries = rtm?.entries || [];

  const filteredEntries = entries.filter((entry) => {
    const matchesSearch =
      entry.req_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      entry.statement.toLowerCase().includes(searchTerm.toLowerCase()) ||
      entry.category.toLowerCase().includes(searchTerm.toLowerCase());

    if (!matchesSearch) return false;

    if (filterMode === 'covered') return entry.is_fully_covered;
    if (filterMode === 'gaps') return !entry.is_fully_covered;
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Requirements Traceability Matrix (RTM)
          </h1>
          <p className="text-sm text-slate-500">
            Authentic bidirectional verification matrix compiled from real database relationships across URS, FMEA Risks, Test Protocols, Executions, and Deviations.
          </p>
        </div>
        <button
          onClick={fetchRtm}
          disabled={loading}
          className="inline-flex items-center space-x-2 px-3 py-2 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-xl shadow-xs transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh Matrix</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center space-x-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Real Coverage Indicator Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-navy-50 text-navy-800 flex items-center justify-center">
            <GitBranch className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {rtm ? rtm.total_requirements : 0}
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Total Baseline Scope
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {rtm ? rtm.covered_requirements : 0}
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Fully Covered
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <AlertCircle className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {rtm ? rtm.total_requirements - rtm.covered_requirements : 0}
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Traceability Gaps
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center">
            <FileCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">
              {rtm ? rtm.coverage_percentage.toFixed(1) : '0.0'}%
            </div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Traceability Coverage
            </div>
          </div>
        </div>
      </div>

      {/* Search & Filter Controls */}
      <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search req ID, statement, category..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
        </div>

        <div className="flex items-center space-x-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-medium">
            <button
              onClick={() => setFilterMode('all')}
              className={`px-3 py-1 rounded-lg transition-colors ${
                filterMode === 'all' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              All ({entries.length})
            </button>
            <button
              onClick={() => setFilterMode('covered')}
              className={`px-3 py-1 rounded-lg transition-colors ${
                filterMode === 'covered' ? 'bg-white text-emerald-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Covered ({entries.filter((e) => e.is_fully_covered).length})
            </button>
            <button
              onClick={() => setFilterMode('gaps')}
              className={`px-3 py-1 rounded-lg transition-colors ${
                filterMode === 'gaps' ? 'bg-white text-rose-700 shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Gaps ({entries.filter((e) => !e.is_fully_covered).length})
            </button>
          </div>
        </div>
      </div>

      {/* Traceability Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
            Bidirectional Traceability Linkages
          </h2>
          <span className="text-xs text-slate-500">
            Showing {filteredEntries.length} of {entries.length} requirements
          </span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500">
            <RefreshCw className="w-8 h-8 mx-auto text-teal-600 animate-spin mb-3" />
            <p className="text-sm font-medium">Compiling authentic traceability matrix...</p>
          </div>
        ) : filteredEntries.length === 0 ? (
          <div className="p-12 text-center">
            <Layers className="w-12 h-12 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-medium text-slate-700">No matrix entries found.</p>
            <p className="text-xs text-slate-500 mt-1">
              Add and approve requirements, link FMEA risks and test cases to populate verified traceability.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3.5 px-4">Coverage</th>
                  <th className="py-3.5 px-4">URS Statement</th>
                  <th className="py-3.5 px-4">FMEA Risk</th>
                  <th className="py-3.5 px-4">Test Protocol</th>
                  <th className="py-3.5 px-4">Executions & Evidence</th>
                  <th className="py-3.5 px-4">Deviations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredEntries.map((entry) => (
                  <tr key={entry.requirement_id} className="hover:bg-slate-50/80 transition-colors">
                    {/* Coverage Status */}
                    <td className="py-4 px-4 align-top">
                      <div className="flex items-center space-x-1.5">
                        {entry.is_fully_covered ? (
                          <span
                            title="Fully covered: Linked Risk, Approved Test Case, and Passed Execution"
                            className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200"
                          >
                            <CheckCircle2 className="w-3 h-3 mr-1 text-emerald-600" />
                            COVERED
                          </span>
                        ) : (
                          <span
                            title="Coverage gap: Missing linked risk, test case, or passed execution"
                            className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200"
                          >
                            <AlertCircle className="w-3 h-3 mr-1 text-amber-600" />
                            GAP
                          </span>
                        )}
                      </div>
                    </td>

                    {/* URS Statement */}
                    <td className="py-4 px-4 align-top max-w-xs">
                      <div className="font-mono font-bold text-navy-800 text-xs">
                        {entry.req_id}
                      </div>
                      <div className="text-slate-800 text-xs mt-1 leading-snug">
                        {entry.statement}
                      </div>
                      <div className="flex items-center space-x-2 mt-1.5">
                        <span className="text-[10px] text-slate-500 font-medium capitalize">
                          {entry.category.replace('_', ' ')}
                        </span>
                        <span className="text-[10px] px-1.5 py-0.2 rounded bg-slate-100 text-slate-600 uppercase font-mono">
                          {entry.requirement_status}
                        </span>
                      </div>
                    </td>

                    {/* Linked Risks */}
                    <td className="py-4 px-4 align-top">
                      {entry.risks.length > 0 ? (
                        <div className="space-y-1">
                          {entry.risks.map((r) => (
                            <div key={r.id} className="text-xs">
                              <span className="font-mono text-[10px] font-bold bg-rose-50 text-rose-800 border border-rose-200 px-1.5 py-0.5 rounded">
                                {r.risk_id}
                              </span>
                              <div className="text-[11px] text-slate-700 mt-0.5 line-clamp-1">
                                {r.failure_mode}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-rose-500 italic flex items-center">
                          <ShieldAlert className="w-3 h-3 mr-1" />
                          No risk linked
                        </span>
                      )}
                    </td>

                    {/* Linked Test Cases */}
                    <td className="py-4 px-4 align-top">
                      {entry.test_cases.length > 0 ? (
                        <div className="space-y-1">
                          {entry.test_cases.map((tc) => (
                            <div key={tc.id} className="text-xs">
                              <span className="font-mono text-[10px] font-bold bg-teal-50 text-teal-800 border border-teal-200 px-1.5 py-0.5 rounded">
                                {tc.test_id}
                              </span>
                              <div className="text-[11px] text-slate-700 mt-0.5 line-clamp-1">
                                {tc.title}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-amber-600 italic flex items-center">
                          <PlayCircle className="w-3 h-3 mr-1" />
                          No test protocol
                        </span>
                      )}
                    </td>

                    {/* Executions & Evidence */}
                    <td className="py-4 px-4 align-top">
                      {entry.executions.length > 0 ? (
                        <div className="space-y-1">
                          {entry.executions.map((ex) => (
                            <div key={ex.id} className="flex items-center space-x-1.5 text-xs">
                              <span
                                className={`text-[10px] px-1.5 py-0.5 rounded uppercase font-semibold font-mono ${
                                  ex.status === 'passed'
                                    ? 'bg-emerald-100 text-emerald-800'
                                    : ex.status === 'failed'
                                    ? 'bg-rose-100 text-rose-800'
                                    : 'bg-slate-100 text-slate-700'
                                }`}
                              >
                                {ex.status}
                              </span>
                              <span className="text-[10px] text-slate-500">
                                {entry.evidence.length} artifact(s)
                              </span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400 italic">Not executed</span>
                      )}
                    </td>

                    {/* Deviations */}
                    <td className="py-4 px-4 align-top">
                      {entry.deviations.length > 0 ? (
                        <div className="space-y-1">
                          {entry.deviations.map((dev) => (
                            <div key={dev.id} className="text-xs">
                              <span className="font-mono text-[10px] font-bold bg-amber-50 text-amber-800 border border-amber-200 px-1.5 py-0.5 rounded">
                                {dev.deviation_id}
                              </span>
                              <div className="text-[10px] text-slate-600 mt-0.5">
                                {dev.status}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
