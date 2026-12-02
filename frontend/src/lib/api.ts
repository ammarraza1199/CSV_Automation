import axios from 'axios';
import type {
  AuthTokens,
  User,
  Project,
  SourceDocument,
  Requirement,
  WorkflowJob,
  AuditEvent,
  Paginated,
  Risk,
  TestCase,
  TestExecution,
  StepResult,
  Evidence,
  RTMResponse,
  TraceLink,
  Deviation,
  CAPAAction,
  ExportRecord,
  Part11Control,
  Part11Finding,
  Part11Deliverable,
  Part11Assessment,
} from '../types';

const API_BASE = '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('csv_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Only redirect to login if 401 is unauthorized on authenticated routes (not the login endpoint itself)
    const isAuthRoute = error.config?.url?.includes('/auth/login');
    if (error.response?.status === 401 && !isAuthRoute) {
      localStorage.removeItem('csv_token');
      localStorage.removeItem('csv_user');
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// Auth
export const authApi = {
  login: async (email: string, password: string): Promise<AuthTokens> => {
    const res = await apiClient.post<AuthTokens>('/auth/login', { email, password });
    return res.data;
  },
  getMe: async (): Promise<User> => {
    const res = await apiClient.get<User>('/auth/me');
    return res.data;
  },
  logout: async (): Promise<void> => {
    try {
      await apiClient.post('/auth/logout');
    } finally {
      localStorage.removeItem('csv_token');
      localStorage.removeItem('csv_user');
    }
  },
};

// Projects
export const projectsApi = {
  list: async (skip = 0, limit = 50): Promise<Project[]> => {
    const res = await apiClient.get<any>('/projects', { params: { skip, limit } });
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  get: async (id: string): Promise<Project> => {
    const res = await apiClient.get<Project>(`/projects/${id}`);
    return res.data;
  },
  create: async (data: Partial<Project>): Promise<Project> => {
    const res = await apiClient.post<Project>('/projects', data);
    return res.data;
  },
  update: async (id: string, data: Partial<Project>): Promise<Project> => {
    const res = await apiClient.patch<Project>(`/projects/${id}`, data);
    return res.data;
  },
};

// Documents
export const documentsApi = {
  list: async (projectId: string, skip = 0, limit = 50): Promise<SourceDocument[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/documents`, {
      params: { skip, limit },
    });
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  upload: async (
    projectId: string,
    file: File,
    documentType = 'user_requirements_specification'
  ): Promise<SourceDocument> => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);
    const res = await apiClient.post<SourceDocument>(
      `/projects/${projectId}/documents/upload`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
      }
    );
    return res.data;
  },
  get: async (projectId: string, docId: string): Promise<SourceDocument> => {
    const res = await apiClient.get<SourceDocument>(`/projects/${projectId}/documents/${docId}`);
    return res.data;
  },
  extractRequirements: async (
    projectId: string,
    docId: string
  ): Promise<{ job_id: string; status: string; message: string }> => {
    const res = await apiClient.post(`/projects/${projectId}/documents/${docId}/extract-requirements`);
    return res.data;
  },
};

// Requirements
export const requirementsApi = {
  list: async (
    projectId: string,
    params?: { category?: string; status?: string; skip?: number; limit?: number }
  ): Promise<Requirement[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/requirements`, {
      params,
    });
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  create: async (projectId: string, data: Partial<Requirement>): Promise<Requirement> => {
    const res = await apiClient.post<Requirement>(`/projects/${projectId}/requirements`, data);
    return res.data;
  },
  update: async (
    projectId: string,
    reqId: string,
    data: Partial<Requirement> & { change_reason?: string }
  ): Promise<Requirement> => {
    const res = await apiClient.patch<Requirement>(
      `/projects/${projectId}/requirements/${reqId}`,
      data
    );
    return res.data;
  },
  accept: async (
    projectId: string,
    reqId: string,
    review_notes?: string
  ): Promise<Requirement> => {
    const res = await apiClient.post<Requirement>(
      `/projects/${projectId}/requirements/${reqId}/accept`,
      { review_notes }
    );
    return res.data;
  },
  reject: async (
    projectId: string,
    reqId: string,
    review_notes: string
  ): Promise<Requirement> => {
    const res = await apiClient.post<Requirement>(
      `/projects/${projectId}/requirements/${reqId}/reject`,
      { review_notes }
    );
    return res.data;
  },
  getVersions: async (projectId: string, reqId: string) => {
    const res = await apiClient.get(`/projects/${projectId}/requirements/${reqId}/versions`);
    return res.data;
  },
};

// Risks
export const risksApi = {
  list: async (projectId: string): Promise<Risk[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/risks`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  create: async (projectId: string, data: Partial<Risk>): Promise<Risk> => {
    const res = await apiClient.post<Risk>(`/projects/${projectId}/risks`, data);
    return res.data;
  },
  update: async (projectId: string, riskId: string, data: Partial<Risk>): Promise<Risk> => {
    const res = await apiClient.patch<Risk>(`/projects/${projectId}/risks/${riskId}`, data);
    return res.data;
  },
  accept: async (projectId: string, riskId: string, review_notes?: string): Promise<Risk> => {
    const res = await apiClient.post<Risk>(`/projects/${projectId}/risks/${riskId}/accept`, {
      review_notes,
    });
    return res.data;
  },
};

// Test Cases
export const testCasesApi = {
  list: async (projectId: string): Promise<TestCase[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/test-cases`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  create: async (projectId: string, data: Partial<TestCase>): Promise<TestCase> => {
    const res = await apiClient.post<TestCase>(`/projects/${projectId}/test-cases`, data);
    return res.data;
  },
  update: async (projectId: string, testId: string, data: Partial<TestCase>): Promise<TestCase> => {
    const res = await apiClient.patch<TestCase>(`/projects/${projectId}/test-cases/${testId}`, data);
    return res.data;
  },
  approve: async (projectId: string, testId: string, review_notes?: string): Promise<TestCase> => {
    const res = await apiClient.post<TestCase>(`/projects/${projectId}/test-cases/${testId}/approve`, {
      review_notes,
    });
    return res.data;
  },
};

// Executions & Evidence
export const executionsApi = {
  list: async (projectId: string, testCaseId?: string): Promise<TestExecution[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/executions`, {
      params: { test_case_id: testCaseId },
    });
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  create: async (projectId: string, data: Partial<TestExecution>): Promise<TestExecution> => {
    const res = await apiClient.post<TestExecution>(`/projects/${projectId}/executions`, data);
    return res.data;
  },
  recordStep: async (
    projectId: string,
    executionId: string,
    data: { step_number: number; result: string; actual_result?: string; notes?: string }
  ): Promise<StepResult> => {
    const res = await apiClient.post<StepResult>(
      `/projects/${projectId}/executions/${executionId}/steps`,
      data
    );
    return res.data;
  },
  uploadEvidence: async (
    projectId: string,
    executionId: string,
    file: File,
    stepNumber?: number,
    description?: string
  ): Promise<Evidence> => {
    const formData = new FormData();
    formData.append('file', file);
    if (stepNumber !== undefined) formData.append('step_number', stepNumber.toString());
    if (description) formData.append('description', description);
    const res = await apiClient.post<Evidence>(
      `/projects/${projectId}/executions/${executionId}/evidence`,
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return res.data;
  },
  complete: async (
    projectId: string,
    executionId: string,
    status: string,
    notes?: string
  ): Promise<TestExecution> => {
    const res = await apiClient.post<TestExecution>(
      `/projects/${projectId}/executions/${executionId}/complete?final_status=${encodeURIComponent(status)}`,
      { status, final_status: status, overall_notes: notes }
    );
    return res.data;
  },
};

// Traceability
export const traceabilityApi = {
  getRtm: async (projectId: string): Promise<RTMResponse> => {
    const res = await apiClient.get<RTMResponse>(`/projects/${projectId}/traceability/rtm`);
    return res.data;
  },
  createLink: async (projectId: string, data: Partial<TraceLink>): Promise<TraceLink> => {
    const res = await apiClient.post<TraceLink>(`/projects/${projectId}/traceability/links`, data);
    return res.data;
  },
  deleteLink: async (projectId: string, linkId: string): Promise<{ ok: boolean }> => {
    const res = await apiClient.delete(`/projects/${projectId}/traceability/links/${linkId}`);
    return res.data;
  },
};

// Deviations & CAPA
export const deviationsApi = {
  list: async (projectId: string): Promise<Deviation[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/deviations`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  create: async (projectId: string, data: Partial<Deviation>): Promise<Deviation> => {
    const res = await apiClient.post<Deviation>(`/projects/${projectId}/deviations`, data);
    return res.data;
  },
  update: async (projectId: string, devId: string, data: Partial<Deviation>): Promise<Deviation> => {
    const res = await apiClient.patch<Deviation>(`/projects/${projectId}/deviations/${devId}`, data);
    return res.data;
  },
  addCapa: async (projectId: string, devId: string, data: Partial<CAPAAction>): Promise<CAPAAction> => {
    const res = await apiClient.post<CAPAAction>(`/projects/${projectId}/deviations/${devId}/capa`, data);
    return res.data;
  },
  close: async (projectId: string, devId: string, notes?: string): Promise<Deviation> => {
    const res = await apiClient.post<Deviation>(`/projects/${projectId}/deviations/${devId}/close`, {
      notes,
    });
    return res.data;
  },
};

// Exports
export const exportsApi = {
  list: async (projectId: string): Promise<ExportRecord[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/exports`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  generate: async (
    projectId: string,
    data: { export_type: string; format?: string }
  ): Promise<ExportRecord> => {
    const res = await apiClient.post<ExportRecord>(`/projects/${projectId}/exports`, data);
    return res.data;
  },
  downloadUrl: (projectId: string, exportId: string): string => {
    const token = localStorage.getItem('token');
    const query = token ? `?token=${encodeURIComponent(token)}` : '';
    return `${API_BASE}/projects/${projectId}/exports/${exportId}/download${query}`;
  },
  downloadFile: async (projectId: string, exportId: string, filename?: string): Promise<void> => {
    const res = await apiClient.get(`/projects/${projectId}/exports/${exportId}/download`, {
      responseType: 'blob',
    });
    let downloadName = filename;
    const disposition = res.headers['content-disposition'] ? String(res.headers['content-disposition']) : '';
    if (disposition && disposition.includes('filename=')) {
      const match = disposition.match(/filename="?([^";]+)"?/);
      if (match && match[1]) downloadName = match[1];
    }
    const contentType = res.headers['content-type'] ? String(res.headers['content-type']) : 'application/octet-stream';
    const blob = new Blob([res.data], { type: contentType });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = downloadName || `export_${exportId}`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },
};

// Part 11 Compliance Agent
export const part11Api = {
  getControls: async (projectId: string): Promise<Part11Control[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/part11/controls`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  getAssessment: async (projectId: string): Promise<Part11Assessment | null> => {
    try {
      const res = await apiClient.get<Part11Assessment>(`/projects/${projectId}/part11/assessment`);
      return res.data;
    } catch (err: any) {
      if (err.response?.status === 404) return null;
      throw err;
    }
  },
  createAssessment: async (
    projectId: string,
    data: Partial<Part11Assessment>
  ): Promise<Part11Assessment> => {
    const res = await apiClient.post<Part11Assessment>(
      `/projects/${projectId}/part11/assessment`,
      data
    );
    return res.data;
  },
  evaluate: async (projectId: string): Promise<{ status: string; findings_generated: number }> => {
    const res = await apiClient.post(`/projects/${projectId}/part11/evaluate`);
    return res.data;
  },
  getFindings: async (projectId: string): Promise<Part11Finding[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/part11/findings`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  updateFinding: async (
    projectId: string,
    findingId: string,
    data: { reviewer_decision?: string; remediation_status?: string }
  ): Promise<Part11Finding> => {
    const res = await apiClient.patch<Part11Finding>(
      `/projects/${projectId}/part11/findings/${findingId}`,
      data
    );
    return res.data;
  },
  generateDeliverables: async (
    projectId: string
  ): Promise<{ status: string; deliverables_generated: number }> => {
    const res = await apiClient.post(`/projects/${projectId}/part11/deliverables`);
    return res.data;
  },
  getDeliverables: async (projectId: string): Promise<Part11Deliverable[]> => {
    const res = await apiClient.get<any>(`/projects/${projectId}/part11/deliverables`);
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
  approveAssessment: async (
    projectId: string,
    review_notes?: string
  ): Promise<Part11Assessment> => {
    const res = await apiClient.post<Part11Assessment>(
      `/projects/${projectId}/part11/assessment/approve`,
      { review_notes }
    );
    return res.data;
  },
};

// Jobs & Audit
export const adminApi = {
  getJob: async (jobId: string): Promise<WorkflowJob> => {
    const res = await apiClient.get<WorkflowJob>(`/jobs/${jobId}`);
    return res.data;
  },
  getAuditEvents: async (params?: {
    project_id?: string;
    event_type?: string;
    skip?: number;
    limit?: number;
  }): Promise<AuditEvent[]> => {
    const res = await apiClient.get<any>('/audit', { params });
    return Array.isArray(res.data) ? res.data : (res.data?.items ?? []);
  },
};

// ─── Document Intelligence API ───────────────────────────────────────────────

export const documentIntelligenceApi = {
  listStandards: async (category?: string) => {
    const res = await apiClient.get('/regulatory/standards', { params: { category } });
    return res.data;
  },
  getStandardClauses: async (code: string) => {
    const res = await apiClient.get(`/regulatory/standards/${code}/clauses`);
    return res.data;
  },
  listDocTypes: async () => {
    const res = await apiClient.get('/document-types');
    return res.data;
  },
  classify: async (projectId: string, documentId: string) => {
    const res = await apiClient.post(`/projects/${projectId}/documents/${documentId}/classify`);
    return res.data;
  },
  updateClassification: async (projectId: string, documentId: string, data: any) => {
    const res = await apiClient.patch(`/projects/${projectId}/documents/${documentId}/classification`, data);
    return res.data;
  },
  getApplicableStandards: async (projectId: string, documentId: string) => {
    const res = await apiClient.get(`/projects/${projectId}/documents/${documentId}/applicable-standards`);
    return res.data;
  },
  assess: async (projectId: string, documentId: string, standardCodes: string[]) => {
    const res = await apiClient.post(`/projects/${projectId}/documents/${documentId}/assess`, {
      standard_codes: standardCodes,
    });
    return res.data;
  },
  getAssessment: async (projectId: string, documentId: string) => {
    const res = await apiClient.get(`/projects/${projectId}/documents/${documentId}/assessment`);
    return res.data;
  },
  convertToRisk: async (projectId: string, findingId: string, methodology: string = 'fmea') => {
    const res = await apiClient.post(
      `/projects/${projectId}/compliance-findings/${findingId}/convert-to-risk`,
      { methodology }
    );
    return res.data;
  },
  convertToDeviation: async (projectId: string, findingId: string, title?: string, impact?: string) => {
    const res = await apiClient.post(
      `/projects/${projectId}/compliance-findings/${findingId}/convert-to-deviation`,
      { title, impact_assessment: impact }
    );
    return res.data;
  },
};

// ─── Risk Intelligence API ───────────────────────────────────────────────────

export const riskIntelligenceApi = {
  recommendMethodology: async (projectId: string, data: any) => {
    const res = await apiClient.post(`/projects/${projectId}/risks/recommend-methodology`, data);
    return res.data;
  },
  getConsolidatedRegister: async (projectId: string, methodology?: string, status?: string) => {
    const res = await apiClient.get(`/projects/${projectId}/risks/register/consolidated`, {
      params: { methodology, status },
    });
    return res.data;
  },
  addMitigation: async (projectId: string, riskId: string, data: any) => {
    const res = await apiClient.post(`/projects/${projectId}/risks/${riskId}/mitigations`, data);
    return res.data;
  },
  updateMitigation: async (projectId: string, riskId: string, mitigationId: string, data: any) => {
    const res = await apiClient.patch(
      `/projects/${projectId}/risks/${riskId}/mitigations/${mitigationId}`,
      data
    );
    return res.data;
  },
};
