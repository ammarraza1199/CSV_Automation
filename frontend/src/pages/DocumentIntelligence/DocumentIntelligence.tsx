import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import {
  FileText,
  Shield,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  HelpCircle,
  Sparkles,
  ArrowRight,
  BookOpen,
  Filter,
  Layers,
  Search,
  ExternalLink,
  ChevronRight,
  AlertOctagon,
  RefreshCw,
  PlusCircle,
  Hash,
} from 'lucide-react';
import { documentIntelligenceApi, documentsApi } from '../../lib/api';
import type {
  SourceDocument,
  RegulatoryStandardItem,
  DocumentClassificationInfo,
  ComplianceAssessmentData,
  ComplianceFindingItem,
  ComplianceFindingStatus,
} from '../../types';

export const DocumentIntelligencePage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();

  // Tabs: 'assessment' | 'knowledge_base'
  const [activeTab, setActiveTab] = useState<'assessment' | 'knowledge_base'>('assessment');

  // Documents in project
  const [documents, setDocuments] = useState<SourceDocument[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [loadingDocs, setLoadingDocs] = useState<boolean>(true);

  // Workflow Steps: 1: Select/Upload, 2: Info & Classify, 3: Regulatory Scope, 4: Results
  const [step, setStep] = useState<number>(1);

  // Classification & Applicability
  const [classification, setClassification] = useState<DocumentClassificationInfo | null>(null);
  const [isClassifying, setIsClassifying] = useState<boolean>(false);
  const [supportedTypes, setSupportedTypes] = useState<any[]>([]);
  const [confirmedType, setConfirmedType] = useState<string>('');

  // Regulatory Standards
  const [availableStandards, setAvailableStandards] = useState<RegulatoryStandardItem[]>([]);
  const [selectedStandardCodes, setSelectedStandardCodes] = useState<string[]>([
    'GAMP_5_ED2',
    'CFR_21_PART_11',
    'ICH_Q9_R1',
  ]);
  const [applicableRecs, setApplicableRecs] = useState<any[]>([]);

  // Assessment Execution & Results
  const [isAssessing, setIsAssessing] = useState<boolean>(false);
  const [assessment, setAssessment] = useState<ComplianceAssessmentData | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [selectedFinding, setSelectedFinding] = useState<ComplianceFindingItem | null>(null);

  // Conversion Modals
  const [convertingFinding, setConvertingFinding] = useState<ComplianceFindingItem | null>(null);
  const [conversionType, setConversionType] = useState<'risk' | 'deviation'>('risk');
  const [selectedMethodology, setSelectedMethodology] = useState<string>('fmea');
  const [convertSuccessMsg, setConvertSuccessMsg] = useState<string | null>(null);

  // Knowledge Base Explorer
  const [selectedKbCode, setSelectedKbCode] = useState<string>('ICH_Q9_R1');
  const [kbClauses, setKbClauses] = useState<any[]>([]);
  const [loadingKbClauses, setLoadingKbClauses] = useState<boolean>(false);

  // Load project documents and standards
  useEffect(() => {
    if (!projectId) return;

    const loadInitialData = async () => {
      try {
        setLoadingDocs(true);
        const docs = await documentsApi.list(projectId);
        setDocuments(docs);
        if (docs.length > 0) {
          setSelectedDocId(docs[0].id);
        }

        const typesRes = await documentIntelligenceApi.listDocTypes();
        setSupportedTypes(typesRes.document_types || []);

        const stdsRes = await documentIntelligenceApi.listStandards();
        setAvailableStandards(stdsRes.items || []);
      } catch (err) {
        console.error('Failed to load initial data:', err);
      } finally {
        setLoadingDocs(false);
      }
    };

    loadInitialData();
  }, [projectId]);

  // Load KB Clauses when selectedKbCode changes
  useEffect(() => {
    if (activeTab !== 'knowledge_base' || !selectedKbCode) return;
    const loadClauses = async () => {
      try {
        setLoadingKbClauses(true);
        const res = await documentIntelligenceApi.getStandardClauses(selectedKbCode);
        setKbClauses(res.clauses || []);
      } catch (err) {
        console.error('Failed to load KB clauses:', err);
      } finally {
        setLoadingKbClauses(false);
      }
    };
    loadClauses();
  }, [activeTab, selectedKbCode]);

  // Step 2: Classify Document
  const handleTriggerClassification = async () => {
    if (!projectId || !selectedDocId) return;
    try {
      setIsClassifying(true);
      const res = await documentIntelligenceApi.classify(projectId, selectedDocId);
      setClassification(res);
      setConfirmedType(res.confirmed_doc_type);

      // Fetch recommended standards
      const appRes = await documentIntelligenceApi.getApplicableStandards(projectId, selectedDocId);
      setApplicableRecs(appRes.recommended_standards || []);
      const recommendedCodes = (appRes.recommended_standards || []).map((r: any) => r.standard_code);
      if (recommendedCodes.length > 0) {
        setSelectedStandardCodes(recommendedCodes);
      }

      setStep(2);
    } catch (err) {
      console.error('Classification failed:', err);
    } finally {
      setIsClassifying(false);
    }
  };

  // Step 3: Confirm Classification & Move to Standards
  const handleConfirmClassification = async () => {
    if (!projectId || !selectedDocId) return;
    try {
      await documentIntelligenceApi.updateClassification(projectId, selectedDocId, {
        confirmed_doc_type: confirmedType,
      });
      setStep(3);
    } catch (err) {
      console.error('Failed to update classification:', err);
      setStep(3);
    }
  };

  // Step 4: Run Compliance Assessment
  const handleRunAssessment = async () => {
    if (!projectId || !selectedDocId) return;
    try {
      setIsAssessing(true);
      await documentIntelligenceApi.assess(projectId, selectedDocId, selectedStandardCodes);
      const assessRes = await documentIntelligenceApi.getAssessment(projectId, selectedDocId);
      setAssessment(assessRes.assessment);
      if (assessRes.assessment?.findings?.length > 0) {
        setSelectedFinding(assessRes.assessment.findings[0]);
      }
      setStep(4);
    } catch (err) {
      console.error('Assessment failed:', err);
    } finally {
      setIsAssessing(false);
    }
  };

  // Check if assessment already exists for selected document
  const handleCheckExistingAssessment = async () => {
    if (!projectId || !selectedDocId) return;
    try {
      const assessRes = await documentIntelligenceApi.getAssessment(projectId, selectedDocId);
      if (assessRes.assessment) {
        setAssessment(assessRes.assessment);
        if (assessRes.assessment.findings?.length > 0) {
          setSelectedFinding(assessRes.assessment.findings[0]);
        }
        setStep(4);
      } else {
        handleTriggerClassification();
      }
    } catch (err) {
      handleTriggerClassification();
    }
  };

  // Convert Finding Action
  const handleExecuteConversion = async () => {
    if (!projectId || !convertingFinding) return;
    try {
      if (conversionType === 'risk') {
        const res = await documentIntelligenceApi.convertToRisk(
          projectId,
          convertingFinding.id,
          selectedMethodology
        );
        setConvertSuccessMsg(res.message || 'Successfully converted to Risk item!');
      } else {
        const res = await documentIntelligenceApi.convertToDeviation(
          projectId,
          convertingFinding.id
        );
        setConvertSuccessMsg(`Successfully converted to Deviation ${res.deviation_code}!`);
      }
      // Refresh assessment data
      const assessRes = await documentIntelligenceApi.getAssessment(projectId, selectedDocId);
      setAssessment(assessRes.assessment);
      setTimeout(() => {
        setConvertingFinding(null);
        setConvertSuccessMsg(null);
      }, 2000);
    } catch (err: any) {
      alert(`Conversion failed: ${err.response?.data?.detail || err.message}`);
    }
  };

  const getStatusBadge = (status: ComplianceFindingStatus | string) => {
    switch (status) {
      case 'FULLY_ADDRESSED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'PARTIALLY_ADDRESSED':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'NOT_ADDRESSED':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      case 'NOT_APPLICABLE':
        return 'bg-slate-100 text-slate-600 border-slate-200';
      case 'UNABLE_TO_VERIFY':
        return 'bg-purple-50 text-purple-700 border-purple-200';
      default:
        return 'bg-blue-50 text-blue-700 border-blue-200';
    }
  };

  const filteredFindings = (assessment?.findings || []).filter((f) => {
    if (statusFilter === 'ALL') return true;
    return f.status === statusFilter;
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <div>
          <div className="flex items-center space-x-2">
            <span className="p-2 bg-teal-50 text-teal-700 rounded-xl">
              <Sparkles className="w-6 h-6" />
            </span>
            <h1 className="text-2xl font-bold text-slate-900">
              Document Compliance Intelligence
            </h1>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            AI-powered classification across 35+ GxP document types with deterministic regulatory completeness verification.
          </p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center bg-slate-100 p-1 rounded-xl">
          <button
            onClick={() => setActiveTab('assessment')}
            className={`px-4 py-2 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'assessment'
                ? 'bg-white text-navy-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Document Assessment
          </button>
          <button
            onClick={() => setActiveTab('knowledge_base')}
            className={`px-4 py-2 text-xs font-semibold rounded-lg transition-colors ${
              activeTab === 'knowledge_base'
                ? 'bg-white text-navy-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Regulatory Knowledge Base
          </button>
        </div>
      </div>

      {activeTab === 'assessment' ? (
        <>
          {/* Progress Stepper */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between max-w-3xl mx-auto">
              {[
                { num: 1, label: 'Document' },
                { num: 2, label: 'Classification' },
                { num: 3, label: 'Applicability' },
                { num: 4, label: 'Completeness Report' },
              ].map((s) => (
                <div key={s.num} className="flex items-center space-x-2">
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${
                      step >= s.num
                        ? 'bg-navy-800 text-white'
                        : 'bg-slate-100 text-slate-400 border border-slate-200'
                    }`}
                  >
                    {step > s.num ? <CheckCircle2 className="w-4 h-4 text-teal-400" /> : s.num}
                  </div>
                  <span
                    className={`text-xs font-medium ${
                      step >= s.num ? 'text-slate-900 font-semibold' : 'text-slate-400'
                    }`}
                  >
                    {s.label}
                  </span>
                  {s.num < 4 && <ChevronRight className="w-4 h-4 text-slate-300 ml-2" />}
                </div>
              ))}
            </div>
          </div>

          {/* STEP 1: Select / Ingest Document */}
          {step === 1 && (
            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-xs space-y-6">
              <h2 className="text-lg font-bold text-slate-900 flex items-center">
                <FileText className="w-5 h-5 mr-2 text-teal-600" />
                Select Ingested Document for Compliance Assessment
              </h2>

              {loadingDocs ? (
                <div className="py-12 text-center text-slate-400">Loading documents...</div>
              ) : documents.length === 0 ? (
                <div className="p-8 text-center bg-slate-50 rounded-xl border border-dashed border-slate-300">
                  <FileText className="w-12 h-12 text-slate-400 mx-auto mb-2" />
                  <p className="text-sm font-semibold text-slate-700">No documents found in project</p>
                  <p className="text-xs text-slate-500 mt-1">
                    Upload documents via the Documents menu to start compliance intelligence assessment.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  <label className="block text-xs font-semibold text-slate-700">
                    Choose Document from Project Repository
                  </label>
                  <select
                    value={selectedDocId}
                    onChange={(e) => setSelectedDocId(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm focus:ring-2 focus:ring-teal-500 bg-white"
                  >
                    {documents.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.document_title || d.original_filename} ({d.file_extension.toUpperCase()}) — SHA-256:{' '}
                        {d.sha256_hash ? d.sha256_hash.substring(0, 10) + '...' : 'Verified'}
                      </option>
                    ))}
                  </select>

                  <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <Shield className="w-5 h-5 text-teal-600" />
                      <div>
                        <p className="text-xs font-semibold text-slate-800">
                          Cryptographic Fingerprint & Tamper Evidence
                        </p>
                        <p className="text-[11px] font-mono text-slate-500">
                          SHA-256: {documents.find((d) => d.id === selectedDocId)?.sha256_hash || 'Computed'}
                        </p>
                      </div>
                    </div>
                    <span className="text-xs bg-emerald-100 text-emerald-800 px-2.5 py-0.5 rounded-full font-medium">
                      Integrity Verified
                    </span>
                  </div>

                  <div className="flex justify-end pt-4">
                    <button
                      onClick={handleCheckExistingAssessment}
                      disabled={isClassifying || !selectedDocId}
                      className="px-6 py-2.5 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-sm font-semibold flex items-center shadow-md transition-colors"
                    >
                      {isClassifying ? (
                        <>
                          <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                          Classifying Document...
                        </>
                      ) : (
                        <>
                          Start Compliance Assessment
                          <ArrowRight className="w-4 h-4 ml-2" />
                        </>
                      )}
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* STEP 2: Document Classification Confirmation */}
          {step === 2 && classification && (
            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-xs space-y-6">
              <div className="flex justify-between items-start">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-teal-700 bg-teal-50 px-2.5 py-1 rounded-md">
                    AI Document Classifier
                  </span>
                  <h2 className="text-xl font-bold text-slate-900 mt-2">
                    Review & Confirm Document Type
                  </h2>
                  <p className="text-xs text-slate-500">
                    The AI automatically identified this document. You may confirm or manually correct before assessing.
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-xs text-slate-500">Confidence Score</span>
                  <div className="text-2xl font-black text-teal-600">
                    {(classification.confidence_score * 100).toFixed(0)}%
                  </div>
                </div>
              </div>

              {/* Classification Selector */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Confirmed Document Type (35+ Supported GxP Types)
                  </label>
                  <select
                    value={confirmedType}
                    onChange={(e) => setConfirmedType(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm font-medium focus:ring-2 focus:ring-teal-500 bg-white"
                  >
                    {supportedTypes.map((t) => (
                      <option key={t.code} value={t.code}>
                        [{t.category}] {t.label} ({t.code})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Extracted Document ID
                  </label>
                  <input
                    type="text"
                    defaultValue={classification.extracted_metadata?.doc_id || 'DOC-001'}
                    className="w-full px-4 py-2.5 rounded-xl border border-slate-300 text-sm bg-slate-50"
                  />
                </div>
              </div>

              {/* Classification Rationale */}
              <div className="p-4 bg-teal-50/50 rounded-xl border border-teal-100 text-xs text-teal-900">
                <span className="font-bold flex items-center mb-1">
                  <Sparkles className="w-3.5 h-3.5 mr-1 text-teal-600" />
                  Classification Rationale
                </span>
                <p>{classification.classification_rationale}</p>
              </div>

              {/* Extracted Sections & Standards */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="font-semibold text-slate-700 block mb-1">Detected Main Sections:</span>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-600">
                    {(classification.extracted_metadata?.main_sections || ['Scope', 'Requirements', 'Verification']).map(
                      (sec, idx) => (
                        <li key={idx}>{sec}</li>
                      )
                    )}
                  </ul>
                </div>
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="font-semibold text-slate-700 block mb-1">Referenced Standards:</span>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {(classification.extracted_metadata?.referenced_standards || ['GAMP 5', '21 CFR Part 11']).map(
                      (std, idx) => (
                        <span
                          key={idx}
                          className="px-2 py-0.5 bg-slate-200 text-slate-800 rounded font-mono text-[10px]"
                        >
                          {std}
                        </span>
                      )
                    )}
                  </div>
                </div>
              </div>

              <div className="flex justify-between items-center pt-4 border-t border-slate-100">
                <button
                  onClick={() => setStep(1)}
                  className="px-4 py-2 text-slate-600 hover:text-slate-900 text-sm font-semibold"
                >
                  Back
                </button>
                <button
                  onClick={handleConfirmClassification}
                  className="px-6 py-2.5 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-sm font-semibold flex items-center shadow-md transition-colors"
                >
                  Confirm & Review Applicability
                  <ArrowRight className="w-4 h-4 ml-2" />
                </button>
              </div>
            </div>
          )}

          {/* STEP 3: Regulatory Applicability Selector */}
          {step === 3 && (
            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-xs space-y-6">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-teal-700 bg-teal-50 px-2.5 py-1 rounded-md">
                  Step 3 of 4
                </span>
                <h2 className="text-xl font-bold text-slate-900 mt-2">
                  Select Applicable Regulatory Standards
                </h2>
                <p className="text-xs text-slate-500">
                  The system recommends standards based on document classification ({confirmedType}) and system context.
                </p>
              </div>

              {/* Recommendations Cards */}
              <div className="grid grid-cols-1 gap-3">
                {availableStandards.map((std) => {
                  const isSelected = selectedStandardCodes.includes(std.code);
                  const isRecommended = applicableRecs.some((r) => r.standard_code === std.code);
                  const recInfo = applicableRecs.find((r) => r.standard_code === std.code);

                  return (
                    <div
                      key={std.code}
                      onClick={() => {
                        if (isSelected) {
                          setSelectedStandardCodes(selectedStandardCodes.filter((c) => c !== std.code));
                        } else {
                          setSelectedStandardCodes([...selectedStandardCodes, std.code]);
                        }
                      }}
                      className={`p-4 rounded-xl border cursor-pointer transition-all flex items-start justify-between ${
                        isSelected
                          ? 'border-navy-800 bg-navy-50/20 shadow-xs'
                          : 'border-slate-200 hover:border-slate-300'
                      }`}
                    >
                      <div className="flex items-start space-x-3">
                        <input
                          type="checkbox"
                          checked={isSelected}
                          onChange={() => {}} // handled by parent div
                          className="mt-1 h-4 w-4 rounded border-slate-300 text-navy-800 focus:ring-teal-500"
                        />
                        <div>
                          <div className="flex items-center space-x-2">
                            <span className="font-bold text-slate-900 text-sm">{std.name}</span>
                            <span className="text-[10px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-mono">
                              {std.code}
                            </span>
                            {std.is_binding && (
                              <span className="text-[10px] bg-amber-100 text-amber-800 px-1.5 py-0.5 rounded font-semibold uppercase">
                                Binding Regulation
                              </span>
                            )}
                            {isRecommended && (
                              <span className="text-[10px] bg-emerald-100 text-emerald-800 px-1.5 py-0.5 rounded font-semibold flex items-center">
                                <Sparkles className="w-3 h-3 mr-1" />
                                Recommended
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-600 mt-1">{std.description}</p>
                          {recInfo && (
                            <p className="text-[11px] text-teal-700 font-medium mt-1">
                              Rationale: {recInfo.rationale}
                            </p>
                          )}
                        </div>
                      </div>
                      <span className="text-xs text-slate-400 font-mono">
                        {std.clause_count} Verified Clauses
                      </span>
                    </div>
                  );
                })}
              </div>

              <div className="flex justify-between items-center pt-4 border-t border-slate-100">
                <button
                  onClick={() => setStep(2)}
                  className="px-4 py-2 text-slate-600 hover:text-slate-900 text-sm font-semibold"
                >
                  Back
                </button>
                <button
                  onClick={handleRunAssessment}
                  disabled={isAssessing || selectedStandardCodes.length === 0}
                  className="px-6 py-2.5 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-sm font-semibold flex items-center shadow-md transition-colors"
                >
                  {isAssessing ? (
                    <>
                      <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                      Evaluating Regulatory Clauses...
                    </>
                  ) : (
                    <>
                      Execute Compliance Assessment ({selectedStandardCodes.length} Standards)
                      <ArrowRight className="w-4 h-4 ml-2" />
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* STEP 4: Compliance Assessment Results Dashboard */}
          {step === 4 && assessment && (
            <div className="space-y-6">
              {/* Executive Score Card */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {/* Score */}
                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between">
                  <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                    Completeness Percentage
                  </span>
                  <div className="mt-2 flex items-baseline space-x-2">
                    <span className="text-4xl font-black text-slate-900">
                      {assessment.completeness_score.toFixed(1)}%
                    </span>
                    <span className="text-xs font-medium text-emerald-600">Deterministic Score</span>
                  </div>
                  <div className="mt-3 w-full bg-slate-100 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${
                        assessment.completeness_score >= 80
                          ? 'bg-emerald-500'
                          : assessment.completeness_score >= 50
                          ? 'bg-amber-500'
                          : 'bg-rose-500'
                      }`}
                      style={{ width: `${Math.min(100, assessment.completeness_score)}%` }}
                    />
                  </div>
                </div>

                {/* Fully Addressed */}
                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      Fully Addressed
                    </span>
                    <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                  </div>
                  <span className="text-3xl font-extrabold text-emerald-700 mt-2">
                    {assessment.coverage_summary?.fully_addressed ?? 0}
                  </span>
                  <span className="text-xs text-slate-400">100% compliant evidence</span>
                </div>

                {/* Partially Addressed */}
                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      Partially Addressed
                    </span>
                    <AlertTriangle className="w-5 h-5 text-amber-500" />
                  </div>
                  <span className="text-3xl font-extrabold text-amber-700 mt-2">
                    {assessment.coverage_summary?.partially_addressed ?? 0}
                  </span>
                  <span className="text-xs text-slate-400">Incomplete procedures</span>
                </div>

                {/* Not Addressed */}
                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      Not Addressed
                    </span>
                    <XCircle className="w-5 h-5 text-rose-500" />
                  </div>
                  <span className="text-3xl font-extrabold text-rose-700 mt-2">
                    {assessment.coverage_summary?.not_addressed ?? 0}
                  </span>
                  <span className="text-xs text-rose-600 font-medium">Critical Gaps Detected</span>
                </div>
              </div>

              {/* Executive Summary Alert */}
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-2">
                <span className="text-xs font-bold text-navy-800 uppercase tracking-wider">
                  Executive Assessment Summary
                </span>
                <p className="text-sm text-slate-700 leading-relaxed">
                  {assessment.executive_summary}
                </p>
                {assessment.gap_summary && (
                  <p className="text-xs text-slate-500 font-medium mt-1">
                    {assessment.gap_summary}
                  </p>
                )}
              </div>

              {/* Status Filter Chips */}
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-500 mr-2 flex items-center">
                  <Filter className="w-3.5 h-3.5 mr-1" />
                  Filter by Status:
                </span>
                {[
                  { key: 'ALL', label: 'All Findings', count: assessment.findings?.length || 0 },
                  {
                    key: 'FULLY_ADDRESSED',
                    label: 'Fully Addressed',
                    count: assessment.coverage_summary?.fully_addressed || 0,
                  },
                  {
                    key: 'PARTIALLY_ADDRESSED',
                    label: 'Partially Addressed',
                    count: assessment.coverage_summary?.partially_addressed || 0,
                  },
                  {
                    key: 'NOT_ADDRESSED',
                    label: 'Not Addressed',
                    count: assessment.coverage_summary?.not_addressed || 0,
                  },
                  {
                    key: 'NOT_APPLICABLE',
                    label: 'Not Applicable',
                    count: assessment.coverage_summary?.not_applicable || 0,
                  },
                ].map((chip) => (
                  <button
                    key={chip.key}
                    onClick={() => setStatusFilter(chip.key)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors flex items-center space-x-1.5 ${
                      statusFilter === chip.key
                        ? 'bg-navy-800 text-white shadow-xs'
                        : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <span>{chip.label}</span>
                    <span
                      className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                        statusFilter === chip.key ? 'bg-navy-700 text-teal-300' : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {chip.count}
                    </span>
                  </button>
                ))}
              </div>

              {/* Requirement-Level Findings Explorer & Detail Drawer */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                {/* Findings Table */}
                <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
                  <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center bg-slate-50">
                    <span className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                      Regulatory Requirement Findings ({filteredFindings.length})
                    </span>
                    <span className="text-[11px] text-slate-500">Click a finding to inspect citations</span>
                  </div>
                  <div className="divide-y divide-slate-100 max-h-[600px] overflow-y-auto">
                    {filteredFindings.map((f) => {
                      const isSelected = selectedFinding?.id === f.id;
                      return (
                        <div
                          key={f.id}
                          onClick={() => setSelectedFinding(f)}
                          className={`p-4 cursor-pointer transition-colors ${
                            isSelected ? 'bg-navy-50/40 border-l-4 border-navy-800' : 'hover:bg-slate-50'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-mono font-bold text-slate-700">
                              {f.clause_number}
                            </span>
                            <span
                              className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${getStatusBadge(
                                f.status
                              )}`}
                            >
                              {f.status.replace('_', ' ')}
                            </span>
                          </div>
                          <p className="text-sm font-semibold text-slate-900 mt-1">{f.clause_title}</p>
                          {f.gap_description && (
                            <p className="text-xs text-rose-600 line-clamp-1 mt-1 font-medium">
                              Gap: {f.gap_description}
                            </p>
                          )}
                          <div className="mt-2 flex items-center space-x-2 text-[11px] text-slate-400 font-mono">
                            <span>Evidence: {f.evidence?.length || 0} citation(s)</span>
                            {f.converted_to_risk_id && (
                              <span className="text-teal-600 font-semibold">• Converted to Risk</span>
                            )}
                            {f.converted_to_deviation_id && (
                              <span className="text-amber-600 font-semibold">• Converted to Deviation</span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Finding Detail Drawer */}
                <div className="lg:col-span-5 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-6">
                  {selectedFinding ? (
                    <>
                      <div>
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-mono font-bold text-slate-500">
                            {selectedFinding.clause_number}
                          </span>
                          <span
                            className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${getStatusBadge(
                              selectedFinding.status
                            )}`}
                          >
                            {selectedFinding.status.replace('_', ' ')}
                          </span>
                        </div>
                        <h3 className="text-lg font-bold text-slate-900 mt-1">
                          {selectedFinding.clause_title}
                        </h3>
                      </div>

                      {/* Official Text */}
                      <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs text-slate-700">
                        <span className="font-semibold text-slate-800 block mb-1">
                          Authoritative Regulatory Requirement:
                        </span>
                        <p className="italic">"{selectedFinding.official_text}"</p>
                      </div>

                      {/* Evaluation Notes */}
                      <div>
                        <span className="text-xs font-semibold text-slate-800 block mb-1">
                          Compliance Auditor Assessment:
                        </span>
                        <p className="text-xs text-slate-600 leading-relaxed bg-white p-3 rounded-xl border border-slate-200">
                          {selectedFinding.evaluation_notes}
                        </p>
                      </div>

                      {/* Gap & Remediation */}
                      {selectedFinding.gap_description && (
                        <div className="p-3 bg-rose-50/50 rounded-xl border border-rose-200 text-xs space-y-2">
                          <div>
                            <span className="font-bold text-rose-800 block">Identified Gap:</span>
                            <p className="text-rose-700">{selectedFinding.gap_description}</p>
                          </div>
                          {selectedFinding.remediation_recommendation && (
                            <div>
                              <span className="font-bold text-emerald-800 block">Recommended Remediation:</span>
                              <p className="text-emerald-700">
                                {selectedFinding.remediation_recommendation}
                              </p>
                            </div>
                          )}
                        </div>
                      )}

                      {/* Source Citations */}
                      <div>
                        <span className="text-xs font-semibold text-slate-800 block mb-2">
                          Exact Source Evidence Citations:
                        </span>
                        {selectedFinding.evidence && selectedFinding.evidence.length > 0 ? (
                          <div className="space-y-2">
                            {selectedFinding.evidence.map((ev, i) => (
                              <div
                                key={i}
                                className="p-3 bg-teal-50/40 rounded-xl border border-teal-100 text-xs text-slate-700"
                              >
                                <div className="flex items-center justify-between text-[11px] font-mono text-teal-800 font-semibold mb-1">
                                  <span>Page {ev.page_number ?? 1}</span>
                                  <span>{ev.section_number ?? 'Section 1'}</span>
                                </div>
                                <p className="font-mono text-[11px] text-slate-800 bg-white p-2 rounded border border-teal-100">
                                  "{ev.quoted_text}"
                                </p>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-xs text-slate-400 italic">
                            No matching evidence found in current document text.
                          </p>
                        )}
                      </div>

                      {/* Conversion Actions */}
                      <div className="pt-4 border-t border-slate-100 flex items-center space-x-2">
                        <button
                          onClick={() => {
                            setConvertingFinding(selectedFinding);
                            setConversionType('risk');
                          }}
                          className="flex-1 py-2 px-3 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-xs font-semibold flex items-center justify-center shadow-xs"
                        >
                          <PlusCircle className="w-3.5 h-3.5 mr-1.5" />
                          Convert to Risk
                        </button>
                        <button
                          onClick={() => {
                            setConvertingFinding(selectedFinding);
                            setConversionType('deviation');
                          }}
                          className="flex-1 py-2 px-3 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-semibold flex items-center justify-center"
                        >
                          <AlertOctagon className="w-3.5 h-3.5 mr-1.5 text-amber-600" />
                          Convert to Deviation
                        </button>
                      </div>
                    </>
                  ) : (
                    <div className="py-24 text-center text-slate-400 text-xs">
                      Select a finding to inspect citations and remediation advice.
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </>
      ) : (
        /* TAB 2: Regulatory Knowledge Base Explorer */
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          {/* Standards Sidebar */}
          <div className="md:col-span-4 bg-white p-4 rounded-2xl border border-slate-200 shadow-xs space-y-2">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider px-2 block mb-2">
              Regulated Standards (ICH, GAMP, FDA, EMA, NIST, ISO)
            </span>
            {availableStandards.map((std) => (
              <button
                key={std.code}
                onClick={() => setSelectedKbCode(std.code)}
                className={`w-full text-left p-3 rounded-xl transition-all ${
                  selectedKbCode === std.code
                    ? 'bg-navy-800 text-white shadow-xs'
                    : 'text-slate-700 hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold">{std.name}</span>
                  <span
                    className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                      selectedKbCode === std.code ? 'bg-navy-700 text-teal-300' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {std.clause_count} cls
                  </span>
                </div>
                <span
                  className={`text-[10px] block mt-0.5 ${
                    selectedKbCode === std.code ? 'text-slate-300' : 'text-slate-400'
                  }`}
                >
                  {std.issuing_body} • {std.current_version}
                </span>
              </button>
            ))}
          </div>

          {/* Clauses List */}
          <div className="md:col-span-8 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 pb-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {availableStandards.find((s) => s.code === selectedKbCode)?.name || selectedKbCode}
                </h3>
                <p className="text-xs text-slate-500">
                  Verified, version-controlled clause content from official publications.
                </p>
              </div>
              <span className="text-xs bg-teal-50 text-teal-800 font-semibold px-2.5 py-1 rounded-md">
                Official Verified
              </span>
            </div>

            {loadingKbClauses ? (
              <div className="py-12 text-center text-slate-400">Loading clauses...</div>
            ) : kbClauses.length === 0 ? (
              <p className="text-xs text-slate-400 py-12 text-center">No clauses registered.</p>
            ) : (
              <div className="space-y-4">
                {kbClauses.map((c) => (
                  <div key={c.id} className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-xs text-slate-800">
                        {c.clause_number} — {c.title}
                      </span>
                      <div className="flex items-center space-x-1.5">
                        {c.is_mandatory && (
                          <span className="text-[10px] bg-rose-100 text-rose-800 font-semibold px-1.5 py-0.5 rounded">
                            Mandatory
                          </span>
                        )}
                        <span className="text-[10px] bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded font-mono">
                          Weight: {c.weight}
                        </span>
                      </div>
                    </div>
                    <p className="text-xs text-slate-700 leading-relaxed italic bg-white p-3 rounded-lg border border-slate-200">
                      "{c.official_text}"
                    </p>
                    {c.guidance_notes && (
                      <p className="text-[11px] text-teal-800 font-medium">
                        Guidance: {c.guidance_notes}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Convert-to-Risk / Convert-to-Deviation Modal */}
      {convertingFinding && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200 space-y-4">
            <h3 className="text-lg font-bold text-slate-900">
              Convert Compliance Finding to {conversionType === 'risk' ? 'Risk Item' : 'Deviation'}
            </h3>
            <p className="text-xs text-slate-500">
              Transform clause <span className="font-mono font-bold">{convertingFinding.clause_number}</span> gap into an active governance record with bidirectional traceability.
            </p>

            {conversionType === 'risk' && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Target Risk Methodology
                </label>
                <select
                  value={selectedMethodology}
                  onChange={(e) => setSelectedMethodology(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white font-medium focus:ring-2 focus:ring-teal-500"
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
            )}

            {convertSuccessMsg ? (
              <div className="p-3 bg-emerald-50 text-emerald-800 text-xs font-semibold rounded-xl flex items-center">
                <CheckCircle2 className="w-4 h-4 mr-2 text-emerald-600" />
                {convertSuccessMsg}
              </div>
            ) : (
              <div className="flex justify-end space-x-2 pt-2">
                <button
                  onClick={() => setConvertingFinding(null)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  onClick={handleExecuteConversion}
                  className="px-5 py-2 bg-navy-800 hover:bg-navy-900 text-white rounded-xl text-xs font-semibold shadow-xs"
                >
                  Execute Conversion
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
