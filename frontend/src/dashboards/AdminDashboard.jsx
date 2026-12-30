import { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, CartesianGrid, Legend } from 'recharts';
import api from '../services/api';

const COLORS = ['#dc2626', '#d97706', '#2563eb'];

const DEPT_BADGE = {
  Health: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
  Police: 'bg-red-100 text-red-700 border border-red-200',
  'Pollution Control': 'bg-slate-900 text-white border border-slate-800',
  Water: 'bg-cyan-100 text-cyan-800 border border-cyan-200',
  Electricity: 'bg-amber-100 text-amber-800 border border-amber-200',
  Municipal: 'bg-blue-100 text-blue-800 border border-blue-200',
  Other: 'bg-slate-100 text-slate-700 border border-slate-200',
};

const DEPT_SUBCATEGORIES = {
  Health: ['Hospital medicine shortage', 'Public health hazards', 'Dengue / vector control'],
  Water: ['Water leakage', 'Water shortage', 'Contaminated water'],
  Municipal: ['Garbage collection', 'Drainage problems', 'Streetlights', 'General civic'],
  'Pollution Control': ['Factory smoke pollution', 'Air pollution', 'Water pollution', 'Noise pollution'],
  Electricity: ['Power cuts', 'Electrical hazards', 'Damaged poles and transformers'],
  'Roads & Transport': ['Road damage and potholes', 'Traffic nuisance', 'Broken footpaths'],
  Sanitation: ['Sanitation risks', 'Public toilet maintenance', 'Medical waste'],
};

