import React, { useEffect, useState, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Upload,
  FileText,
  Sparkles,
  CheckCircle,
  Clock,
  AlertCircle,
  Copy,
  Check,
  FileSpreadsheet,
  FileCheck,
} from 'lucide-react';
import { documentsApi } from '../../lib/api';
import type { SourceDocument } from '../../types';

export const DocumentLibraryPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [documents, setDocuments] = useState<SourceDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [docType, setDocType] = useState('user_requirements_specification');
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [extractingDocId, setExtractingDocId] = useState<string | null>(null);
  const [extractSuccess, setExtractSuccess] = useState<string | null>(null);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadDocuments = () => {
    if (!projectId) return;
    setLoading(true);
    documentsApi
      .list(projectId)
      .then((data) => setDocuments(data))
      .catch((err) => console.error('Failed to load documents:', err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDocuments();
  }, [projectId]);

  // Auto-poll while any document is in parsing/queued/uploaded status
  useEffect(() => {
    const hasPending = documents.some((d) =>
      ['parsing', 'processing', 'queued', 'uploaded'].includes(d.status)
    );
    if (!hasPending) return;

    const interval = setInterval(() => {
      if (!projectId) return;
      documentsApi
        .list(projectId)
        .then((data) => setDocuments(data))
        .catch((err) => console.error('Failed to poll documents:', err));
    }, 2500);

    return () => clearInterval(interval);
  }, [documents, projectId]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !projectId) return;

    setUploading(true);
    setUploadError(null);
    try {
      await documentsApi.upload(projectId, file, docType);
      if (fileInputRef.current) fileInputRef.current.value = '';
      loadDocuments();
    } catch (err: any) {
      setUploadError(err.response?.data?.detail || 'Failed to upload document');
    } finally {
      setUploading(false);
    }
  };

  const handleExtract = async (docId: string) => {
    if (!projectId) return;
    setExtractingDocId(docId);
    setExtractSuccess(null);
    try {
      const res = await documentsApi.extractRequirements(projectId, docId);
      setExtractSuccess(`Extraction job queued (${res.job_id.slice(0, 8)}). Check Requirements Workbench.`);
      loadDocuments();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to trigger requirements extraction');
    } finally {
      setExtractingDocId(null);
    }
  };

  const copyToClipboard = (hash: string) => {
    navigator.clipboard.writeText(hash);
    setCopiedHash(hash);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Document Intelligence</h1>
          <p className="text-sm text-slate-500">
            Securely upload URS, FRS, or Vendor Specs with cryptographic hash validation & anchor indexing.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <Link
            to={`/projects/${projectId}/requirements`}
            className="px-4 py-2 text-xs font-semibold rounded-xl bg-teal-500 hover:bg-teal-600 text-white shadow-sm flex items-center space-x-1.5 transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Open Requirements Workbench</span>
          </Link>
        </div>
      </div>

      {extractSuccess && (
        <div className="p-4 rounded-xl bg-teal-50 border border-teal-200 text-teal-800 text-sm flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle className="w-5 h-5 text-teal-600" />
            <span>{extractSuccess}</span>
          </div>
          <Link
            to={`/projects/${projectId}/requirements`}
            className="underline font-semibold text-teal-900 text-xs"
          >
            Go to Workbench &rarr;
          </Link>
        </div>
      )}

      {/* Upload Drop Area */}
      <div className="bg-white p-6 rounded-2xl border-2 border-dashed border-slate-300 hover:border-teal-500 transition-colors">
        <div className="max-w-xl mx-auto text-center space-y-4">
          <div className="w-14 h-14 bg-teal-50 text-teal-600 rounded-2xl flex items-center justify-center mx-auto">
            <Upload className="w-7 h-7" />
          </div>
          <div>
            <h3 className="text-base font-semibold text-slate-900">Upload Source Validation Document</h3>
            <p className="text-xs text-slate-500 mt-1">
              Supports .pdf, .docx, .xlsx, and .txt. Documents are parsed and immutable SHA-256 anchors are generated.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="px-3.5 py-2 text-xs border border-slate-300 rounded-xl bg-slate-50 text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <option value="user_requirements_specification">User Requirements Spec (URS)</option>
              <option value="functional_requirements_specification">Functional Spec (FRS)</option>
              <option value="software_design_specification">Software Design Spec (SDS)</option>
              <option value="standard_operating_procedure">Standard Operating Procedure (SOP)</option>
              <option value="vendor_specification">Vendor Product Manual</option>
            </select>

            <label className="cursor-pointer px-5 py-2 bg-navy-800 hover:bg-navy-700 text-white text-xs font-semibold rounded-xl shadow-md transition-colors inline-flex items-center space-x-2">
              <span>{uploading ? 'Processing & Hashing...' : 'Browse Local File'}</span>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.xlsx,.txt"
                onChange={handleFileUpload}
                disabled={uploading}
                className="hidden"
              />
            </label>
          </div>

          {uploadError && (
            <p className="text-xs text-rose-600 font-medium flex items-center justify-center space-x-1">
              <AlertCircle className="w-4 h-4" />
              <span>{uploadError}</span>
            </p>
          )}
        </div>
      </div>

      {/* Document Records Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
            Repository Documents ({documents.length})
          </h2>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="w-12 h-12 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-medium text-slate-700">No documents uploaded yet.</p>
            <p className="text-xs text-slate-500 mt-1">Upload a URS or specification document above to begin parsing.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3.5 px-6">File Name</th>
                  <th className="py-3.5 px-6">Document Type</th>
                  <th className="py-3.5 px-6">SHA-256 Checksum</th>
                  <th className="py-3.5 px-6">Parsing Status</th>
                  <th className="py-3.5 px-6 text-right">AI Extraction</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-4 px-6">
                      <div className="flex items-center space-x-3">
                        {doc.file_extension === 'xlsx' ? (
                          <FileSpreadsheet className="w-5 h-5 text-emerald-600" />
                        ) : (
                          <FileText className="w-5 h-5 text-indigo-600" />
                        )}
                        <div>
                          <span className="font-semibold text-slate-900 block">{doc.original_filename}</span>
                          <span className="text-xs text-slate-500">
                            {(doc.file_size_bytes / 1024).toFixed(1)} KB • {doc.page_count || 1} pages
                          </span>
                        </div>
                      </div>
                    </td>
                    <td className="py-4 px-6 text-slate-600 text-xs font-medium">
                      {doc.document_type.replace(/_/g, ' ')}
                    </td>
                    <td className="py-4 px-6">
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-xs text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                          {doc.sha256_hash.slice(0, 10)}...{doc.sha256_hash.slice(-6)}
                        </span>
                        <button
                          onClick={() => copyToClipboard(doc.sha256_hash)}
                          title="Copy Full SHA-256"
                          className="text-slate-400 hover:text-slate-600"
                        >
                          {copiedHash === doc.sha256_hash ? (
                            <Check className="w-3.5 h-3.5 text-teal-600" />
                          ) : (
                            <Copy className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </div>
                    </td>
                    <td className="py-4 px-6">
                      <div className="flex items-center space-x-1.5">
                        {['parsed', 'processed'].includes(doc.status) ? (
                          <span className="inline-flex items-center text-xs text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full font-medium border border-emerald-200">
                            <CheckCircle className="w-3 h-3 mr-1" />
                            Processed ({doc.extracted_text_length || 0} chars)
                          </span>
                        ) : ['parsing', 'processing', 'queued', 'uploaded'].includes(doc.status) ? (
                          <span className="inline-flex items-center text-xs text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full font-medium border border-amber-200">
                            <Clock className="w-3 h-3 mr-1 animate-spin" />
                            Parsing...
                          </span>
                        ) : (
                          <span className="inline-flex items-center text-xs text-rose-700 bg-rose-50 px-2 py-0.5 rounded-full font-medium border border-rose-200">
                            <AlertCircle className="w-3 h-3 mr-1" />
                            {doc.status}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-4 px-6 text-right">
                      <button
                        onClick={() => handleExtract(doc.id)}
                        disabled={extractingDocId === doc.id || !['parsed', 'processed'].includes(doc.status)}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200 transition-colors disabled:opacity-40"
                      >
                        <Sparkles className="w-3.5 h-3.5 text-teal-600" />
                        <span>{extractingDocId === doc.id ? 'Extracting...' : 'Extract Req AI'}</span>
                      </button>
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
