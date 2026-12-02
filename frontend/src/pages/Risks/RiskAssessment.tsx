import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  ShieldAlert,
  Plus,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Search,
  Filter,
  Sparkles,
  Layers,
  Activity,
  GitBranch,
  ShieldCheck,
  Cpu,
  Flame,
  CheckSquare,
  ArrowRight,
  PlusCircle,
} from 'lucide-react';
import { risksApi, riskIntelligenceApi, projectsApi } from '../../lib/api';
import type { Risk, RiskMethodology } from '../../types';

export const RiskAssessmentPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();

  // Active view: 'register' | 'methodology_view'
  const [activeMethodology, setActiveMethodology] = useState<RiskMethodology | 'all'>('all');
  const [risks, setRisks] = useState<Risk[]>([]);
  const [summary, setSummary] = useState<any>({
    total_risks: 0,
    critical: 0,
    high: 0,
    medium: 0,
    low: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Search & Filter
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  // Modals & Drawers
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showRecommenderModal, setShowRecommenderModal] = useState(false);
  const [selectedRiskForMitigation, setSelectedRiskForMitigation] = useState<Risk | null>(null);

  // Form state for risk creation
  const [formMethodology, setFormMethodology] = useState<RiskMethodology>('fmea');
  const [failureMode, setFailureMode] = useState('');
  const [cause, setCause] = useState('');
  const [effect, setEffect] = useState('');
  const [currentControls, setCurrentControls] = useState('');
  const [severity, setSeverity] = useState(3);
  const [occurrenceOrLikelihood, setOccurrenceOrLikelihood] = useState(3);
  const [detectability, setDetectability] = useState(2);
  const [submitting, setSubmitting] = useState(false);

  // Methodology-specific form fields
  const [hazopGuideWord, setHazopGuideWord] = useState('NO / NOT');
  const [hazopParameter, setHazopParameter] = useState('Flow');
  const [hazopNode, setHazopNode] = useState('Buffer Addition Line');
  const [ftaTopEvent, setFtaTopEvent] = useState('Loss of Validated Audit Trail');
  const [ftaGate, setFtaGate] = useState('OR');
  const [haccpProcessStep, setHaccpProcessStep] = useState('Sterilization Hold');
  const [haccpIsCcp, setHaccpIsCcp] = useState(true);
  const [bowtieHazard, setBowtieHazard] = useState('Unauthorized Database Access');
  const [cyberFunction, setCyberFunction] = useState('PROTECT');
  const [aiRmfFunction, setAiRmfFunction] = useState('MEASURE');

  // AI Recommender state
  const [recSystemName, setRecSystemName] = useState('Regulated LIMS & Chromatography Platform');
  const [recGampCat, setRecGampCat] = useState(4);
  const [recHasAi, setRecHasAi] = useState(false);
  const [recIsContinuous, setRecIsContinuous] = useState(false);
  const [recommending, setRecommending] = useState(false);
  const [recommendationResult, setRecommendationResult] = useState<any>(null);

  // Mitigation Form
  const [mitigationTitle, setMitigationTitle] = useState('');
  const [mitigationDesc, setMitigationDesc] = useState('');
  const [mitigationType, setMitigationType] = useState('PREVENTIVE');
  const [addingMitigation, setAddingMitigation] = useState(false);

  const fetchRisks = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const methParam = activeMethodology === 'all' ? undefined : activeMethodology;
      const statusParam = statusFilter === 'all' ? undefined : statusFilter;
      const data = await riskIntelligenceApi.getConsolidatedRegister(
        projectId,
        methParam,
        statusParam
      );
      setRisks(data.items || []);
      setSummary(data.summary || {});
    } catch (err: any) {
      console.error('Failed to load risks:', err);
      setError(err.response?.data?.detail || 'Failed to load risk register');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRisks();
  }, [projectId, activeMethodology, statusFilter]);

  // Handle Risk Creation
  const handleCreateRisk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setSubmitting(true);
    setError(null);

    let preScores: any = {};
    let methodologyData: any = {};

    if (formMethodology === 'fmea') {
      preScores = { severity, occurrence: occurrenceOrLikelihood, detectability };
      methodologyData = { system_component: 'Operational Subsystem' };
    } else if (formMethodology === 'matrix_5x5') {
      preScores = { severity, likelihood: occurrenceOrLikelihood };
      methodologyData = { matrix_category: 'Standard GxP Software' };
    } else if (formMethodology === 'hazop') {
      preScores = { consequence_severity: severity, likelihood: occurrenceOrLikelihood };
      methodologyData = {
        node: hazopNode,
        parameter: hazopParameter,
        guide_word: hazopGuideWord,
        deviation: `${hazopGuideWord} ${hazopParameter}`,
        safeguards: currentControls,
      };
    } else if (formMethodology === 'fta') {
      preScores = { basic_event_probabilities: [0.05, 0.02], gate_type: ftaGate };
      methodologyData = { top_event: ftaTopEvent, logic_gate: ftaGate };
    } else if (formMethodology === 'haccp') {
      preScores = { is_ccp: haccpIsCcp, severity };
      methodologyData = {
        process_step: haccpProcessStep,
        is_ccp: haccpIsCcp,
        critical_limit: 'Process tolerance limits',
      };
    } else if (formMethodology === 'bowtie') {
      preScores = { consequence_severity: severity };
      methodologyData = {
        central_hazard: bowtieHazard,
        threats: ['Human error', 'Network glitch'],
        preventive_barriers: ['Automated interlock'],
        recovery_barriers: ['Incident containment procedure'],
      };
    } else if (formMethodology === 'cybersecurity_nist') {
      preScores = { impact_score: severity, threat_likelihood: occurrenceOrLikelihood };
      methodologyData = { nist_function: cyberFunction, asset: 'Application Server' };
    } else if (formMethodology === 'ai_risk_rmf') {
      preScores = { harm_severity: severity, autonomy_level: occurrenceOrLikelihood, human_in_loop: true };
      methodologyData = { rmf_function: aiRmfFunction, human_oversight: 'Four-Eyes Review Gate' };
    }

    try {
      await risksApi.create(projectId, {
        failure_mode: failureMode,
        cause,
        effect,
        current_controls: currentControls,
        methodology: formMethodology,
        methodology_data: methodologyData,
        pre_mitigation_scores: preScores,
      });

      setShowCreateModal(false);
      setFailureMode('');
      setCause('');
      setEffect('');
      setCurrentControls('');
      fetchRisks();
    } catch (err: any) {
      console.error('Failed to create risk:', err);
      setError(err.response?.data?.detail || 'Failed to create risk item');
    } finally {
      setSubmitting(false);
    }
  };

  // Run AI Recommender
  const handleRunRecommender = async () => {
    if (!projectId) return;
    setRecommending(true);
    try {
      const res = await riskIntelligenceApi.recommendMethodology(projectId, {
        system_name: recSystemName,
        gamp_category: recGampCat,
        has_ai_components: recHasAi,
        is_continuous_process: recIsContinuous,
      });
      setRecommendationResult(res);
    } catch (err: any) {
      alert(`Recommendation failed: ${err.message}`);
    } finally {
      setRecommending(false);
    }
  };

  // Add Mitigation to a Risk
  const handleAddMitigation = async () => {
    if (!projectId || !selectedRiskForMitigation) return;
    setAddingMitigation(true);
    try {
      await riskIntelligenceApi.addMitigation(projectId, selectedRiskForMitigation.id, {
        action_title: mitigationTitle,
        description: mitigationDesc,
        mitigation_type: mitigationType,
      });
      setMitigationTitle('');
      setMitigationDesc('');
      setSelectedRiskForMitigation(null);
      fetchRisks();
    } catch (err: any) {
      alert(`Failed to add mitigation: ${err.message}`);
    } finally {
      setAddingMitigation(false);
    }
  };

  // QA Accept Risk
  const handleAcceptRisk = async (riskId: string) => {
    if (!projectId) return;
    try {
      await risksApi.accept(projectId, riskId, 'QA Approved Risk under ICH Q9(R1)');
      fetchRisks();
    } catch (err: any) {
      alert(`Failed to accept risk: ${err.response?.data?.detail || err.message}`);
    }
  };

  const getRiskLevelBadge = (level?: string | null) => {
    switch (level) {
      case 'Critical':
        return 'bg-rose-100 text-rose-800 border-rose-300';
      case 'High':
        return 'bg-amber-100 text-amber-800 border-amber-300';
      case 'Medium':
        return 'bg-blue-100 text-blue-800 border-blue-300';
      default:
        return 'bg-emerald-100 text-emerald-800 border-emerald-300';
    }
  };

  const filteredRisks = risks.filter((r) => {
    const text = `${r.risk_id} ${r.failure_mode} ${r.cause || ''} ${r.effect || ''}`.toLowerCase();
    return text.includes(searchTerm.toLowerCase());
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <div>
          <div className="flex items-center space-x-2">
            <span className="p-2 bg-rose-50 text-rose-600 rounded-xl">
              <ShieldAlert className="w-6 h-6" />
            </span>
            <h1 className="text-2xl font-bold text-slate-900">
              Multi-Methodology Risk Intelligence
            </h1>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Conforming to ICH Q9(R1) and GAMP 5 Second Edition across 8 specialized pharmaceutical risk assessment methodologies.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setShowRecommenderModal(true)}
            className="px-4 py-2.5 bg-teal-50 hover:bg-teal-100 text-teal-800 text-xs font-semibold rounded-xl flex items-center border border-teal-200 shadow-xs transition-colors"
          >
            <Sparkles className="w-4 h-4 mr-1.5 text-teal-600" />
            AI Methodology Advisor
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-5 py-2.5 bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold rounded-xl flex items-center shadow-md transition-colors"
          >
            <Plus className="w-4 h-4 mr-1.5" />
            New Risk Assessment
          </button>
        </div>
      </div>

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <span className="text-[11px] font-semibold text-slate-400 uppercase">Total Risks</span>
          <p className="text-2xl font-extrabold text-slate-900 mt-1">{summary.total_risks}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <span className="text-[11px] font-semibold text-rose-500 uppercase">Critical Risks</span>
          <p className="text-2xl font-extrabold text-rose-600 mt-1">{summary.critical}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <span className="text-[11px] font-semibold text-amber-500 uppercase">High Risks</span>
          <p className="text-2xl font-extrabold text-amber-600 mt-1">{summary.high}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <span className="text-[11px] font-semibold text-blue-500 uppercase">Medium Risks</span>
          <p className="text-2xl font-extrabold text-blue-600 mt-1">{summary.medium}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
          <span className="text-[11px] font-semibold text-emerald-500 uppercase">Low Risks</span>
          <p className="text-2xl font-extrabold text-emerald-600 mt-1">{summary.low}</p>
        </div>
      </div>

      {/* 8 Methodology Tabs */}
      <div className="flex overflow-x-auto pb-2 scrollbar-none gap-2">
        {[
          { key: 'all', label: 'Consolidated Register', icon: Layers },
          { key: 'fmea', label: 'FMEA (RPN)', icon: Activity },
          { key: 'matrix_5x5', label: '5x5 Heatmap Matrix', icon: Flame },
          { key: 'hazop', label: 'HAZOP Worksheet', icon: GitBranch },
          { key: 'fta', label: 'Fault Tree (FTA)', icon: GitBranch },
          { key: 'haccp', label: 'HACCP (CCPs)', icon: CheckSquare },
          { key: 'bowtie', label: 'Bowtie Analysis', icon: ShieldAlert },
          { key: 'cybersecurity_nist', label: 'Cybersecurity (NIST CSF)', icon: ShieldCheck },
          { key: 'ai_risk_rmf', label: 'AI Risk (NIST AI RMF)', icon: Cpu },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeMethodology === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveMethodology(tab.key as any)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold flex items-center whitespace-nowrap transition-all ${
                isActive
                  ? 'bg-navy-800 text-white shadow-xs'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 mr-1.5 ${isActive ? 'text-teal-400' : 'text-slate-400'}`} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* 5x5 Matrix Heatmap Visualizer (shown when matrix_5x5 tab selected) */}
      {activeMethodology === 'matrix_5x5' && (
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-bold text-slate-900 flex items-center">
              <Flame className="w-4 h-4 mr-1.5 text-amber-500" />
              Interactive 5x5 Pharmaceutical Risk Matrix Heatmap
            </h3>
            <span className="text-xs text-slate-400">Severity (1-5) × Likelihood (1-5)</span>
          </div>
          <div className="grid grid-cols-5 gap-2 max-w-xl mx-auto">
            {[5, 4, 3, 2, 1].map((s) => (
              <React.Fragment key={s}>
                {[1, 2, 3, 4, 5].map((l) => {
                  const score = s * l;
                  const tier =
                    score >= 20 || s === 5
                      ? 'bg-rose-500 text-white'
                      : score >= 12
                      ? 'bg-amber-400 text-slate-900'
                      : score >= 6
                      ? 'bg-blue-300 text-slate-900'
                      : 'bg-emerald-300 text-slate-900';
                  return (
                    <div
                      key={`${s}-${l}`}
                      className={`h-12 rounded-lg flex flex-col items-center justify-center font-bold text-xs shadow-xs ${tier}`}
                    >
                      <span>{score}</span>
                      <span className="text-[9px] opacity-75">
                        S{s} L{l}
                      </span>
                    </div>
                  );
                })}
              </React.Fragment>
            ))}
          </div>
        </div>
      )}

      {/* Risk Table Controls */}
      <div className="flex flex-col sm:flex-row justify-between items-center gap-3 bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search risks by ID, failure mode, or causes..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-lg border border-slate-200 text-xs focus:ring-2 focus:ring-teal-500"
          />
        </div>

        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <span className="text-xs text-slate-500">Status:</span>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-slate-200 text-xs bg-white focus:ring-2 focus:ring-teal-500"
          >
            <option value="all">All Statuses</option>
            <option value="draft">Draft</option>
            <option value="under_review">Under Review</option>
            <option value="accepted">QA Accepted</option>
            <option value="mitigated">Mitigated</option>
          </select>
        </div>
      </div>

      {/* Unified Risk Register Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        {loading ? (
          <div className="py-24 text-center text-slate-400 text-xs">Loading risks...</div>
        ) : filteredRisks.length === 0 ? (
          <div className="py-16 text-center text-slate-400 text-xs">
            No risk records found matching current criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                  <th className="py-3.5 px-4">Risk ID</th>
                  <th className="py-3.5 px-4">Methodology</th>
                  <th className="py-3.5 px-4">Failure Mode / Hazard</th>
                  <th className="py-3.5 px-4">Potential Cause</th>
                  <th className="py-3.5 px-4">Risk Level</th>
                  <th className="py-3.5 px-4">Mitigations</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {filteredRisks.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3.5 px-4 font-mono font-bold text-navy-800">{r.risk_id}</td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded-md font-mono text-[10px] bg-slate-100 text-slate-700 uppercase font-semibold">
                        {r.methodology || 'fmea'}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-medium text-slate-900 max-w-xs">{r.failure_mode}</td>
                    <td className="py-3.5 px-4 text-slate-500 max-w-xs truncate">{r.cause || '—'}</td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2.5 py-0.5 rounded-full border font-semibold text-[11px] ${getRiskLevelBadge(
                          r.normalized_risk_level || r.calculated_pre_risk_level
                        )}`}
                      >
                        {r.normalized_risk_level || r.calculated_pre_risk_level || 'Medium'}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <button
                        onClick={() => setSelectedRiskForMitigation(r)}
                        className="text-teal-700 hover:text-teal-900 font-semibold flex items-center"
                      >
                        <PlusCircle className="w-3.5 h-3.5 mr-1" />
                        {r.mitigations_count || 0} Action(s)
                      </button>
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                          r.status === 'accepted'
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {r.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      {r.status !== 'accepted' && (
                        <button
                          onClick={() => handleAcceptRisk(r.id)}
                          className="px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 rounded font-semibold text-[11px] border border-emerald-200 transition-colors"
                        >
                          QA Accept
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* AI Methodology Recommender Modal */}
      {showRecommenderModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <div className="flex justify-between items-start">
              <div>
                <span className="text-xs font-bold text-teal-700 bg-teal-50 px-2.5 py-1 rounded-md">
                  ICH Q9(R1) AI Advisor
                </span>
                <h3 className="text-lg font-bold text-slate-900 mt-2">
                  Risk Methodology Recommender
                </h3>
              </div>
              <button
                onClick={() => {
                  setShowRecommenderModal(false);
                  setRecommendationResult(null);
                }}
                className="text-slate-400 hover:text-slate-600 text-sm"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">System Name / Type</label>
                <input
                  type="text"
                  value={recSystemName}
                  onChange={(e) => setRecSystemName(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">GAMP Category</label>
                  <select
                    value={recGampCat}
                    onChange={(e) => setRecGampCat(Number(e.target.value))}
                    className="w-full px-3 py-2 border rounded-xl bg-white"
                  >
                    <option value={1}>Cat 1 - Infrastructure Software</option>
                    <option value={3}>Cat 3 - Non-Configured Product</option>
                    <option value={4}>Cat 4 - Configured Product</option>
                    <option value={5}>Cat 5 - Custom/Bespoke Code</option>
                  </select>
                </div>
                <div className="space-y-2 pt-5">
                  <label className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      checked={recHasAi}
                      onChange={(e) => setRecHasAi(e.target.checked)}
                      className="rounded text-navy-800"
                    />
                    <span>AI / ML Components</span>
                  </label>
                  <label className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      checked={recIsContinuous}
                      onChange={(e) => setRecIsContinuous(e.target.checked)}
                      className="rounded text-navy-800"
                    />
                    <span>Continuous Processing (PLC)</span>
                  </label>
                </div>
              </div>
            </div>

            {recommendationResult ? (
              <div className="p-4 bg-teal-50 rounded-xl border border-teal-100 text-xs space-y-2">
                <span className="font-bold text-teal-900 block text-sm">
                  Recommended: {recommendationResult.recommended_methodology.toUpperCase()}
                </span>
                <p className="text-teal-800 leading-relaxed">{recommendationResult.rationale}</p>
                <button
                  onClick={() => {
                    setFormMethodology(recommendationResult.recommended_methodology);
                    setShowRecommenderModal(false);
                    setShowCreateModal(true);
                  }}
                  className="mt-2 w-full py-2 bg-navy-800 hover:bg-navy-900 text-white rounded-xl font-semibold shadow-xs"
                >
                  Apply & Author in {recommendationResult.recommended_methodology.toUpperCase()}
                </button>
              </div>
            ) : (
              <div className="flex justify-end pt-2">
                <button
                  onClick={handleRunRecommender}
                  disabled={recommending}
                  className="px-5 py-2.5 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-xs font-semibold flex items-center shadow-md"
                >
                  {recommending ? (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                      Evaluating System...
                    </>
                  ) : (
                    <>
                      Generate Recommendation
                      <ArrowRight className="w-4 h-4 ml-1.5" />
                    </>
                  )}
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Create Risk Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center">
              <h3 className="text-lg font-bold text-slate-900">New Risk Assessment</h3>
              <button onClick={() => setShowCreateModal(false)} className="text-slate-400">
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateRisk} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Selected Risk Methodology
                </label>
                <select
                  value={formMethodology}
                  onChange={(e) => setFormMethodology(e.target.value as any)}
                  className="w-full px-3 py-2 border rounded-xl bg-white font-medium"
                >
                  <option value="fmea">FMEA (Failure Mode and Effects Analysis)</option>
                  <option value="matrix_5x5">5x5 Risk Matrix (Likelihood x Severity)</option>
                  <option value="hazop">HAZOP (Hazard and Operability Study)</option>
                  <option value="fta">Fault Tree Analysis (FTA - Logic Gates)</option>
                  <option value="haccp">HACCP (Critical Control Point)</option>
                  <option value="bowtie">Bowtie Analysis (Threats & Barriers)</option>
                  <option value="cybersecurity_nist">Cybersecurity Risk (NIST CSF 2.0)</option>
                  <option value="ai_risk_rmf">AI Risk Assessment (NIST AI RMF 1.0)</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">
                  Failure Mode / Top Event Statement
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Electronic audit trail truncation upon network timeout"
                  value={failureMode}
                  onChange={(e) => setFailureMode(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Potential Cause</label>
                  <input
                    type="text"
                    placeholder="e.g., Socket buffer overflow"
                    value={cause}
                    onChange={(e) => setCause(e.target.value)}
                    className="w-full px-3 py-2 border rounded-xl"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Potential Effect</label>
                  <input
                    type="text"
                    placeholder="e.g., 21 CFR 11.10(e) non-conformance"
                    value={effect}
                    onChange={(e) => setEffect(e.target.value)}
                    className="w-full px-3 py-2 border rounded-xl"
                  />
                </div>
              </div>

              {/* Scoring Sliders */}
              <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
                <span className="font-bold text-slate-800 block">Pre-Mitigation Scoring</span>
                <div>
                  <div className="flex justify-between">
                    <span>Severity (Harm to Patient / Data Integrity)</span>
                    <span className="font-bold">{severity} / 5</span>
                  </div>
                  <input
                    type="range"
                    min="1"
                    max="5"
                    value={severity}
                    onChange={(e) => setSeverity(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between">
                    <span>Occurrence / Likelihood</span>
                    <span className="font-bold">{occurrenceOrLikelihood} / 5</span>
                  </div>
                  <input
                    type="range"
                    min="1"
                    max="5"
                    value={occurrenceOrLikelihood}
                    onChange={(e) => setOccurrenceOrLikelihood(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                {formMethodology === 'fmea' && (
                  <div>
                    <div className="flex justify-between">
                      <span>Detectability (1=High Detection, 5=Undetected)</span>
                      <span className="font-bold">{detectability} / 5</span>
                    </div>
                    <input
                      type="range"
                      min="1"
                      max="5"
                      value={detectability}
                      onChange={(e) => setDetectability(Number(e.target.value))}
                      className="w-full"
                    />
                  </div>
                )}
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Current Controls</label>
                <input
                  type="text"
                  placeholder="e.g., Automatic retry logic and error logging"
                  value={currentControls}
                  onChange={(e) => setCurrentControls(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 font-semibold text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2 bg-navy-800 text-white rounded-xl font-semibold shadow-xs"
                >
                  {submitting ? 'Creating...' : 'Record Risk Entry'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Mitigation Modal */}
      {selectedRiskForMitigation && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <h3 className="text-lg font-bold text-slate-900">
              Add Risk Mitigation for {selectedRiskForMitigation.risk_id}
            </h3>
            <p className="text-xs text-slate-500">
              Action item conforming to ICH Q9(R1) Risk Control to achieve acceptable residual risk.
            </p>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Mitigation Action Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Implement disk-backed write-ahead queue"
                  value={mitigationTitle}
                  onChange={(e) => setMitigationTitle(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Description & Verification Method</label>
                <textarea
                  rows={3}
                  placeholder="Technical details and protocol steps to verify effectiveness."
                  value={mitigationDesc}
                  onChange={(e) => setMitigationDesc(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Control Type</label>
                <select
                  value={mitigationType}
                  onChange={(e) => setMitigationType(e.target.value)}
                  className="w-full px-3 py-2 border rounded-xl bg-white"
                >
                  <option value="PREVENTIVE">Preventive Control</option>
                  <option value="DETECTIVE">Detective Control</option>
                  <option value="CORRECTIVE">Corrective Action</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <button
                onClick={() => setSelectedRiskForMitigation(null)}
                className="px-4 py-2 font-semibold text-slate-600 text-xs"
              >
                Cancel
              </button>
              <button
                onClick={handleAddMitigation}
                disabled={addingMitigation || !mitigationTitle}
                className="px-5 py-2 bg-navy-800 text-white rounded-xl text-xs font-semibold shadow-xs"
              >
                {addingMitigation ? 'Adding...' : 'Attach Mitigation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
