import { useEffect, useState } from 'react';
import api from '../services/api';

export default function OfficerDashboard() {
  const [complaints, setComplaints] = useState([]);
  const [priority, setPriority] = useState('');
  const [status, setStatus] = useState('');
  const [selected, setSelected] = useState(null);
  const [newStatus, setNewStatus] = useState('Processing');
  const [remarks, setRemarks] = useState('');
  const [nowMs, setNowMs] = useState(Date.now());

  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);

  const formatCountdown = (dueAt, slaStatus, compStatus) => {
    if (compStatus === 'Resolved' || slaStatus === 'Met') return 'Resolved';
    if (!dueAt) return slaStatus || 'N/A';
    const diffSec = Math.floor((new Date(dueAt).getTime() - nowMs) / 1000);
    if (diffSec <= 0) return 'SLA Breached';
    const h = Math.floor(diffSec / 3600);
    const m = Math.floor((diffSec % 3600) / 60);
    const s = diffSec % 60;
    return `${h}h ${m}m ${s}s`;
  };

  const load = () => {
    const params = {};
    if (priority) params.priority = priority;
    if (status) params.status = status;
    api.get('/officer/complaints', { params }).then((r) => setComplaints(r.data)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, [priority, status]);

  const handleUpdate = async (e) => {
    e.preventDefault();
    if (!selected) return;
    await api.patch(`/officer/complaints/${selected.complaint_code}/status`, {
      status: newStatus,
      remarks,
    });
    setRemarks('');
    setSelected(null);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Officer Action Queue</h2>
          <p className="text-xs text-slate-500">Sorted by urgency score. View AI explanations, duplicate groups, and SLA status.</p>
        </div>
        <div className="flex gap-2">
          <select value={priority} onChange={(e) => setPriority(e.target.value)} className="border rounded-lg px-3 py-1.5 text-sm">
            <option value="">All Priorities</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="border rounded-lg px-3 py-1.5 text-sm">
            <option value="">All Statuses</option>
            <option value="Pending">Pending</option>
            <option value="Processing">Processing</option>
            <option value="Awaiting Information">Awaiting Information</option>
            <option value="Resolved">Resolved</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-slate-600 text-xs uppercase border-b">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Title & Location</th>
                  <th className="px-4 py-3">Dept</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">SLA (Service Level Agreement)</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {complaints.map((c) => (
                  <tr
                    key={c.complaint_code}
                    onClick={() => {
                      setSelected(c);
                      setNewStatus(c.status === 'Pending' ? 'Processing' : c.status);
                    }}
                    className="hover:bg-blue-50/50 cursor-pointer"
                  >
                    <td className="px-4 py-3 font-semibold text-blue-700">{c.complaint_code}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{c.title}</div>
                      <div className="text-xs text-slate-500">{c.area}, {c.district} • Lang: {c.detected_language}</div>
                    </td>
                    <td className="px-4 py-3 text-xs">{c.assigned_department}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                        c.priority === 'HIGH' ? 'bg-red-100 text-red-700' :
                        c.priority === 'MEDIUM' ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'
                      }`}>
                        {c.priority} ({c.urgency_score})
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <span className={`px-2 py-0.5 rounded-full font-semibold ${
                        c.status === 'Resolved' || c.sla_status === 'Met' ? 'bg-emerald-100 text-emerald-800' :
                        c.sla_status === 'SLA Breached' || c.sla_status === 'Overdue' ? 'bg-red-100 text-red-700' :
                        c.sla_status === 'Due Soon' || c.sla_status === 'At Risk' ? 'bg-amber-100 text-amber-800' :
                        'bg-emerald-50 text-emerald-700'
                      }`}>
                        {formatCountdown(c.sla_due_at, c.sla_status, c.status)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs font-medium">{c.status}</td>
                  </tr>
                ))}
                {complaints.length === 0 && (
                  <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-400">No complaints found.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-5">
          {selected ? (
            <div className="space-y-4">
              <h3 className="text-lg font-bold text-slate-800">{selected.complaint_code}</h3>
              <p className="text-sm text-slate-700">{selected.description}</p>
              <div className="bg-slate-50 p-3 rounded-lg text-xs space-y-1">
                <div><strong>AI Explanation:</strong> {selected.ai_explanation}</div>
                <div><strong>Urgency Reason:</strong> {selected.urgency_reason}</div>
                <div><strong>Duplicate Group:</strong> {selected.duplicate_group_code} ({selected.total_reports} reports)</div>
              </div>
              <form onSubmit={handleUpdate} className="space-y-3 border-t pt-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Update Status</label>
                  <select value={newStatus} onChange={(e) => setNewStatus(e.target.value)} className="w-full border rounded-lg px-3 py-2 text-sm">
                    <option value="Processing">Processing</option>
                    <option value="Awaiting Information">Awaiting Information (Pauses SLA)</option>
                    <option value="Resolved">Resolved</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Officer Remarks</label>
                  <textarea rows={3} value={remarks} onChange={(e) => setRemarks(e.target.value)} required placeholder="Action taken..." className="w-full border rounded-lg px-3 py-2 text-sm" />
                </div>
                <button type="submit" className="w-full bg-blue-700 text-white py-2 rounded-lg text-sm font-medium">
                  Save Status Update
                </button>
              </form>
            </div>
          ) : (
            <p className="text-sm text-slate-400 text-center py-12">Select a complaint from the table to inspect & update.</p>
          )}
        </div>
      </div>
    </div>
  );
}
