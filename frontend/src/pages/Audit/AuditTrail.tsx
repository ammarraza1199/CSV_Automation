import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { History, Shield, Filter, Clock, UserCheck } from 'lucide-react';
import { adminApi } from '../../lib/api';
import type { AuditEvent } from '../../types';

export const AuditTrailPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    adminApi
      .getAuditEvents({ project_id: projectId, limit: 100 })
      .then((data) => setEvents(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [projectId]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Electronic Audit Trail
        </h1>
        <p className="text-sm text-slate-500">
          Append-only, immutable record of all lifecycle events under 21 CFR Part 11 & EU Annex 11 requirements.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex justify-between items-center">
          <div className="flex items-center space-x-2">
            <Shield className="w-4 h-4 text-teal-600" />
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Recorded Events ({events.length})
            </h2>
          </div>
          <span className="text-xs text-slate-400 font-mono">Storage: Append-Only DB</span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500">Loading electronic audit records...</div>
        ) : events.length === 0 ? (
          <div className="p-12 text-center">
            <History className="w-12 h-12 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-medium text-slate-700">No audit events recorded for this project yet.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3.5 px-6">Timestamp (UTC)</th>
                  <th className="py-3.5 px-6">Event Type</th>
                  <th className="py-3.5 px-6">Artifact Target</th>
                  <th className="py-3.5 px-6">Details / Description</th>
                  <th className="py-3.5 px-6">IP Address</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono text-xs">
                {events.map((evt) => (
                  <tr key={evt.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 px-6 text-slate-600">
                      {new Date(evt.created_at).toISOString().replace('T', ' ').slice(0, 19)}
                    </td>
                    <td className="py-3 px-6">
                      <span className="px-2 py-0.5 rounded bg-navy-50 text-navy-800 border border-navy-200 font-semibold">
                        {evt.event_type}
                      </span>
                    </td>
                    <td className="py-3 px-6 text-slate-700">
                      {evt.artifact_type && (
                        <span>
                          {evt.artifact_type}: {evt.artifact_id?.slice(0, 8)}
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-6 text-slate-800 font-sans">{evt.description || '—'}</td>
                    <td className="py-3 px-6 text-slate-400">{evt.ip_address || '127.0.0.1'}</td>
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