export default function AdminDashboard({ onlyDuplicates = false }) {
  const [stats, setStats] = useState(null);
  const [evalData, setEvalData] = useState(null);
  const [duplicates, setDuplicates] = useState([]);
  const [allComplaints, setAllComplaints] = useState([]);
  const [deptFilter, setDeptFilter] = useState('');
  const [monthlyData, setMonthlyData] = useState(null);
  const [year, setYear] = useState(new Date().getFullYear());
  const [prioFilter, setPrioFilter] = useState('ALL');
  const [reassignCode, setReassignCode] = useState('');
  const [searchedComplaint, setSearchedComplaint] = useState(null);
  const [corrDept, setCorrDept] = useState('Municipal');
  const [corrSubcat, setCorrSubcat] = useState('Garbage collection');
  const [corrUrgency, setCorrUrgency] = useState('MEDIUM');
  const [corrStatus, setCorrStatus] = useState('Pending');
  const [reassignReason, setReassignReason] = useState('');
  const [saveMsg, setSaveMsg] = useState('');

  const load = () => {
    api.get('/admin/stats').then((r) => setStats(r.data)).catch(() => {});
    api.get('/admin/evaluation').then((r) => setEvalData(r.data)).catch(() => {});
    api.get('/admin/duplicates').then((r) => setDuplicates(r.data)).catch(() => {});
    api.get('/admin/complaints').then((r) => setAllComplaints(r.data)).catch(() => {});
  };

  const handleSeparate = async (complaintCode) => {
    await api.post(`/admin/duplicates/${complaintCode}/separate`);
    load();
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    const params = { year };
    if (prioFilter !== 'ALL') params.priority = prioFilter;
    api.get('/admin/monthly-analytics', { params }).then((r) => setMonthlyData(r.data)).catch(() => {});
  }, [year, prioFilter]);

  const handleSearchComplaint = async (e) => {
    e.preventDefault();
    setSaveMsg('');
    if (!reassignCode.trim()) return;
    try {
      const res = await api.get(`/admin/complaints/${reassignCode.trim()}`);
      const d = res.data;
      setSearchedComplaint(d);
      const dept = DEPT_SUBCATEGORIES[d.assigned_department] ? d.assigned_department : 'Municipal';
      setCorrDept(dept);
      setCorrSubcat(d.predicted_subcategory || DEPT_SUBCATEGORIES[dept][0]);
      setCorrUrgency(d.priority || 'MEDIUM');
      setCorrStatus(d.status || 'Pending');
    } catch {
      setSearchedComplaint({ error: 'Complaint ID not found' });
    }
  };

  const handleSaveCorrection = async (e) => {
    e.preventDefault();
    if (!searchedComplaint?.complaint_code) return;
    setSaveMsg('');
    try {
      await api.post(`/admin/ai-corrections/${searchedComplaint.complaint_code}`, {
        corrected_department: corrDept,
        corrected_subcategory: corrSubcat,
        corrected_urgency: corrUrgency,
        corrected_status: corrStatus,
        correction_reason: reassignReason.trim() || 'Admin manual reassessment',
      });
      setSaveMsg(`Saved corrections for ${searchedComplaint.complaint_code} -> ${corrDept} (${corrUrgency}, ${corrStatus})`);
      load();
    } catch (err) {
      setSaveMsg(`Error: ${err.response?.data?.detail || 'Failed to save changes. Ensure backend is restarted.'}`);
    }
  };

  const handleResetCorrection = () => {
    if (!searchedComplaint?.complaint_code) return;
    const dept = DEPT_SUBCATEGORIES[searchedComplaint.assigned_department] ? searchedComplaint.assigned_department : 'Municipal';
    setCorrDept(dept);
    setCorrSubcat(searchedComplaint.predicted_subcategory || DEPT_SUBCATEGORIES[dept][0]);
    setCorrUrgency(searchedComplaint.priority || 'MEDIUM');
    setCorrStatus(searchedComplaint.status || 'Pending');
    setReassignReason('');
    setSaveMsg('');
  };

  const handleExport = async () => {
    const res = await api.get('/admin/export/csv', { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'smartgrievance_report.csv';
    a.click();
  };

  if (!stats) return <div className="p-8 text-center text-slate-500">Loading Admin Dashboard...</div>;

  if (onlyDuplicates) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="text-xl font-bold text-[#101B33]">Duplicate Complaint Detection</h2>
          <p className="text-xs text-slate-500">Dedicated semantic similarity &amp; location-based duplicate management</p>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 uppercase border-b">
                <tr>
                  <th className="px-3 py-2.5">Master ID</th>
                  <th className="px-3 py-2.5">Problem Description</th>
                  <th className="px-3 py-2.5">Location</th>
                  <th className="px-3 py-2.5">Department</th>
                  <th className="px-3 py-2.5">Total Reports</th>
                  <th className="px-3 py-2.5">Urgency</th>
                  <th className="px-3 py-2.5">Grouped Complaints</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {duplicates.map((g) => (
                  <tr key={g.group_code} className="hover:bg-slate-50/70">
                    <td className="px-3 py-2.5 font-bold text-[#3157D5]">{g.master_complaint_id}</td>
                    <td className="px-3 py-2.5 font-medium text-slate-800">{g.problem_description}</td>
                    <td className="px-3 py-2.5 text-slate-600">{g.location}</td>
                    <td className="px-3 py-2.5"><span className={`px-2 py-0.5 rounded font-semibold ${DEPT_BADGE[g.department] || DEPT_BADGE.Other}`}>{g.department}</span></td>
                    <td className="px-3 py-2.5 font-bold">{g.total_reports}</td>
                    <td className="px-3 py-2.5 font-bold">{g.urgency_level}</td>
                    <td className="px-3 py-2.5 space-y-1">
                      {g.complaints.map((c) => (
                        <div key={c.complaint_code} className="flex items-center gap-1.5">
                          <span className="font-mono">{c.complaint_code}</span>
                          {g.total_reports > 1 && c.complaint_code !== g.master_complaint_id && (
                            <button type="button" onClick={() => handleSeparate(c.complaint_code)} className="text-[#E34D59] hover:underline font-semibold">Separate</button>
                          )}
                        </div>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  const prioData = [
    { name: 'HIGH', value: stats.priority_counts.HIGH },
    { name: 'MEDIUM', value: stats.priority_counts.MEDIUM },
    { name: 'LOW', value: stats.priority_counts.LOW },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-800">Admin Command Center</h2>
          <p className="text-xs text-slate-500">Real-time operational metrics, SLA compliance, and ML evaluation reports.</p>
        </div>
        <button onClick={handleExport} className="bg-slate-800 hover:bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-medium">
          Export CSV Report
        </button>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {[
          { label: 'Total Complaints', val: stats.total_complaints, cardCls: 'border-l-4 border-l-[#3157D5] bg-gradient-to-br from-white to-blue-50/60', valCls: 'text-[#3157D5]' },
          { label: 'High Priority', val: stats.priority_counts.HIGH, cardCls: 'border-l-4 border-l-[#E34D59] bg-gradient-to-br from-white to-rose-50/60', valCls: 'text-[#E34D59]' },
          { label: 'Pending', val: stats.status_counts.Pending, cardCls: 'border-l-4 border-l-[#F2A93B] bg-gradient-to-br from-white to-amber-50/60', valCls: 'text-amber-700' },
          { label: 'Resolved', val: stats.status_counts.Resolved, cardCls: 'border-l-4 border-l-[#16A579] bg-gradient-to-br from-white to-emerald-50/60', valCls: 'text-[#16A579]' },
          { label: 'SLA Compliance', val: `${stats.sla_compliance_pct}%`, cardCls: 'border-l-4 border-l-[#20C9D8] bg-gradient-to-br from-white to-cyan-50/60', valCls: 'text-cyan-700' },
          { label: 'Manual Triage', val: stats.manual_triage_complaints, cardCls: 'border-l-4 border-l-violet-600 bg-gradient-to-br from-white to-violet-50/60', valCls: 'text-violet-700' },
        ].map((k) => (
          <div key={k.label} className={`rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition ${k.cardCls}`}>
            <div className="text-xs font-medium text-slate-500">{k.label}</div>
            <div className={`text-2xl font-extrabold mt-1 ${k.valCls}`}>{k.val}</div>
          </div>
        ))}
      </div>

      {/* Monthly Analytics Graph Section */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">Monthly Grievance Analytics</h3>
            <p className="text-xs text-slate-500">Real-time 12-month report volume &amp; priority breakdown from database</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
              className="border border-slate-300 rounded-xl px-3 py-1.5 text-sm font-medium bg-white"
            >
              {[2027, 2026, 2025, 2024].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
            <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
              {['ALL', 'HIGH', 'MEDIUM', 'LOW'].map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPrioFilter(p)}
                  className={`px-3 py-1 rounded-lg transition ${
                    prioFilter === p ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {p === 'ALL' ? 'All Reports' : p}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'Total Reports', val: monthlyData?.totals?.total ?? 0, cls: 'text-[#101B33] bg-slate-50 border-slate-200' },
            { label: 'High Priority', val: monthlyData?.totals?.HIGH ?? 0, cls: 'text-[#E34D59] bg-rose-50/60 border-rose-200' },
            { label: 'Medium Priority', val: monthlyData?.totals?.MEDIUM ?? 0, cls: 'text-[#F2A93B] bg-amber-50/60 border-amber-200' },
            { label: 'Low Priority', val: monthlyData?.totals?.LOW ?? 0, cls: 'text-[#16A579] bg-emerald-50/60 border-emerald-200' },
          ].map((card) => (
            <div key={card.label} className={`rounded-xl border p-3.5 ${card.cls}`}>
              <div className="text-xs font-medium opacity-80">{card.label} ({year})</div>
              <div className="text-2xl font-extrabold mt-0.5">{card.val}</div>
            </div>
          ))}
        </div>

        {monthlyData && monthlyData.totals.total === 0 ? (
          <div className="h-64 flex flex-col items-center justify-center bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
            <p className="font-medium">No reports recorded for {year} ({prioFilter})</p>
            <p className="text-xs mt-1">New citizen submissions will appear here automatically.</p>
          </div>
        ) : (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyData?.months || []} margin={{ top: 10, right: 16, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="short" tick={{ fontSize: 12, fill: '#475569' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                <Tooltip
                  contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '12px' }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="HIGH" name="High Priority" stackId="a" fill="#E34D59" radius={[0, 0, 0, 0]} />
                <Bar dataKey="MEDIUM" name="Medium Priority" stackId="a" fill="#F2A93B" radius={[0, 0, 0, 0]} />
                <Bar dataKey="LOW" name="Low Priority" stackId="a" fill="#16A579" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* All Complaints Table */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">All Citizen Complaints</h3>
            <p className="text-xs text-slate-500">Complete list of all submitted grievances across all departments</p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              className="border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-medium bg-white"
            >
              <option value="">All Departments</option>
              {Object.keys(DEPT_BADGE).map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
            <span className="text-xs font-semibold px-3 py-1 rounded-full bg-slate-100 text-slate-700">
              {allComplaints.filter((c) => !deptFilter || c.assigned_department === deptFilter).length} Complaints
            </span>
          </div>
        </div>
        <div className="overflow-x-auto max-h-80 overflow-y-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase border-b sticky top-0">
              <tr>
                <th className="px-3 py-2.5">ID</th>
                <th className="px-3 py-2.5">Title</th>
                <th className="px-3 py-2.5">Location</th>
                <th className="px-3 py-2.5">Department</th>
                <th className="px-3 py-2.5">Priority</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Lang</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {allComplaints.filter((c) => !deptFilter || c.assigned_department === deptFilter).map((c) => (
                <tr key={c.complaint_code} className="hover:bg-slate-50/70">
                  <td className="px-3 py-2 font-bold text-[#3157D5]">{c.complaint_code}</td>
                  <td className="px-3 py-2 font-medium text-slate-800 max-w-xs truncate">{c.title}</td>
                  <td className="px-3 py-2 text-slate-600">{c.area}, {c.district}</td>
                  <td className="px-3 py-2">
                    <span className={`px-2 py-0.5 rounded-md font-semibold ${DEPT_BADGE[c.assigned_department] || DEPT_BADGE.Other}`}>
                      {c.assigned_department}
                    </span>
                  </td>
                  <td className="px-3 py-2">
                    <span className={`px-2 py-0.5 rounded-full font-bold ${
                      c.priority === 'CRITICAL' || c.priority === 'HIGH' ? 'bg-red-100 text-[#E34D59]' :
                      c.priority === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-[#16A579]'
                    }`}>
                      {c.priority}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-semibold text-slate-700">{c.status}</td>
                  <td className="px-3 py-2 uppercase text-slate-500">{c.detected_language}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Duplicate Complaint Intelligence Center */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">Duplicate Complaint Detection</h3>
            <p className="text-xs text-slate-500">Same problem + same location + same department reported by multiple citizens</p>
          </div>
          <span className="text-xs font-semibold px-3 py-1 rounded-full bg-indigo-50 text-indigo-700">
            {duplicates.length} Duplicate Clusters
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase border-b">
              <tr>
                <th className="px-3 py-2.5">Master ID</th>
                <th className="px-3 py-2.5">Problem Description</th>
                <th className="px-3 py-2.5">Location</th>
                <th className="px-3 py-2.5">Department</th>
                <th className="px-3 py-2.5">Total Reports</th>
                <th className="px-3 py-2.5">Urgency</th>
                <th className="px-3 py-2.5">Grouped Complaints</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {duplicates.map((g) => (
                <tr key={g.group_code} className="hover:bg-slate-50/70">
                  <td className="px-3 py-2.5 font-bold text-[#3157D5]">{g.master_complaint_id}</td>
                  <td className="px-3 py-2.5 font-medium text-slate-800 max-w-xs truncate">{g.problem_description}</td>
                  <td className="px-3 py-2.5 text-slate-600">{g.location}</td>
                  <td className="px-3 py-2.5">
                    <span className={`px-2 py-0.5 rounded-md font-semibold ${DEPT_BADGE[g.department] || DEPT_BADGE.Other}`}>{g.department}</span>
                  </td>
                  <td className="px-3 py-2.5 font-bold text-slate-800">{g.total_reports}</td>
                  <td className="px-3 py-2.5">
                    <span className={`px-2 py-0.5 rounded-full font-bold ${
                      g.urgency_level === 'CRITICAL' || g.urgency_level === 'HIGH' ? 'bg-red-100 text-[#E34D59]' :
                      g.urgency_level === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-[#16A579]'
                    }`}>
                      {g.urgency_level}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 space-y-1">
                    {g.complaints.map((c) => (
                      <div key={c.complaint_code} className="flex items-center gap-1.5">
                        <span className="font-mono text-[11px] text-slate-700">{c.complaint_code}</span>
                        {g.total_reports > 1 && c.complaint_code !== g.master_complaint_id && (
                          <button type="button" onClick={() => handleSeparate(c.complaint_code)} className="text-[10px] text-[#E34D59] hover:underline font-semibold">
                            Separate
                          </button>
                        )}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
              {duplicates.length === 0 && (
                <tr><td colSpan={7} className="px-3 py-6 text-center text-slate-400">No duplicate clusters found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-700 mb-4">Complaints by Department</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.department_stats}>
                <XAxis dataKey="department" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-700 mb-4">Priority Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={prioData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {prioData.map((_, idx) => <Cell key={idx} fill={COLORS[idx % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Monthly Analytics Graph Section */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">Monthly Grievance Analytics</h3>
            <p className="text-xs text-slate-500">Real-time 12-month report volume &amp; priority breakdown from database</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
              className="border border-slate-300 rounded-xl px-3 py-1.5 text-sm font-medium bg-white"
            >
              {[2027, 2026, 2025, 2024].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
            <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-semibold">
              {['ALL', 'HIGH', 'MEDIUM', 'LOW'].map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPrioFilter(p)}
                  className={`px-3 py-1 rounded-lg transition ${
                    prioFilter === p ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {p === 'ALL' ? 'All Reports' : p}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'Total Reports', val: monthlyData?.totals?.total ?? 0, cls: 'text-[#101B33] bg-slate-50 border-slate-200' },
            { label: 'High Priority', val: monthlyData?.totals?.HIGH ?? 0, cls: 'text-[#E34D59] bg-rose-50/60 border-rose-200' },
            { label: 'Medium Priority', val: monthlyData?.totals?.MEDIUM ?? 0, cls: 'text-[#F2A93B] bg-amber-50/60 border-amber-200' },
            { label: 'Low Priority', val: monthlyData?.totals?.LOW ?? 0, cls: 'text-[#16A579] bg-emerald-50/60 border-emerald-200' },
          ].map((card) => (
            <div key={card.label} className={`rounded-xl border p-3.5 ${card.cls}`}>
              <div className="text-xs font-medium opacity-80">{card.label} ({year})</div>
              <div className="text-2xl font-extrabold mt-0.5">{card.val}</div>
            </div>
          ))}
        </div>

        {monthlyData && monthlyData.totals.total === 0 ? (
          <div className="h-64 flex flex-col items-center justify-center bg-slate-50 rounded-xl border border-dashed border-slate-200 text-slate-400 text-sm">
            <p className="font-medium">No reports recorded for {year} ({prioFilter})</p>
            <p className="text-xs mt-1">New citizen submissions will appear here automatically.</p>
          </div>
        ) : (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyData?.months || []} margin={{ top: 10, right: 16, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="short" tick={{ fontSize: 12, fill: '#475569' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                <Tooltip
                  contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0', fontSize: '12px' }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="HIGH" name="High Priority" stackId="a" fill="#E34D59" radius={[0, 0, 0, 0]} />
                <Bar dataKey="MEDIUM" name="Medium Priority" stackId="a" fill="#F2A93B" radius={[0, 0, 0, 0]} />
                <Bar dataKey="LOW" name="Low Priority" stackId="a" fill="#16A579" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* All Complaints Table */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">All Citizen Complaints</h3>
            <p className="text-xs text-slate-500">Complete list of all submitted grievances across all departments</p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              className="border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-medium bg-white"
            >
              <option value="">All Departments</option>
              {Object.keys(DEPT_BADGE).map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
            <span className="text-xs font-semibold px-3 py-1 rounded-full bg-slate-100 text-slate-700">
              {allComplaints.filter((c) => !deptFilter || c.assigned_department === deptFilter).length} Complaints
            </span>
          </div>
        </div>
        <div className="overflow-x-auto max-h-80 overflow-y-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase border-b sticky top-0">
              <tr>
                <th className="px-3 py-2.5">ID</th>
                <th className="px-3 py-2.5">Title</th>
                <th className="px-3 py-2.5">Location</th>
                <th className="px-3 py-2.5">Department</th>
                <th className="px-3 py-2.5">Priority</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5">Lang</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {allComplaints.filter((c) => !deptFilter || c.assigned_department === deptFilter).map((c) => (
                <tr key={c.complaint_code} className="hover:bg-slate-50/70">
                  <td className="px-3 py-2 font-bold text-[#3157D5]">{c.complaint_code}</td>
                  <td className="px-3 py-2 font-medium text-slate-800 max-w-xs truncate">{c.title}</td>
                  <td className="px-3 py-2 text-slate-600">{c.area}, {c.district}</td>
                  <td className="px-3 py-2">
                    <span className={`px-2 py-0.5 rounded-md font-semibold ${DEPT_BADGE[c.assigned_department] || DEPT_BADGE.Other}`}>
                      {c.assigned_department}
                    </span>
                  </td>
                  <td className="px-3 py-2">
                    <span className={`px-2 py-0.5 rounded-full font-bold ${
                      c.priority === 'CRITICAL' || c.priority === 'HIGH' ? 'bg-red-100 text-[#E34D59]' :
                      c.priority === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-[#16A579]'
                    }`}>
                      {c.priority}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-semibold text-slate-700">{c.status}</td>
                  <td className="px-3 py-2 uppercase text-slate-500">{c.detected_language}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Duplicate Complaint Intelligence Center */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-lg font-bold text-[#101B33]">Duplicate Complaint Detection</h3>
            <p className="text-xs text-slate-500">Same problem + same location + same department reported by multiple citizens</p>
          </div>
          <span className="text-xs font-semibold px-3 py-1 rounded-full bg-indigo-50 text-indigo-700">
            {duplicates.length} Duplicate Clusters
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase border-b">
              <tr>
                <th className="px-3 py-2.5">Master ID</th>
                <th className="px-3 py-2.5">Problem Description</th>
                <th className="px-3 py-2.5">Location</th>
                <th className="px-3 py-2.5">Department</th>
                <th className="px-3 py-2.5">Total Reports</th>
                <th className="px-3 py-2.5">Urgency</th>
                <th className="px-3 py-2.5">Grouped Complaints</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {duplicates.map((g) => (
                <tr key={g.group_code} className="hover:bg-slate-50/70">
                  <td className="px-3 py-2.5 font-bold text-[#3157D5]">{g.master_complaint_id}</td>
                  <td className="px-3 py-2.5 font-medium text-slate-800 max-w-xs truncate">{g.problem_description}</td>
                  <td className="px-3 py-2.5 text-slate-600">{g.location}</td>
                  <td className="px-3 py-2.5">
                    <span className={`px-2 py-0.5 rounded-md font-semibold ${DEPT_BADGE[g.department] || DEPT_BADGE.Other}`}>{g.department}</span>
                  </td>
                  <td className="px-3 py-2.5 font-bold text-slate-800">{g.total_reports}</td>
                  <td className="px-3 py-2.5">
                    <span className={`px-2 py-0.5 rounded-full font-bold ${
                      g.urgency_level === 'CRITICAL' || g.urgency_level === 'HIGH' ? 'bg-red-100 text-[#E34D59]' :
                      g.urgency_level === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-[#16A579]'
                    }`}>
                      {g.urgency_level}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 space-y-1">
                    {g.complaints.map((c) => (
                      <div key={c.complaint_code} className="flex items-center gap-1.5">
                        <span className="font-mono text-[11px] text-slate-700">{c.complaint_code}</span>
                        {g.total_reports > 1 && c.complaint_code !== g.master_complaint_id && (
                          <button type="button" onClick={() => handleSeparate(c.complaint_code)} className="text-[10px] text-[#E34D59] hover:underline font-semibold">
                            Separate
                          </button>
                        )}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
              {duplicates.length === 0 && (
                <tr><td colSpan={7} className="px-3 py-6 text-center text-slate-400">No duplicate clusters found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h3 className="text-base font-bold text-[#101B33]">Manual Complaint Reassessment (AI Prediction Review &amp; Correction)</h3>
          <form onSubmit={handleSearchComplaint} className="flex gap-2">
            <input value={reassignCode} onChange={(e) => setReassignCode(e.target.value)} placeholder="Search Complaint ID (e.g. GRV-0001)" className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm" required />
            <button type="submit" className="bg-[#101B33] text-white px-4 py-2 rounded-xl text-sm font-medium">Search</button>
          </form>

          {searchedComplaint?.error && <p className="text-xs text-[#E34D59]">{searchedComplaint.error}</p>}
          {saveMsg && <p className="text-xs text-[#16A579] bg-emerald-50 border border-emerald-200 px-3 py-2 rounded-xl font-medium">{saveMsg}</p>}

          {searchedComplaint?.complaint_code && (
            <form onSubmit={handleSaveCorrection} className="space-y-4 border-t pt-4">
              <div className="text-xs bg-slate-50 p-3 rounded-xl border border-slate-200">
                <div className="font-bold text-slate-800">{searchedComplaint.complaint_code}: {searchedComplaint.title}</div>
                <p className="text-slate-600 mt-1">{searchedComplaint.description}</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="bg-slate-50 p-3.5 rounded-xl border border-slate-200 space-y-2">
                  <div className="font-bold uppercase text-slate-500">Original AI Prediction</div>
                  <div>Department: <strong>{searchedComplaint.predicted_department}</strong></div>
                  <div>Subcategory: <strong>{searchedComplaint.predicted_subcategory}</strong></div>
                  <div>Urgency: <strong>{searchedComplaint.priority}</strong></div>
                  <div>Status: <strong>{searchedComplaint.status}</strong></div>
                  <div>Confidence: <strong>{(searchedComplaint.confidence * 100).toFixed(1)}%</strong></div>
                </div>

                <div className="bg-blue-50/40 p-3.5 rounded-xl border border-blue-200 space-y-2.5">
                  <div className="font-bold uppercase text-[#3157D5]">Admin Corrected Details</div>
                  <select value={corrDept} onChange={(e) => { setCorrDept(e.target.value); setCorrSubcat(DEPT_SUBCATEGORIES[e.target.value][0]); }} className="w-full border rounded-lg px-2.5 py-1.5 bg-white">
                    {Object.keys(DEPT_SUBCATEGORIES).map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                  <select value={corrSubcat} onChange={(e) => setCorrSubcat(e.target.value)} className="w-full border rounded-lg px-2.5 py-1.5 bg-white">
                    {(DEPT_SUBCATEGORIES[corrDept] || []).map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                  <div className="grid grid-cols-2 gap-2">
                    <select value={corrUrgency} onChange={(e) => setCorrUrgency(e.target.value)} className="border rounded-lg px-2.5 py-1.5 bg-white">
                      {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((u) => <option key={u} value={u}>{u}</option>)}
                    </select>
                    <select value={corrStatus} onChange={(e) => setCorrStatus(e.target.value)} className="border rounded-lg px-2.5 py-1.5 bg-white">
                      {['Pending', 'In Progress', 'Resolved', 'Rejected'].map((st) => <option key={st} value={st}>{st}</option>)}
                    </select>
                  </div>
                </div>
              </div>

              <input value={reassignReason} onChange={(e) => setReassignReason(e.target.value)} placeholder="Correction reason (optional)..." className="w-full border rounded-xl px-3 py-2 text-xs" />
              <div className="flex gap-2">
                <button type="submit" className="bg-[#3157D5] hover:bg-[#2546B8] text-white px-4 py-2 rounded-xl text-xs font-semibold">Save Changes</button>
                <button type="button" onClick={handleResetCorrection} className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold">Reset Changes</button>
              </div>
            </form>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-700 mb-3">ML Model & Duplicate Evaluation (Actual Measured Metrics)</h3>
          {evalData?.classification ? (
            <div className="text-xs space-y-2">
              <div className="text-amber-700 bg-amber-50 px-2.5 py-1 rounded">
                Dataset: {evalData.classification.data_source} (is_synthetic={String(evalData.classification.is_synthetic)})
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>Selected Model: <strong>{evalData.classification.selected_model}</strong></div>
                <div>Test Accuracy: <strong>{(evalData.classification.test_metrics.accuracy * 100).toFixed(2)}%</strong></div>
                <div>Test Macro-F1: <strong>{(evalData.classification.test_metrics.macro_f1 * 100).toFixed(2)}%</strong></div>
                <div>Lang Detection Acc: <strong>{(evalData.classification.language_detection_metrics.accuracy * 100).toFixed(2)}%</strong></div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Run evaluation script to populate metrics.</p>
          )}
        </div>
      </div>
    </div>
  );
}
