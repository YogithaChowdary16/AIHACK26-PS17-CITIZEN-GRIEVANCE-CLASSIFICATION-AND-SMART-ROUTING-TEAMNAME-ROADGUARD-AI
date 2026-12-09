import { useEffect, useState } from 'react';
import { MapPin, Navigation, ExternalLink } from 'lucide-react';
import api from '../services/api';

const PRIORITY_COLORS = {
  CRITICAL: 'bg-red-100 text-red-700 border-red-200',
  HIGH: 'bg-rose-100 text-rose-700 border-rose-200',
  MEDIUM: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-emerald-100 text-emerald-700 border-emerald-200',
};

export default function HotspotMap() {
  const [points, setPoints] = useState([]);
  const [dept, setDept] = useState('');
  const [priority, setPriority] = useState('');
  const [selected, setSelected] = useState(null);
  const [mapType, setMapType] = useState('m'); // m = road, k = satellite

  useEffect(() => {
    const params = {};
    if (dept) params.department = dept;
    if (priority) params.priority = priority;
    api.get('/admin/hotspots', { params }).then((res) => {
      setPoints(res.data);
      if (res.data.length > 0 && !selected) {
        setSelected(res.data[0]);
      }
    }).catch(() => {});
  }, [dept, priority]);

  const activeLat = selected?.latitude || 16.5062;
  const activeLon = selected?.longitude || 80.6480;
  const googleMapsEmbedUrl = `https://maps.google.com/maps?q=${activeLat},${activeLon}&t=${mapType}&z=14&output=embed`;
  const googleMapsDirectUrl = `https://www.google.com/maps/search/?api=1&query=${activeLat},${activeLon}`;

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-[#101B33] flex items-center gap-2">
            <MapPin className="w-5 h-5 text-[#3157D5]" /> Google Maps — Live Grievance Locations
          </h2>
          <p className="text-xs text-slate-500">Real Google Maps view with GPS coordinates. Click any complaint to focus &amp; navigate.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select value={mapType} onChange={(e) => setMapType(e.target.value)} className="border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-medium bg-white">
            <option value="m">Road Map</option>
            <option value="k">Satellite View</option>
          </select>
          <select value={dept} onChange={(e) => setDept(e.target.value)} className="border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-medium bg-white">
            <option value="">All Departments</option>
            {['Municipal', 'Water', 'Electricity', 'Health', 'Pollution Control', 'Police', 'Other'].map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
          <select value={priority} onChange={(e) => setPriority(e.target.value)} className="border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-medium bg-white">
            <option value="">All Priorities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 space-y-3">
          <div className="h-[440px] rounded-2xl overflow-hidden border border-slate-200 shadow-inner bg-slate-100">
            <iframe
              title="Google Maps Grievance View"
              src={googleMapsEmbedUrl}
              className="w-full h-full border-0"
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
            />
          </div>
          {selected && (
            <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs">
              <div>
                <span className="font-bold text-[#3157D5]">{selected.complaint_code}</span> • {selected.area}, {selected.district} ({selected.latitude}, {selected.longitude})
              </div>
              <a
                href={googleMapsDirectUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 bg-[#3157D5] hover:bg-[#2546B8] text-white px-3 py-1.5 rounded-lg font-semibold transition"
              >
                <Navigation className="w-3.5 h-3.5" /> Open in Google Maps <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          )}
        </div>

        <div className="border border-slate-200 rounded-2xl p-4 bg-slate-50/50 space-y-2.5 max-h-[500px] overflow-y-auto">
          <div className="text-xs font-bold uppercase text-slate-500">Reported Locations ({points.length})</div>
          {points.map((p) => (
            <button
              key={p.complaint_code}
              type="button"
              onClick={() => setSelected(p)}
              className={`w-full text-left p-3 rounded-xl border text-xs transition ${
                selected?.complaint_code === p.complaint_code
                  ? 'bg-blue-50 border-[#3157D5] shadow-sm'
                  : 'bg-white border-slate-200 hover:border-blue-300'
              }`}
            >
              <div className="flex items-center justify-between font-bold">
                <span className="text-[#3157D5]">{p.complaint_code}</span>
                <span className={`px-2 py-0.5 rounded-full text-[10px] border ${PRIORITY_COLORS[p.priority] || PRIORITY_COLORS.LOW}`}>
                  {p.priority}
                </span>
              </div>
              <div className="text-slate-700 font-medium mt-1">{p.area}, {p.district}</div>
              <div className="text-slate-500 text-[11px] mt-0.5">{p.department} • Urgency {p.urgency_score}/100</div>
            </button>
          ))}
          {points.length === 0 && (
            <p className="text-xs text-slate-400 text-center py-8">No complaints match this filter.</p>
          )}
        </div>
      </div>
    </div>
  );
}
