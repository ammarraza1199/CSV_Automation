import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  PlayCircle,
  Plus,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Search,
  Upload,
  Check,
  FileCheck,
  Clock,
  Shield,
  Layers,
  XCircle,
  AlertTriangle,
  FileText,
  Eye,
} from 'lucide-react';
import { testCasesApi, executionsApi } from '../../lib/api';
import type { TestCase, TestExecution } from '../../types';

export const TestCasesPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [executions, setExecutions] = useState<TestExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'protocols' | 'executions'>('protocols');
  const [searchTerm, setSearchTerm] = useState('');

  // Protocol creation modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [title, setTitle] = useState('');
  const [testType, setTestType] = useState('oq');
  const [objective, setObjective] = useState('');
  const [preconditions, setPreconditions] = useState('');
  const [stepsText, setStepsText] = useState(
    'Step 1: Navigate to electronic signature modal | Enter credentials | Signature prompt renders\nStep 2: Sign record with valid credentials | Record is timestamped | Signature manifestation displayed'
  );

  // Approval modal
  const [approvingTestId, setApprovingTestId] = useState<string | null>(null);
  const [approvalNotes, setApprovalNotes] = useState('');

  // Execution modal
  const [executingTestCase, setExecutingTestCase] = useState<TestCase | null>(null);
  const [execEnvironment, setExecEnvironment] = useState('Validation Staging v1.0');
  const [systemVersion, setSystemVersion] = useState('v1.0.0-rc2');
  const [currentExecution, setCurrentExecution] = useState<TestExecution | null>(null);
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const [evidenceStep, setEvidenceStep] = useState<number>(1);
  const [stepStatuses, setStepStatuses] = useState<Record<number, 'passed' | 'failed' | 'blocked'>>({});
  const [stepNotes, setStepNotes] = useState<Record<number, string>>({});
  const [selectedExecution, setSelectedExecution] = useState<TestExecution | null>(null);
  const [executionNotes, setExecutionNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const fetchData = () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    Promise.all([testCasesApi.list(projectId), executionsApi.list(projectId)])
      .then(([tcs, execs]) => {
        setTestCases(tcs);
        setExecutions(execs);
      })
      .catch((err) => {
        console.error('Failed to load test data:', err);
        setError(err.response?.data?.detail || 'Failed to load test protocols and executions');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchData();
  }, [projectId]);

  const handleCreateProtocol = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setSubmitting(true);
    setError(null);

    const steps = stepsText
      .split('\n')
      .filter((line) => line.trim())
      .map((line, idx) => {
        const parts = line.split('|').map((s) => s.trim());
        return {
          step_num: idx + 1,
          action: parts[0] || `Action ${idx + 1}`,
          expected_result: parts[1] || 'Expected result met',
          evidence_required: parts[2] || 'Screenshot / system log',
        };
      });

    try {
      await testCasesApi.create(projectId, {
        title,
        test_type: testType,
        objective,
        preconditions,
        steps,
      });
      setShowCreateModal(false);
      setTitle('');
      setObjective('');
      setPreconditions('');
      fetchData();
    } catch (err: any) {
      console.error('Protocol creation failed:', err);
      setError(err.response?.data?.detail || 'Failed to create test protocol');
    } finally {
      setSubmitting(false);
    }
  };

  const handleApproveProtocol = async (testId: string) => {
    if (!projectId) return;
    setSubmitting(true);
    setError(null);

    try {
      await testCasesApi.approve(projectId, testId, approvalNotes || 'QA Protocol Sign-off');
      setApprovingTestId(null);
      setApprovalNotes('');
      fetchData();
    } catch (err: any) {
      console.error('Protocol approval failed:', err);
      setError(err.response?.data?.detail || 'Segregation of duties violation: Author cannot approve protocol.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartExecution = async (tc: TestCase) => {
    if (!projectId) return;
    setSubmitting(true);
    setError(null);

    try {
      const exec = await executionsApi.create(projectId, {
        test_case_id: tc.id,
        execution_environment: execEnvironment,
        system_version_tested: systemVersion,
      });
      setCurrentExecution(exec);
      setExecutingTestCase(tc);
      setStepStatuses({});
      setStepNotes({});
      setExecutionNotes('');
    } catch (err: any) {
      console.error('Execution launch failed:', err);
      setError(err.response?.data?.detail || 'Failed to launch execution. Ensure protocol is approved first.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleResumeExecution = (ex: TestExecution) => {
    const tc = testCases.find((t) => t.id === ex.test_case_id);
    if (!tc) return;
    setCurrentExecution(ex);
    setExecutingTestCase(tc);
    const existingStatuses: Record<number, 'passed' | 'failed' | 'blocked'> = {};
    const existingNotes: Record<number, string> = {};
    if (ex.step_results) {
      ex.step_results.forEach((sr) => {
        const mapped = sr.result === 'pass' ? 'passed' : (sr.result === 'fail' ? 'failed' : (sr.result as any));
        existingStatuses[sr.step_number] = mapped;
        if (sr.actual_result || sr.notes) {
          existingNotes[sr.step_number] = (sr.actual_result || sr.notes)!;
        }
      });
    }
    setStepStatuses(existingStatuses);
    setStepNotes(existingNotes);
    setExecutionNotes(ex.overall_notes || '');
    setSelectedExecution(null);
  };

  const handleRecordStep = async (stepNum: number, result: 'passed' | 'failed' | 'blocked') => {
    if (!projectId || !currentExecution) return;
    try {
      const stepValue = result === 'passed' ? 'pass' : (result === 'failed' ? 'fail' : result);
      const note = stepNotes[stepNum] || `Step ${stepNum} marked as ${result.toUpperCase()}`;
      await executionsApi.recordStep(projectId, currentExecution.id, {
        step_number: stepNum,
        result: stepValue,
        actual_result: note,
        notes: note,
      });
      setStepStatuses((prev) => ({ ...prev, [stepNum]: result }));
    } catch (err: any) {
      console.error('Failed to record step result:', err);
    }
  };

  const handleUploadEvidence = async () => {
    if (!projectId || !currentExecution || !evidenceFile) return;
    setSubmitting(true);
    setError(null);

    try {
      await executionsApi.uploadEvidence(
        projectId,
        currentExecution.id,
        evidenceFile,
        evidenceStep,
        `Evidence for Step ${evidenceStep}`
      );
      setEvidenceFile(null);
      // Refresh current execution
      const updatedExecs = await executionsApi.list(projectId, executingTestCase?.id);
      const found = updatedExecs.find((e) => e.id === currentExecution.id);
      if (found) setCurrentExecution(found);
      fetchData();
    } catch (err: any) {
      console.error('Evidence upload failed:', err);
      setError(err.response?.data?.detail || 'Failed to upload and hash evidence');
    } finally {
      setSubmitting(false);
    }
  };

  const handleCompleteExecution = async (status: 'passed' | 'failed') => {
    if (!projectId || !currentExecution) return;
    setSubmitting(true);
    setError(null);

    // If any step was marked failed or blocked, automatically finalize as failed
    const hasFailOrBlocked = Object.values(stepStatuses).some((s) => s === 'failed' || s === 'blocked');
    const finalStatus = hasFailOrBlocked ? 'failed' : status;

    const finalNotes = executionNotes.trim() || (
      hasFailOrBlocked
        ? `Execution failed: one or more verification steps failed acceptance criteria.`
        : `Final test result signed off as ${finalStatus.toUpperCase()} by tester.`
    );

    try {
      await executionsApi.complete(
        projectId,
        currentExecution.id,
        finalStatus,
        finalNotes
      );
      setCurrentExecution(null);
      setExecutingTestCase(null);
      setExecutionNotes('');
      fetchData();
    } catch (err: any) {
      console.error('Complete execution failed:', err);
      setError(err.response?.data?.detail || 'Failed to complete execution record');
    } finally {
      setSubmitting(false);
    }
  };

  const filteredProtocols = testCases.filter(
    (tc) =>
      tc.test_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      tc.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      tc.test_type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            System Test Protocols & Controlled Executions
          </h1>
          <p className="text-sm text-slate-500">
            Author IQ/OQ/PQ protocols, enforce QA four-eyes approval, execute test runs, and capture SHA-256 hashed evidence artifacts.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={fetchData}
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
            <span>New Protocol</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-center space-x-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Tabs */}
      <div className="flex bg-white p-1 rounded-2xl border border-slate-200 shadow-xs max-w-xs">
        <button
          onClick={() => setActiveTab('protocols')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-xl transition-colors ${
            activeTab === 'protocols'
              ? 'bg-navy-800 text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Protocols ({testCases.length})
        </button>
        <button
          onClick={() => setActiveTab('executions')}
          className={`flex-1 py-1.5 text-xs font-semibold rounded-xl transition-colors ${
            activeTab === 'executions'
              ? 'bg-navy-800 text-white shadow-xs'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Executions ({executions.length})
        </button>
      </div>

      {activeTab === 'protocols' ? (
        /* Test Protocols Table */
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Verification Protocols Baseline
            </h2>
            <div className="w-64">
              <input
                type="text"
                placeholder="Search protocols..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-xl"
              />
            </div>
          </div>

          {loading ? (
            <div className="p-12 text-center text-slate-500">Loading test protocols...</div>
          ) : filteredProtocols.length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <FileCheck className="w-12 h-12 mx-auto text-slate-300 mb-2" />
              <p className="text-sm font-medium text-slate-700">No test protocols found.</p>
              <p className="text-xs text-slate-500 mt-1">
                Click 'New Protocol' to author test steps, preconditions, and acceptance criteria.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                  <tr>
                    <th className="py-3.5 px-6">Test ID</th>
                    <th className="py-3.5 px-6">Protocol Title & Objective</th>
                    <th className="py-3.5 px-6">Type</th>
                    <th className="py-3.5 px-6">Steps</th>
                    <th className="py-3.5 px-6">QA Status</th>
                    <th className="py-3.5 px-6 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredProtocols.map((tc) => (
                    <tr key={tc.id} className="hover:bg-slate-50/80 transition-colors">
                      <td className="py-4 px-6 font-mono font-bold text-xs text-navy-800 align-top">
                        {tc.test_id}
                      </td>
                      <td className="py-4 px-6 align-top max-w-xs">
                        <div className="text-xs font-bold text-slate-900 leading-snug">
                          {tc.title}
                        </div>
                        {tc.objective && (
                          <div className="text-[11px] text-slate-600 mt-1 line-clamp-2">
                            {tc.objective}
                          </div>
                        )}
                      </td>
                      <td className="py-4 px-6 font-mono text-xs uppercase align-top">
                        <span className="bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-semibold text-[10px]">
                          {tc.test_type}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-xs text-slate-700 align-top">
                        {tc.steps?.length || 0} step(s)
                      </td>
                      <td className="py-4 px-6 align-top">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-semibold border ${
                            tc.status === 'approved'
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                              : 'bg-amber-50 text-amber-700 border-amber-200'
                          }`}
                        >
                          {tc.status}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-right align-top space-x-2">
                        {tc.status !== 'approved' ? (
                          <button
                            onClick={() => setApprovingTestId(tc.id)}
                            className="inline-flex items-center space-x-1 px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-xs font-semibold rounded-lg border border-emerald-200 transition-colors"
                          >
                            <Check className="w-3.5 h-3.5" />
                            <span>QA Approve</span>
                          </button>
                        ) : (
                          <button
                            onClick={() => handleStartExecution(tc)}
                            className="inline-flex items-center space-x-1 px-2.5 py-1 bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold rounded-lg shadow-xs transition-colors"
                          >
                            <PlayCircle className="w-3.5 h-3.5" />
                            <span>Execute Run</span>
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
      ) : (
        /* Test Executions History Table */
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Controlled Execution Records
            </h2>
          </div>

          {executions.length === 0 ? (
            <div className="p-12 text-center text-slate-500">
              <Clock className="w-12 h-12 mx-auto text-slate-300 mb-2" />
              <p className="text-sm font-medium text-slate-700">No executions recorded yet.</p>
              <p className="text-xs text-slate-500 mt-1">
                Approve a test protocol and click 'Execute Run' to start a formal test execution.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                  <tr>
                    <th className="py-3.5 px-6">Execution ID</th>
                    <th className="py-3.5 px-6">Environment</th>
                    <th className="py-3.5 px-6">System Tested</th>
                    <th className="py-3.5 px-6">Status</th>
                    <th className="py-3.5 px-6">Findings & Notes</th>
                    <th className="py-3.5 px-6">Evidence Artifacts</th>
                    <th className="py-3.5 px-6">Executed At</th>
                    <th className="py-3.5 px-6 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {executions.map((ex) => (
                    <tr
                      key={ex.id}
                      onClick={() => setSelectedExecution(ex)}
                      className="hover:bg-slate-50/80 transition-colors cursor-pointer"
                    >
                      <td className="py-4 px-6 font-mono font-bold text-xs text-navy-800">
                        {ex.id.slice(0, 8)}...
                      </td>
                      <td className="py-4 px-6 text-xs text-slate-700">
                        {ex.execution_environment || 'Validation Staging'}
                      </td>
                      <td className="py-4 px-6 text-xs font-mono text-slate-600">
                        {ex.system_version_tested || 'v1.0.0'}
                      </td>
                      <td className="py-4 px-6">
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                            ex.status === 'passed'
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                              : ex.status === 'failed'
                              ? 'bg-rose-50 text-rose-700 border-rose-200'
                              : 'bg-amber-50 text-amber-700 border-amber-200'
                          }`}
                        >
                          {ex.status}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-xs max-w-xs">
                        {ex.overall_notes ? (
                          <div className="line-clamp-2 text-slate-800 font-medium" title={ex.overall_notes}>
                            {ex.overall_notes}
                          </div>
                        ) : (
                          <span className="text-slate-400 italic">No notes recorded</span>
                        )}
                      </td>
                      <td className="py-4 px-6 text-xs text-slate-600">
                        {ex.evidence?.length || 0} file(s)
                      </td>
                      <td className="py-4 px-6 text-xs text-slate-500 whitespace-nowrap">
                        {new Date(ex.created_at).toLocaleString()}
                      </td>
                      <td className="py-4 px-6 text-right" onClick={(e) => e.stopPropagation()}>
                        {ex.status === 'in_progress' ? (
                          <button
                            type="button"
                            onClick={() => handleResumeExecution(ex)}
                            className="px-2.5 py-1 text-xs font-semibold text-white bg-navy-800 hover:bg-navy-900 rounded-lg transition-colors inline-flex items-center gap-1 shadow-xs"
                          >
                            <PlayCircle className="w-3.5 h-3.5" />
                            <span>Resume</span>
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setSelectedExecution(ex)}
                            className="px-2.5 py-1 text-xs font-semibold text-navy-800 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors inline-flex items-center gap-1"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            <span>Details</span>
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
      )}

      {/* Protocol Creation Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-xl w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Author New Test Protocol</h3>
            <form onSubmit={handleCreateProtocol} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700">Protocol Title *</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., Electronic Signature Manifestation Verification"
                    className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700">Protocol Type</label>
                  <select
                    value={testType}
                    onChange={(e) => setTestType(e.target.value)}
                    className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                  >
                    <option value="iq">IQ — Installation Qualification</option>
                    <option value="oq">OQ — Operational Qualification</option>
                    <option value="pq">PQ — Performance Qualification</option>
                    <option value="security">Security & Access Control</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Test Objective</label>
                <textarea
                  rows={2}
                  value={objective}
                  onChange={(e) => setObjective(e.target.value)}
                  placeholder="Verify that § 11.50 signature manifestations correctly record printed name, timestamp, and meaning."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">Preconditions</label>
                <input
                  type="text"
                  value={preconditions}
                  onChange={(e) => setPreconditions(e.target.value)}
                  placeholder="System initialized, test users seeded with valid credentials."
                  className="w-full mt-1 px-3 py-2 text-xs border border-slate-200 rounded-xl"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700">
                  Test Steps (Format: Action | Expected Result | Evidence Required)
                </label>
                <textarea
                  rows={4}
                  value={stepsText}
                  onChange={(e) => setStepsText(e.target.value)}
                  className="w-full mt-1 px-3 py-2 text-xs font-mono border border-slate-200 rounded-xl"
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
                  {submitting ? 'Creating...' : 'Create Protocol'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Protocol QA Approval Modal */}
      {approvingTestId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Four-Eyes QA Protocol Sign-Off</h3>
            <p className="text-xs text-slate-600">
              Sign off on this test protocol to baseline it for execution. Authors cannot approve their own protocols under 21 CFR Part 11 requirements.
            </p>
            <textarea
              rows={3}
              value={approvalNotes}
              onChange={(e) => setApprovalNotes(e.target.value)}
              placeholder="Enter QA verification and protocol acceptance notes..."
              className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl focus:ring-2 focus:ring-teal-500"
            />
            <div className="flex justify-end space-x-2">
              <button
                onClick={() => setApprovingTestId(null)}
                className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              <button
                onClick={() => handleApproveProtocol(approvingTestId)}
                disabled={submitting}
                className="px-4 py-2 bg-emerald-600 text-white text-xs font-semibold rounded-xl hover:bg-emerald-700 disabled:opacity-50"
              >
                {submitting ? 'Approving...' : 'Confirm QA Approval'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Live Execution Workbench Modal */}
      {currentExecution && executingTestCase && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 space-y-4 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-slate-200 pb-3">
              <div>
                <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-teal-50 text-teal-800">
                  {executingTestCase.test_id} — Execution Active
                </span>
                <h3 className="text-base font-bold text-slate-900 mt-1">
                  {executingTestCase.title}
                </h3>
              </div>
              <span className="text-xs font-mono text-slate-500">
                Run ID: {currentExecution.id.slice(0, 8)}
              </span>
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Protocol Steps & Verification ({executingTestCase.steps?.length || 0})
                </h4>
                <span className="text-[11px] text-slate-500">
                  Execute each step and record observed criteria
                </span>
              </div>
              <div className="space-y-3">
                {executingTestCase.steps?.map((step, idx) => {
                  const currentStatus = stepStatuses[step.step_num];
                  return (
                    <div
                      key={idx}
                      className={`p-3.5 rounded-xl border transition-all text-xs space-y-2.5 ${
                        currentStatus === 'failed'
                          ? 'bg-rose-50/60 border-rose-200 ring-1 ring-rose-300'
                          : currentStatus === 'passed'
                          ? 'bg-emerald-50/60 border-emerald-200'
                          : currentStatus === 'blocked'
                          ? 'bg-amber-50/60 border-amber-200'
                          : 'bg-slate-50 border-slate-200'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="font-bold text-slate-900 flex items-center gap-1.5">
                            <span className="inline-flex items-center justify-center w-5 h-5 rounded-full bg-slate-200 text-slate-700 text-[11px] font-mono">
                              {step.step_num}
                            </span>
                            <span>{step.action}</span>
                          </div>
                          <div className="text-slate-600 pl-6.5 text-[11px]">
                            <span className="font-semibold text-slate-700">Expected Result: </span>
                            {step.expected_result}
                          </div>
                        </div>

                        {currentStatus && (
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider shrink-0 ${
                              currentStatus === 'passed'
                                ? 'bg-emerald-100 text-emerald-800'
                                : currentStatus === 'failed'
                                ? 'bg-rose-100 text-rose-800'
                                : 'bg-amber-100 text-amber-800'
                            }`}
                          >
                            {currentStatus}
                          </span>
                        )}
                      </div>

                      {/* Observed Result / Notes input */}
                      <div className="space-y-1 pt-1">
                        <label className="text-[10px] font-medium text-slate-500 uppercase tracking-wider">
                          Observed Result / Discrepancy Note
                        </label>
                        <input
                          type="text"
                          placeholder={`Enter observed result for Step ${step.step_num}...`}
                          value={stepNotes[step.step_num] ?? ''}
                          onChange={(e) =>
                            setStepNotes((prev) => ({ ...prev, [step.step_num]: e.target.value }))
                          }
                          className="w-full px-2.5 py-1.5 text-xs bg-white border border-slate-200 rounded-lg focus:outline-none focus:ring-1 focus:ring-navy-600"
                        />
                      </div>

                      {/* Step Result Buttons */}
                      <div className="flex items-center justify-end gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => handleRecordStep(step.step_num, 'passed')}
                          className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors flex items-center gap-1 ${
                            currentStatus === 'passed'
                              ? 'bg-emerald-600 text-white shadow-xs'
                              : 'bg-white border border-emerald-300 text-emerald-700 hover:bg-emerald-50'
                          }`}
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Pass</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRecordStep(step.step_num, 'failed')}
                          className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors flex items-center gap-1 ${
                            currentStatus === 'failed'
                              ? 'bg-rose-600 text-white shadow-xs'
                              : 'bg-white border border-rose-300 text-rose-700 hover:bg-rose-50'
                          }`}
                        >
                          <XCircle className="w-3.5 h-3.5" />
                          <span>Fail</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRecordStep(step.step_num, 'blocked')}
                          className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors flex items-center gap-1 ${
                            currentStatus === 'blocked'
                              ? 'bg-amber-600 text-white shadow-xs'
                              : 'bg-white border border-amber-300 text-amber-700 hover:bg-amber-50'
                          }`}
                        >
                          <AlertTriangle className="w-3.5 h-3.5" />
                          <span>Blocked</span>
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Evidence Upload Section */}
              <div className="p-4 bg-teal-50/50 rounded-xl border border-teal-200 space-y-3">
                <h4 className="text-xs font-bold text-teal-900 uppercase tracking-wider flex items-center space-x-1.5">
                  <Upload className="w-4 h-4 text-teal-700" />
                  <span>Attach SHA-256 Hashed Evidence</span>
                </h4>
                <div className="flex items-center space-x-3">
                  <input
                    type="file"
                    onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
                    className="text-xs text-slate-600 file:mr-2 file:py-1 file:px-2 file:rounded-lg file:border-0 file:text-xs file:bg-teal-700 file:text-white hover:file:bg-teal-800"
                  />
                  <button
                    type="button"
                    onClick={handleUploadEvidence}
                    disabled={!evidenceFile || submitting}
                    className="px-3 py-1 bg-teal-700 text-white text-xs font-semibold rounded-lg hover:bg-teal-800 disabled:opacity-50"
                  >
                    Upload & Hash
                  </button>
                </div>
                {currentExecution.evidence && currentExecution.evidence.length > 0 && (
                  <div className="text-[11px] text-teal-800 font-mono space-y-1 pt-1">
                    {currentExecution.evidence.map((ev) => (
                      <div key={ev.id} className="truncate">
                        ✓ {ev.original_filename} (SHA256: {ev.sha256_hash.slice(0, 16)}...)
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Overall Execution Sign-off Notes */}
              <div className="space-y-1.5 pt-2 border-t border-slate-200">
                <label className="text-xs font-bold text-slate-800 uppercase tracking-wider block">
                  Overall Execution Summary & Sign-off Notes (21 CFR Part 11)
                </label>
                <textarea
                  rows={2}
                  value={executionNotes}
                  onChange={(e) => setExecutionNotes(e.target.value)}
                  placeholder="Enter overall execution conclusion, test findings, or failure rationale..."
                  className="w-full px-3 py-2 text-xs border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-navy-600"
                />
              </div>
            </div>

            <div className="flex justify-between items-center pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => {
                  setCurrentExecution(null);
                  setExecutingTestCase(null);
                }}
                className="px-3 py-2 text-xs text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Close Without Finishing
              </button>
              <div className="flex space-x-2">
                <button
                  type="button"
                  onClick={() => handleCompleteExecution('failed')}
                  disabled={submitting}
                  className="px-4 py-2 bg-rose-600 text-white text-xs font-semibold rounded-xl hover:bg-rose-700 disabled:opacity-50"
                >
                  Record Failed Run
                </button>
                <button
                  type="button"
                  onClick={() => handleCompleteExecution('passed')}
                  disabled={submitting}
                  className="px-4 py-2 bg-emerald-600 text-white text-xs font-semibold rounded-xl hover:bg-emerald-700 disabled:opacity-50"
                >
                  Sign Off as Passed
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Controlled Execution Details Modal */}
      {selectedExecution && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 space-y-4 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-start border-b border-slate-200 pb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                    Execution {selectedExecution.id.slice(0, 8)}...
                  </span>
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold font-mono border ${
                      selectedExecution.status === 'passed'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : selectedExecution.status === 'failed'
                        ? 'bg-rose-50 text-rose-700 border-rose-200'
                        : 'bg-amber-50 text-amber-700 border-amber-200'
                    }`}
                  >
                    {selectedExecution.status}
                  </span>
                </div>
                <h3 className="text-base font-bold text-slate-900 mt-1">
                  {testCases.find((tc) => tc.id === selectedExecution.test_case_id)?.title || 'Controlled Test Execution Record'}
                </h3>
              </div>
              <button
                onClick={() => setSelectedExecution(null)}
                className="text-slate-400 hover:text-slate-600 text-sm font-semibold p-1"
              >
                ✕
              </button>
            </div>

            {/* Metadata Summary */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs">
              <div>
                <span className="text-slate-500 block text-[10px] uppercase font-semibold">Environment</span>
                <span className="font-medium text-slate-800">{selectedExecution.execution_environment || 'Validation Staging'}</span>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px] uppercase font-semibold">System Tested</span>
                <span className="font-mono font-medium text-slate-800">{selectedExecution.system_version_tested || 'v1.0.0'}</span>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px] uppercase font-semibold">Protocol Version</span>
                <span className="font-medium text-slate-800">v{selectedExecution.executed_against_version}.0</span>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px] uppercase font-semibold">Executed At</span>
                <span className="font-medium text-slate-800">{new Date(selectedExecution.created_at).toLocaleDateString()}</span>
              </div>
            </div>

            {/* Overall Notes / Findings Banner */}
            <div className="space-y-1.5 p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-xs">
              <span className="text-[10px] uppercase font-bold text-slate-600 tracking-wider flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-navy-800" />
                <span>Execution Findings & Sign-Off Notes (21 CFR Part 11)</span>
              </span>
              <p className="text-slate-800 font-medium whitespace-pre-wrap leading-relaxed">
                {selectedExecution.overall_notes || 'No overall notes recorded for this execution.'}
              </p>
            </div>

            {/* Step Results Breakdown */}
            {selectedExecution.step_results && selectedExecution.step_results.length > 0 && (
              <div className="space-y-2">
                <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Verification Step Results ({selectedExecution.step_results.length})
                </h4>
                <div className="space-y-2">
                  {selectedExecution.step_results.map((sr) => (
                    <div
                      key={sr.id}
                      className={`p-3 rounded-xl border text-xs space-y-1 ${
                        sr.result === 'fail'
                          ? 'bg-rose-50/70 border-rose-200'
                          : sr.result === 'pass'
                          ? 'bg-emerald-50/70 border-emerald-200'
                          : 'bg-amber-50/70 border-amber-200'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900">Step {sr.step_number}</span>
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                            sr.result === 'fail'
                              ? 'bg-rose-100 text-rose-800'
                              : sr.result === 'pass'
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {sr.result}
                        </span>
                      </div>
                      {(sr.actual_result || sr.notes) && (
                        <div className="text-slate-700 text-[11px] pt-1">
                          <span className="font-semibold text-slate-800">Observed Result: </span>
                          {sr.actual_result || sr.notes}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Evidence Artifacts */}
            {selectedExecution.evidence && selectedExecution.evidence.length > 0 && (
              <div className="space-y-2">
                <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Attached Evidence Artifacts ({selectedExecution.evidence.length})
                </h4>
                <div className="p-3 bg-teal-50/60 rounded-xl border border-teal-200 space-y-1 text-xs">
                  {selectedExecution.evidence.map((ev) => (
                    <div key={ev.id} className="font-mono text-[11px] text-teal-900 truncate">
                      ✓ {ev.original_filename} (SHA256: {ev.sha256_hash})
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex justify-between items-center pt-3 border-t border-slate-200">
              <button
                onClick={() => setSelectedExecution(null)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Close
              </button>
              {selectedExecution.status === 'in_progress' && (
                <button
                  onClick={() => handleResumeExecution(selectedExecution)}
                  className="px-4 py-2 bg-navy-800 text-white text-xs font-semibold rounded-xl hover:bg-navy-900 flex items-center gap-1.5"
                >
                  <PlayCircle className="w-3.5 h-3.5" />
                  <span>Resume & Execute</span>
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
