import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  Download,
  FileCheck,
  CheckCircle2,
  Lock,
  RefreshCw,
  AlertCircle,
  FileText,
  FileSpreadsheet,
  Clock,
  Shield,
} from 'lucide-react';
import { exportsApi } from '../../lib/api';
import type { ExportRecord } from '../../types';

interface DeliverableOption {
  type: string;
  name: string;
  defaultFormat: string;
  availableFormats: string[];
  description: string;
}

export const ExportPackagePage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [history, setHistory] = useState<ExportRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState<string | null>(null);
  const [selectedFormats, setSelectedFormats] = useState<Record<string, string>>({
    urs: 'docx',
    fmea: 'xlsx',
    test_protocol: 'docx',
    rtm: 'xlsx',
    audit_trail: 'csv',
    part11_matrix: 'docx',
  });
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const deliverables: DeliverableOption[] = [
    {
      type: 'urs',
      name: 'User Requirements Specification (URS)',
      defaultFormat: 'docx',
      availableFormats: ['docx', 'pdf'],
      description: 'Controlled requirements baseline including categorization, statement, and four-eyes approval status.',
    },
    {
      type: 'fmea',
      name: 'FMEA Risk Assessment & Mitigation',
      defaultFormat: 'xlsx',
      availableFormats: ['xlsx', 'docx'],
      description: 'Quantitative failure mode and effects analysis with Severity, Occurrence, Detectability, and RPN scores.',
    },
    {
      type: 'test_protocol',
      name: 'System Test Protocol (OQ / PQ)',
      defaultFormat: 'docx',
      availableFormats: ['docx'],
      description: 'Executable test protocol featuring detailed test steps, expected results, and QA review metadata.',
    },
    {
      type: 'rtm',
      name: 'Requirements Traceability Matrix (RTM)',
      defaultFormat: 'xlsx',
      availableFormats: ['xlsx'],
      description: 'Full forward and reverse traceability spreadsheet linking URS to Risks, Tests, Executions, and Evidence.',
    },
    {
      type: 'audit_trail',
      name: '21 CFR Part 11 Audit Trail Export',
      defaultFormat: 'csv',
      availableFormats: ['csv'],
      description: 'Immutable regulatory audit trail export with digital actor IDs, IP address, and cryptographic timestamps.',
    },
    {
      type: 'part11_matrix',
      name: '21 CFR Part 11 Compliance Assessment Matrix',
      defaultFormat: 'docx',
      availableFormats: ['docx', 'xlsx'],
      description: 'System evaluation across all 17 controls (§ 11.10 - § 11.300) with verified evidence findings and disposition.',
    },
  ];

  const fetchHistory = () => {
    if (!projectId) return;
    setLoading(true);
    exportsApi
      .list(projectId)
      .then((records) => setHistory(records))
      .catch((err) => console.error('Failed to load export history:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchHistory();
  }, [projectId]);

  const handleGenerate = async (deliverable: DeliverableOption) => {
    if (!projectId) return;
    const format = selectedFormats[deliverable.type] || deliverable.defaultFormat;
    setGenerating(deliverable.type);
    setError(null);
    setSuccessMsg(null);

    try {
      const record = await exportsApi.generate(projectId, {
        export_type: deliverable.type,
        format: format,
      });
      setSuccessMsg(`Successfully generated ${deliverable.name} (${format.toUpperCase()}).`);
      fetchHistory();

      // Trigger direct download
      await exportsApi.downloadFile(projectId, record.id);
    } catch (err: any) {
      console.error('Export generation error:', err);
      setError(err.response?.data?.detail || `Failed to generate ${deliverable.name}`);
    } finally {
      setGenerating(null);
    }
  };

  const formatFileSize = (bytes?: number | null) => {
    if (!bytes) return '—';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Validation Package & Export Center
          </h1>
          <p className="text-sm text-slate-500">
            Generate authentic, digitally traceable CSV deliverables ready for regulatory inspections (FDA 21 CFR Part 11, GAMP 5, EMA Annex 11).
          </p>
        </div>
        <button
          onClick={fetchHistory}
          disabled={loading}
          className="inline-flex items-center space-x-2 px-3 py-2 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-xl shadow-xs transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh History</span>
        </button>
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

      {/* Deliverables Generation Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {deliverables.map((d) => (
          <div
            key={d.type}
            className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs flex flex-col justify-between space-y-4 hover:border-teal-500 transition-colors"
          >
            <div className="space-y-3">
              <div className="flex justify-between items-start">
                <div className="w-10 h-10 rounded-xl bg-navy-50 text-navy-800 flex items-center justify-center">
                  {d.defaultFormat === 'xlsx' ? (
                    <FileSpreadsheet className="w-5 h-5" />
                  ) : (
                    <FileText className="w-5 h-5" />
                  )}
                </div>
                <div className="flex items-center space-x-1.5">
                  {d.availableFormats.map((fmt) => (
                    <button
                      key={fmt}
                      onClick={() =>
                        setSelectedFormats((prev) => ({ ...prev, [d.type]: fmt }))
                      }
                      className={`text-[10px] font-mono px-2 py-0.5 rounded uppercase font-semibold transition-colors ${
                        (selectedFormats[d.type] || d.defaultFormat) === fmt
                          ? 'bg-teal-600 text-white'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                    >
                      {fmt}
                    </button>
                  ))}
                </div>
              </div>
              <h3 className="text-sm font-bold text-slate-900 leading-snug">{d.name}</h3>
              <p className="text-xs text-slate-600 leading-relaxed">{d.description}</p>
            </div>

            <button
              onClick={() => handleGenerate(d)}
              disabled={generating === d.type}
              className="w-full py-2.5 px-4 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-xl flex items-center justify-center space-x-2 transition-colors disabled:opacity-50"
            >
              <Download className={`w-4 h-4 ${generating === d.type ? 'animate-bounce' : ''}`} />
              <span>
                {generating === d.type
                  ? 'Compiling Binary...'
                  : `Generate & Download (${(selectedFormats[d.type] || d.defaultFormat).toUpperCase()})`}
              </span>
            </button>
          </div>
        ))}
      </div>

      {/* Generated Exports History Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider flex items-center space-x-2">
            <Clock className="w-4 h-4 text-slate-500" />
            <span>Project Export Archive</span>
          </h2>
          <span className="text-xs text-slate-500">{history.length} artifact(s) recorded</span>
        </div>

        {history.length === 0 ? (
          <div className="p-10 text-center text-slate-500">
            <FileText className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="text-xs font-medium text-slate-700">No exports generated yet for this project.</p>
            <p className="text-[11px] text-slate-500 mt-1">
              Click any 'Generate & Download' action above to compile authentic validation artifacts.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-6">Artifact Type</th>
                  <th className="py-3 px-6">Format</th>
                  <th className="py-3 px-6">Size</th>
                  <th className="py-3 px-6">Generated At</th>
                  <th className="py-3 px-6">Status</th>
                  <th className="py-3 px-6 text-right">Download</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 px-6 font-mono font-bold text-xs text-navy-800">
                      {record.export_type.toUpperCase()}
                    </td>
                    <td className="py-3 px-6 font-mono text-xs uppercase text-slate-600">
                      {record.format}
                    </td>
                    <td className="py-3 px-6 text-xs text-slate-600">
                      {formatFileSize(record.file_size_bytes)}
                    </td>
                    <td className="py-3 px-6 text-xs text-slate-500">
                      {new Date(record.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-6">
                      <span className="text-[10px] px-2 py-0.5 rounded-full uppercase font-semibold font-mono bg-emerald-50 text-emerald-700 border border-emerald-200">
                        {record.status}
                      </span>
                    </td>
                    <td className="py-3 px-6 text-right">
                      {projectId && (
                        <button
                          type="button"
                          onClick={() => exportsApi.downloadFile(projectId, record.id)}
                          className="inline-flex items-center space-x-1.5 px-3 py-1 bg-slate-100 hover:bg-teal-50 hover:text-teal-700 text-slate-700 text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                        >
                          <Download className="w-3.5 h-3.5" />
                          <span>Download</span>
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

      <div className="p-4 rounded-xl bg-teal-50 border border-teal-200 text-xs text-teal-900 flex items-center space-x-3">
        <Lock className="w-5 h-5 text-teal-600 flex-shrink-0" />
        <span>
          All exported validation packages are securely compiled server-side, version-tagged, and logged in the immutable electronic audit trail.
        </span>
      </div>
    </div>
  );
};
