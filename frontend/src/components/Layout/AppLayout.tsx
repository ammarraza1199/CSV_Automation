import React, { useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  FileText,
  CheckSquare,
  ShieldAlert,
  GitBranch,
  PlayCircle,
  AlertTriangle,
  History,
  Download,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Shield,
  ShieldCheck,
  Menu,
  X,
  ChevronDown,
  Cpu,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../../lib/auth';

interface AppLayoutProps {
  children: React.ReactNode;
}

export const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const { projectId } = useParams<{ projectId?: string }>();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'administrator':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'auditor':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'qa_reviewer':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
      default:
        return 'bg-blue-100 text-blue-800 border-blue-200';
    }
  };

  const navItems = [
    { label: 'Dashboard', icon: LayoutDashboard, href: '/' },
    { label: 'Projects', icon: FolderKanban, href: '/projects' },
    ...(projectId
      ? [
          { label: 'Validation Kanban', icon: FolderKanban, href: `/projects/${projectId}/kanban` },
          { label: 'Documents', icon: FileText, href: `/projects/${projectId}/documents` },
          { label: 'Document Intelligence', icon: Sparkles, href: `/projects/${projectId}/document-intelligence` },
          { label: 'Requirements', icon: CheckSquare, href: `/projects/${projectId}/requirements` },
          { label: 'Risk Intelligence', icon: ShieldAlert, href: `/projects/${projectId}/risks` },
          { label: 'Test Cases', icon: PlayCircle, href: `/projects/${projectId}/test-cases` },
          { label: 'Traceability Matrix', icon: GitBranch, href: `/projects/${projectId}/traceability` },
          { label: 'Deviations & CAPA', icon: AlertTriangle, href: `/projects/${projectId}/deviations` },
          { label: 'Part 11 Agent', icon: ShieldCheck, href: `/projects/${projectId}/part11` },
          { label: 'EU AI Act Governance', icon: Cpu, href: `/projects/${projectId}/ai-governance` },
          { label: 'Audit Trail', icon: History, href: `/projects/${projectId}/audit` },
          { label: 'Export & Package', icon: Download, href: `/projects/${projectId}/export` },
        ]
      : []),
  ];

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navigation */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex justify-between items-center h-16">
          <div className="flex items-center space-x-4">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="lg:hidden p-2 rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-100"
            >
              {sidebarOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
            <Link to="/" className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-navy-800 to-teal-500 flex items-center justify-center shadow-md">
                <Shield className="h-6 w-6 text-white" />
              </div>
              <div className="flex flex-col">
                <span className="font-extrabold text-lg tracking-tight text-slate-900">
                  GENQUANTAA <span className="text-teal-600 font-semibold text-sm">CSV COPILOT</span>
                </span>
                <span className="text-[10px] uppercase tracking-widest text-slate-400 font-mono">
                  Computerized System Validation
                </span>
              </div>
            </Link>
          </div>

          <div className="flex items-center space-x-4">
            {user && (
              <div className="flex items-center space-x-3">
                <div className="hidden sm:flex flex-col text-right">
                  <span className="text-sm font-semibold text-slate-800">{user.full_name}</span>
                  <span className="text-xs text-slate-500">{user.email}</span>
                </div>
                <span
                  className={`text-xs px-2.5 py-0.5 rounded-full font-medium border uppercase tracking-wider ${getRoleBadge(
                    user.role
                  )}`}
                >
                  {user.role.replace('_', ' ')}
                </span>
                <button
                  onClick={async () => {
                    await logout();
                    navigate('/login');
                  }}
                  title="Sign Out"
                  className="p-2 text-slate-500 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                >
                  <LogOut className="h-5 w-5" />
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Main Body with Sidebar */}
      <div className="flex-1 flex max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 gap-6">
        {/* Sidebar */}
        <aside
          className={`fixed inset-y-0 left-0 z-30 w-64 bg-white border-r border-slate-200 transform transition-transform duration-200 ease-in-out lg:translate-x-0 lg:static lg:block lg:border-none lg:bg-transparent ${
            sidebarOpen ? 'translate-x-0 shadow-xl' : '-translate-x-full lg:translate-x-0'
          }`}
        >
          <div className="h-full pt-16 lg:pt-0 flex flex-col">
            <nav className="space-y-1 py-4">
              {navItems.map((item) => {
                const isActive = location.pathname === item.href;
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    to={item.href}
                    onClick={() => setSidebarOpen(false)}
                    className={`flex items-center px-3 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                      isActive
                        ? 'bg-navy-800 text-white shadow-sm'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                    }`}
                  >
                    <Icon className={`mr-3 h-5 w-5 ${isActive ? 'text-teal-300' : 'text-slate-400'}`} />
                    {item.label}
                  </Link>
                );
              })}
            </nav>

            {projectId && (
              <div className="mt-auto p-4 bg-navy-50 rounded-xl border border-navy-100 text-xs text-navy-900">
                <div className="font-semibold text-navy-800 flex items-center mb-1">
                  <Shield className="w-4 h-4 mr-1 text-teal-600" />
                  GxP Controlled Context
                </div>
                <p className="text-slate-600">
                  All requirements, risk records, and decisions are versioned and audited under 21 CFR Part 11 / EU Annex 11 guidelines.
                </p>
              </div>
            )}
          </div>
        </aside>

        {/* Content Area */}
        <main className="flex-1 min-w-0">{children}</main>
      </div>
    </div>
  );
};
