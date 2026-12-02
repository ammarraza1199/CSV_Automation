import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, ProtectedRoute } from './lib/auth';
import { AppLayout } from './components/Layout/AppLayout';
import { LoginPage } from './pages/Login';
import { DashboardPage } from './pages/Dashboard';
import { ProjectListPage } from './pages/Projects/ProjectList';
import { DocumentLibraryPage } from './pages/Documents/DocumentLibrary';
import { RequirementsWorkbenchPage } from './pages/Requirements/RequirementsWorkbench';
import { TraceabilityMatrixPage } from './pages/Traceability/TraceabilityMatrix';
import { AuditTrailPage } from './pages/Audit/AuditTrail';
import { ExportPackagePage } from './pages/Export/ExportPackage';
import { RiskAssessmentPage } from './pages/Risks/RiskAssessment';
import { TestCasesPage } from './pages/Tests/TestCases';
import { DeviationsPage } from './pages/Deviations/Deviations';
import { Part11CompliancePage } from './pages/Part11/Part11Compliance';
import { ValidationKanbanPage } from './pages/Kanban/ValidationKanban';
import { AIGovernancePage } from './pages/Governance/AIGovernance';
import { DocumentIntelligencePage } from './pages/DocumentIntelligence/DocumentIntelligence';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          {/* Protected Routes */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <DashboardPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <ProjectListPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/kanban"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <ValidationKanbanPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/documents"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <DocumentLibraryPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/document-intelligence"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <DocumentIntelligencePage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/requirements"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <RequirementsWorkbenchPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/risks"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <RiskAssessmentPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/test-cases"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <TestCasesPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/traceability"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <TraceabilityMatrixPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/deviations"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <DeviationsPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/part11"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <Part11CompliancePage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/ai-governance"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <AIGovernancePage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/audit"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <AuditTrailPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          <Route
            path="/projects/:projectId/export"
            element={
              <ProtectedRoute>
                <AppLayout>
                  <ExportPackagePage />
                </AppLayout>
              </ProtectedRoute>
            }
          />

          {/* Redirect all unmatched to / */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;
