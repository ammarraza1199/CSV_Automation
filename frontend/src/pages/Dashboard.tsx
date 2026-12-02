import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FolderKanban,
  FileText,
  CheckSquare,
  ShieldCheck,
  AlertTriangle,
  ArrowRight,
  Plus,
  Activity,
  Layers,
} from 'lucide-react';
import { projectsApi } from '../lib/api';
import type { Project } from '../types';

export const DashboardPage: React.FC = () => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    projectsApi
      .list(0, 10)
      .then((data) => setProjects(Array.isArray(data) ? data : []))
      .catch((err) => console.error('Failed to load projects:', err))
      .finally(() => setLoading(false));
  }, []);

  const safeProjects = Array.isArray(projects) ? projects : [];
  const gxpCriticalCount = safeProjects.filter((p) => p.gxp_relevance === 'gxp_critical').length;

  return (
    <div className="space-y-8">
      {/* Welcome & Overview Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Validation Governance Center
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Real-time status of computerized system validation lifecycles and compliance posture.
          </p>
        </div>
        <Link
          to="/projects"
          className="inline-flex items-center space-x-2 px-4 py-2.5 bg-gradient-to-r from-navy-800 to-teal-600 hover:from-navy-700 hover:to-teal-500 text-white rounded-xl shadow-md text-sm font-medium transition-all"
        >
          <Plus className="w-4 h-4" />
          <span>New Validation Project</span>
        </Link>
      </div>

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-navy-50 flex items-center justify-center text-navy-800">
            <FolderKanban className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{loading ? '...' : projects.length}</div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">
              Active Projects
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-rose-50 flex items-center justify-center text-rose-600">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">{loading ? '...' : gxpCriticalCount}</div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">
              GxP Critical Systems
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-teal-50 flex items-center justify-center text-teal-600">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">100%</div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">
              Audit Completeness
            </div>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-xs flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-purple-50 flex items-center justify-center text-purple-600">
            <Activity className="w-6 h-6" />
          </div>
          <div>
            <div className="text-2xl font-bold text-slate-900">AI Powered</div>
            <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">
              Extraction Pipeline
            </div>
          </div>
        </div>
      </div>

      {/* Projects List */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-5 border-b border-slate-200 flex justify-between items-center">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Validation Projects</h2>
            <p className="text-xs text-slate-500">Systems currently under qualification and periodic review</p>
          </div>
          <Link
            to="/projects"
            className="text-sm font-medium text-teal-600 hover:text-teal-700 flex items-center space-x-1"
          >
            <span>View All</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500">Loading validation systems...</div>
        ) : projects.length === 0 ? (
          <div className="p-12 text-center">
            <Layers className="w-12 h-12 mx-auto text-slate-300 mb-3" />
            <p className="text-sm font-medium text-slate-700">No validation projects created yet.</p>
            <p className="text-xs text-slate-500 mt-1 mb-4">
              Get started by creating your first computerized system validation workspace.
            </p>
            <Link
              to="/projects"
              className="inline-flex items-center space-x-2 px-4 py-2 bg-navy-800 hover:bg-navy-700 text-white text-xs font-medium rounded-lg"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create Project</span>
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {projects.map((proj) => (
              <div
                key={proj.id}
                className="p-6 hover:bg-slate-50/80 transition-colors flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center space-x-3">
                    <span className="font-semibold text-slate-900 text-base">{proj.name}</span>
                    <span
                      className={`text-[10px] px-2 py-0.5 rounded-full uppercase tracking-wider font-semibold border ${
                        proj.gxp_relevance === 'gxp_critical'
                          ? 'bg-rose-50 text-rose-700 border-rose-200'
                          : 'bg-slate-100 text-slate-700 border-slate-200'
                      }`}
                    >
                      {proj.gxp_relevance.replace('_', ' ')}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500">
                    Organization: <span className="text-slate-700 font-medium">{proj.organization}</span>{' '}
                    {proj.system_name && `• System: ${proj.system_name}`}
                  </p>
                </div>

                <div className="flex items-center space-x-3 w-full sm:w-auto">
                  <Link
                    to={`/projects/${proj.id}/documents`}
                    className="flex-1 sm:flex-none text-center px-3.5 py-1.5 text-xs font-medium rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 transition-colors"
                  >
                    Documents
                  </Link>
                  <Link
                    to={`/projects/${proj.id}/requirements`}
                    className="flex-1 sm:flex-none text-center px-3.5 py-1.5 text-xs font-medium rounded-lg bg-teal-500 hover:bg-teal-600 text-white transition-colors"
                  >
                    Workbench
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
