import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Play,
  FileText,
  Sliders,
  Lock,
  Clock,
  Layers,
  FileCheck,
  Check,
  ChevronRight,
  AlertTriangle,
} from 'lucide-react';
import { part11Api } from '../../lib/api';
import type {
  Part11Assessment,
  Part11Control,
  Part11Finding,
  Part11Deliverable,
} from '../../types';

export const Part11CompliancePage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [assessment, setAssessment] = useState<Part11Assessment | null>(null);
  const [controls, setControls] = useState<Part11Control[]>([]);
  const [findings, setFindings] = useState<Part11Finding[]>([]);
  const [deliverables, setDeliverables] = useState<Part11Deliverable[]>([]);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [generatingDocs, setGeneratingDocs] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'matrix' | 'findings' | 'deliverables' | 'intake'>('matrix');

  // Intake Form
  const [showIntakeModal, setShowIntakeModal] = useState(false);
  const [systemName, setSystemName] = useState('GENQUANTAA CSV Copilot');
  const [systemVersion, setSystemVersion] = useState('v1.0.0');
  const [intendedUse, setIntendedUse] = useState(
    'Automated Computerized System Validation (CSV) life-cycle deliverable generation, traceability management, and 21 CFR Part 11 compliance checking for GxP regulated computerized systems.'
  );
  const [regulatedProcess, setRegulatedProcess] = useState('GxP Software Quality Assurance & CSV Validation');
  const [reliesOnElectronicRecords, setReliesOnElectronicRecords] = useState(true);
  const [replacesHandwrittenSignatures, setReplacesHandwrittenSignatures] = useState(true);
  const [isOpenSystem, setIsOpenSystem] = useState(false);

  // Four-Eyes QA Sign-off
  const [showSignoffModal, setShowSignoffModal] = useState(false);
  const [signoffNotes, setSignoffNotes] = useState('');
  const [signingOff, setSigningOff] = useState(false);

  const fetchAll = () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    Promise.all([
      part11Api.getAssessment(projectId),
      part11Api.getControls(projectId),
      part11Api.getFindings(projectId),
      part11Api.getDeliverables(projectId),
    ])
      .then(([ass, ctrls, fnds, dels]) => {
        setAssessment(ass);
        setControls(ctrls);
        setFindings(fnds);
        setDeliverables(dels);
        if (ass) {
          setSystemName(ass.system_name);
          setSystemVersion(ass.system_version);
          setIntendedUse(ass.intended_use);
          if (ass.regulated_process) setRegulatedProcess(ass.regulated_process);
          setReliesOnElectronicRecords(ass.relies_on_electronic_records);
          setReplacesHandwrittenSignatures(ass.replaces_handwritten_signatures);
          setIsOpenSystem(ass.is_open_system);
        }
      })
      .catch((err) => {
        console.error('Failed to load Part 11 data:', err);
        setError(err.response?.data?.detail || 'Failed to load Part 11 compliance data');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchAll();
  }, [projectId]);

  const handleSaveIntake = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await part11Api.createAssessment(projectId, {
        system_name: systemName,
        system_version: systemVersion,
        intended_use: intendedUse,
        regulated_process: regulatedProcess,
        relies_on_electronic_records: reliesOnElectronicRecords,
        replaces_handwritten_signatures: replacesHandwrittenSignatures,
        is_open_system: isOpenSystem,
        applicable_predicate_rules: ['21 CFR Part 211', '21 CFR Part 820', '21 CFR Part 11'],
        record_types: ['Validation Deliverables', 'Electronic Audit Logs', 'Test Execution Evidence'],
      });
      setAssessment(res);
      setShowIntakeModal(false);
      setSuccessMsg('Part 11 Applicability Intake Assessment successfully recorded.');
      fetchAll();
    } catch (err: any) {
      console.error('Failed to save assessment:', err);
      setError(err.response?.data?.detail || 'Failed to save applicability assessment');
    } finally {
      setLoading(false);
    }
  };

  const handleRunEvaluation = async () => {
    if (!projectId) return;
    setEvaluating(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await part11Api.evaluate(projectId);
      setSuccessMsg(`Deterministic Part 11 Checker completed: ${res.findings_generated} finding(s) evaluated.`);
      fetchAll();
    } catch (err: any) {
      console.error('Evaluation failed:', err);
      setError(
        err.response?.data?.detail ||
          'Failed to execute Part 11 compliance evaluation. Ensure applicability assessment is completed.'
      );
    } finally {
      setEvaluating(false);
    }
  };

  const handleGenerateDeliverables = async () => {
    if (!projectId) return;
    setGeneratingDocs(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await part11Api.generateDeliverables(projectId);
      setSuccessMsg(`Successfully compiled all ${res.deliverables_generated} Part 11 validation deliverables (P11-D01 to P11-D12).`);
      fetchAll();
    } catch (err: any) {
      console.error('Deliverables generation failed:', err);
      setError(err.response?.data?.detail || 'Failed to compile Part 11 deliverables');
    } finally {
      setGeneratingDocs(false);
    }
  };

  const handleSignoff = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setSigningOff(true);
    setError(null);
    try {
      await part11Api.approveAssessment(projectId, signoffNotes || 'QA Compliance Sign-Off');
      setShowSignoffModal(false);
      setSuccessMsg('Four-Eyes QA sign-off recorded on Part 11 compliance assessment.');
      fetchAll();
    } catch (err: any) {
      console.error('QA sign-off failed:', err);
      setError(err.response?.data?.detail || 'Segregation of duties violation: Author cannot approve assessment.');
    } finally {
      setSigningOff(false);
    }
  };

  const findingMap = new Map<string, Part11Finding>();
  findings.forEach((f) => findingMap.set(f.control_id, f));

  const passCount = findings.filter((f) => f.status.includes('Pass')).length;
  const failCount = findings.filter((f) => f.status === 'Fail').length;
  const pendingCount = findings.filter((f) => f.status.includes('Pending') || f.status.includes('Not')).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              21 CFR Part 11 Compliance Agent
            </h1>
            <span className="text-[10px] font-mono uppercase bg-teal-50 text-teal-800 border border-teal-200 px-2 py-0.5 rounded font-bold">
              URS: GQ-ADLC-P11-001
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">
            Dedicated compliance engine mapping closed/open system controls (§ 11.10 - § 11.300), evaluating evidence, compiling 12 regulatory deliverables, and enforcing Four-Eyes QA governance.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={fetchAll}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-xl shadow-xs transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={handleRunEvaluation}
            disabled={evaluating || !assessment}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold rounded-xl shadow-xs transition-colors disabled:opacity-50"
          >
            <Play className={`w-3.5 h-3.5 ${evaluating ? 'animate-spin' : ''}`} />
            <span>{evaluating ? 'Evaluating...' : 'Run Part 11 Audit'}</span>
          </button>

          <button
            onClick={handleGenerateDeliverables}
            disabled={generatingDocs || !assessment}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold rounded-xl shadow-xs transition-colors disabled:opacity-50"
          >
            <FileText className={`w-3.5 h-3.5 ${generatingDocs ? 'animate-spin' : ''}`} />
            <span>Compile 12 Deliverables</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center space-x-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm flex items-center space-x-3">
          <CheckCircle2 className="w-5 h-5 flex-shrink-0 text-emerald-600" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Assessment Overview Banner */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="space-y-1">
          <div className="flex items-center space-x-2">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              System Scope:
            </span>
            <span className="text-sm font-bold text-slate-900">
              {assessment ? `${assessment.system_name} (${assessment.system_version})` : 'Not Assessed Yet'}
            </span>
            {assessment && (
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                  assessment.status === 'qa_approved'
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-amber-50 text-amber-700 border-amber-200'
                }`}
              >
                {assessment.status}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-600 max-w-2xl">
            {assessment?.intended_use ||
              'Complete the project intake assessment to define system boundaries and predicate rule applicability.'}
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setShowIntakeModal(true)}
            className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-xl transition-colors"
          >
            {assessment ? 'Update Intake' : 'Define Intake'}
          </button>
          {assessment && assessment.status !== 'qa_approved' && (
            <button
              onClick={() => setShowSignoffModal(true)}
              className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-xl transition-colors shadow-xs"
            >
              Four-Eyes Sign-Off
            </button>
          )}
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-navy-50 text-navy-800 flex items-center justify-center">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{controls.length}</div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Regulatory Controls
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{passCount}</div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Verified Passed
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
            <AlertCircle className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{failCount}</div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Compliance Deficiencies
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-teal-50 text-teal-600 flex items-center justify-center">
            <FileText className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{deliverables.length}</div>
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Generated Deliverables
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex bg-white p-1 rounded-2xl border border-slate-200 shadow-xs max-w-md">
        <button
          onClick={() => setActiveTab('matrix')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-xl transition-colors ${
            activeTab === 'matrix' ? 'bg-navy-800 text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Controls Matrix ({controls.length})
        </button>
        <button
          onClick={() => setActiveTab('findings')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-xl transition-colors ${
            activeTab === 'findings' ? 'bg-navy-800 text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Audit Findings ({findings.length})
        </button>
        <button
          onClick={() => setActiveTab('deliverables')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-xl transition-colors ${
            activeTab === 'deliverables' ? 'bg-navy-800 text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Deliverables ({deliverables.length}/12)
        </button>
      </div>

      {/* Tab Content: Controls Matrix */}
      {activeTab === 'matrix' && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              21 CFR Part 11 Regulatory Controls Baseline (§ 11.10 - § 11.300)
            </h2>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3.5 px-6">Control ID</th>
                  <th className="py-3.5 px-6">21 CFR Clause</th>
                  <th className="py-3.5 px-6">Requirement Title & Specification</th>
                  <th className="py-3.5 px-6">Category</th>
                  <th className="py-3.5 px-6">Evaluation Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {controls.map((ctrl) => {
                  const finding = findingMap.get(ctrl.control_id);
                  return (
                    <tr key={ctrl.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="py-4 px-6 font-mono font-bold text-xs text-navy-800 align-top">
                        {ctrl.control_id}
                      </td>
                      <td className="py-4 px-6 font-mono font-semibold text-xs text-teal-800 align-top">
                        {ctrl.clause}
                      </td>
                      <td className="py-4 px-6 align-top max-w-md">
                        <div className="text-xs font-bold text-slate-900 leading-snug">
                          {ctrl.title}
                        </div>
                        <div className="text-[11px] text-slate-600 mt-1 leading-relaxed">
                          {ctrl.description}
                        </div>
                      </td>
                      <td className="py-4 px-6 align-top">
                        <span className="text-[10px] font-mono uppercase bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-semibold">
                          {ctrl.control_type}
                        </span>
                      </td>
                      <td className="py-4 px-6 align-top">
                        {finding ? (
                          <span
                            className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                              finding.status.includes('Pass')
                                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                : finding.status === 'Fail'
                                ? 'bg-rose-50 text-rose-700 border-rose-200'
                                : 'bg-amber-50 text-amber-700 border-amber-200'
                            }`}
                          >
                            {finding.status}
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400 italic">Not evaluated</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab Content: Findings */}
      {activeTab === 'findings' && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Deterministic Compliance Findings Register
            </h2>
          </div>

          {findings.length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <CheckCircle2 className="w-12 h-12 mx-auto text-slate-300 mb-2" />
              <p className="text-sm font-medium text-slate-700">No findings generated yet.</p>
              <p className="text-xs text-slate-500 mt-1">
                Click 'Run Part 11 Audit' above to evaluate the project against the 17 Part 11 controls.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                  <tr>
                    <th className="py-3.5 px-6">Finding ID</th>
                    <th className="py-3.5 px-6">Control / Clause</th>
                    <th className="py-3.5 px-6">Observed Condition & Evidence</th>
                    <th className="py-3.5 px-6">Severity</th>
                    <th className="py-3.5 px-6">Status</th>
                    <th className="py-3.5 px-6">Remediation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {findings.map((f) => (
                    <tr key={f.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="py-4 px-6 font-mono font-bold text-xs text-navy-800 align-top">
                        {f.finding_id}
                      </td>
                      <td className="py-4 px-6 align-top">
                        <div className="font-mono text-xs font-bold text-slate-900">
                          {f.control_id}
                        </div>
                        <div className="font-mono text-[10px] text-teal-800">
                          {f.source_clause}
                        </div>
                      </td>
                      <td className="py-4 px-6 align-top max-w-sm">
                        <div className="text-xs font-semibold text-slate-800 leading-snug">
                          {f.finding_description}
                        </div>
                        <div className="text-[11px] text-slate-600 mt-1">
                          <span className="font-medium text-slate-700">Observed:</span> {f.observed_condition}
                        </div>
                      </td>
                      <td className="py-4 px-6 align-top">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded uppercase font-bold font-mono ${
                            f.severity === 'critical'
                              ? 'bg-rose-100 text-rose-800'
                              : f.severity === 'major'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-slate-100 text-slate-700'
                          }`}
                        >
                          {f.severity}
                        </span>
                      </td>
                      <td className="py-4 px-6 align-top">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                            f.status.includes('Pass')
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                              : f.status === 'Fail'
                              ? 'bg-rose-50 text-rose-700 border-rose-200'
                              : 'bg-amber-50 text-amber-700 border-amber-200'
                          }`}
                        >
                          {f.status}
                        </span>
                      </td>
                      <td className="py-4 px-6 align-top text-xs text-slate-600 max-w-xs">
                        {f.recommended_remediation || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab Content: Deliverables */}
      {activeTab === 'deliverables' && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Controlled Part 11 Validation Deliverables (P11-D01 - P11-D12)
            </h2>
            <span className="text-xs text-slate-500 font-mono">
              {deliverables.length} of 12 compiled
            </span>
          </div>

          {deliverables.length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <FileText className="w-12 h-12 mx-auto text-slate-300 mb-2" />
              <p className="text-sm font-medium text-slate-700">No deliverables generated yet.</p>
              <p className="text-xs text-slate-500 mt-1">
                Click 'Compile 12 Deliverables' to assemble the complete URS verification dossier.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                  <tr>
                    <th className="py-3.5 px-6">Deliverable Code</th>
                    <th className="py-3.5 px-6">Deliverable Title</th>
                    <th className="py-3.5 px-6">Version</th>
                    <th className="py-3.5 px-6">Status</th>
                    <th className="py-3.5 px-6">Compiled Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {deliverables.map((del) => (
                    <tr key={del.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="py-4 px-6 font-mono font-bold text-xs text-teal-800">
                        {del.deliverable_code}
                      </td>
                      <td className="py-4 px-6 text-xs font-semibold text-slate-900">
                        {del.deliverable_title}
                      </td>
                      <td className="py-4 px-6 font-mono text-xs text-slate-600">
                        v{del.version}.0
                      </td>
                      <td className="py-4 px-6">
                        <span className="text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono bg-emerald-50 text-emerald-700 border border-emerald-200">
                          {del.status}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-xs text-slate-500">
                        {new Date(del.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Intake Modal */}
      {showIntakeModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">
              Part 11 Applicability Intake Assessment
            </h3>
            <form onSubmit={handleSaveIntake} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700">System Name *</label>
                  <input
                    type="text"
                    required
                    value={systemName}
                    onChange={(e) => setSystemName(e.target.value)}
                    className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">System Version *</label>
                  <input
                    type="text"
                    required
                    value={systemVersion}
                    onChange={(e) => setSystemVersion(e.target.value)}
                    className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Regulated Process</label>
                <input
                  type="text"
                  value={regulatedProcess}
                  onChange={(e) => setRegulatedProcess(e.target.value)}
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Intended Use *</label>
                <textarea
                  required
                  rows={2}
                  value={intendedUse}
                  onChange={(e) => setIntendedUse(e.target.value)}
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div className="space-y-2 pt-2 border-t border-slate-100">
                <label className="flex items-center space-x-2 text-xs text-slate-800">
                  <input
                    type="checkbox"
                    checked={reliesOnElectronicRecords}
                    onChange={(e) => setReliesOnElectronicRecords(e.target.checked)}
                    className="rounded text-teal-600 focus:ring-teal-500"
                  />
                  <span>System relies on electronic records to satisfy predicate rules</span>
                </label>

                <label className="flex items-center space-x-2 text-xs text-slate-800">
                  <input
                    type="checkbox"
                    checked={replacesHandwrittenSignatures}
                    onChange={(e) => setReplacesHandwrittenSignatures(e.target.checked)}
                    className="rounded text-teal-600 focus:ring-teal-500"
                  />
                  <span>Electronic signatures replace handwritten paper signatures</span>
                </label>

                <label className="flex items-center space-x-2 text-xs text-slate-800">
                  <input
                    type="checkbox"
                    checked={isOpenSystem}
                    onChange={(e) => setIsOpenSystem(e.target.checked)}
                    className="rounded text-teal-600 focus:ring-teal-500"
                  />
                  <span>Open System environment (§ 11.30 controls apply)</span>
                </label>
              </div>

              <div className="flex justify-end space-x-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowIntakeModal(false)}
                  className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 bg-navy-800 text-white text-xs font-semibold rounded-xl hover:bg-navy-900 disabled:opacity-50"
                >
                  {loading ? 'Saving...' : 'Save Assessment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Four-Eyes Sign-Off Modal */}
      {showSignoffModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">
              Four-Eyes QA Assessment Approval
            </h3>
            <p className="text-xs text-slate-600">
              Approve this Part 11 applicability assessment and compliance baseline. In accordance with 21 CFR Part 11 segregation of duties, you cannot approve assessments you authored.
            </p>
            <form onSubmit={handleSignoff} className="space-y-3">
              <textarea
                required
                rows={3}
                value={signoffNotes}
                onChange={(e) => setSignoffNotes(e.target.value)}
                placeholder="Enter QA review rationale and approval notes..."
                className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowSignoffModal(false)}
                  className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={signingOff}
                  className="px-4 py-2 bg-emerald-600 text-white text-xs font-semibold rounded-xl hover:bg-emerald-700 disabled:opacity-50"
                >
                  {signingOff ? 'Signing off...' : 'Confirm QA Approval'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
