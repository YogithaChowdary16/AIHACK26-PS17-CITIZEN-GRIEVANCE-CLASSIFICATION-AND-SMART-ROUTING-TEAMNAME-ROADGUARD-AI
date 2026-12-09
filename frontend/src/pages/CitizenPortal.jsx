import { useState, useEffect } from 'react';
import { FileText, MapPin, CheckCircle2, ArrowRight, ArrowLeft, Search, Sparkles, Upload, Mic, Volume2 } from 'lucide-react';
import api from '../services/api';

const DISTRICTS = {
  Vijayawada: ['Benz Circle', 'Patamata', 'Governorpet', 'Labbipet', 'Moghalrajpuram', 'Auto Nagar', 'Bhavanipuram', 'Kanuru', 'Poranki', 'Gollapudi'],
  Visakhapatnam: ['MVP Colony', 'Gajuwaka', 'Madhurawada', 'Dwaraka Nagar', 'Seethammadhara', 'Rushikonda', 'NAD Junction', 'Pendurthi', 'Anakapalle'],
  Guntur: ['Brodipet', 'Arundelpet', 'Lakshmipuram', 'Pattabhipuram', 'Kothapet', 'Nallapadu', 'Gorantla', 'Mangalagiri'],
  Tirupati: ['Korlagunta', 'Tiruchanur', 'MR Palli', 'Renigunta', 'Alipiri', 'Balaji Colony', 'KT Road', 'Chandragiri'],
  Hyderabad: ['Madhapur', 'Kukatpally', 'Dilsukhnagar', 'Ameerpet', 'Banjara Hills', 'Jubilee Hills', 'Gachibowli', 'Secunderabad', 'LB Nagar', 'Miyapur'],
  Rajahmundry: ['Danavaipeta', 'Tilak Road', 'Morampudi', 'Diwancheruvu', 'Kambala Cheruvu', 'Lalacheruvu'],
  Kakinada: ['Sarpavaram', 'Bhanugudi Junction', 'Jagannaickpur', 'Vakalapudi', 'Ramanayyapeta'],
  Nellore: ['Magunta Layout', 'Vedayapalem', 'Dargamitta', 'Stonehousepet', 'Muthukur Road'],
  Kurnool: ['Nandyal Road', 'Budhawarpet', 'C Camp', 'Kallur', 'Orvakal'],
  Warangal: ['Hanamkonda', 'Kazipet', 'Subedari', 'Nakkalagutta', 'Hunter Road'],
};

const DISTRICT_TE = {
  Vijayawada: 'విజయవాడ',
  Visakhapatnam: 'విశాఖపట్నం',
  Guntur: 'గుంటూరు',
  Tirupati: 'తిరుపతి',
  Hyderabad: 'హైదరాబాద్',
  Rajahmundry: 'రాజమండ్రి',
  Kakinada: 'కాకినాడ',
  Nellore: 'నెల్లూరు',
  Kurnool: 'కర్నూలు',
  Warangal: 'వరంగల్',
};

const PRIO_BADGE = {
  HIGH: 'bg-red-100 text-red-700 border-red-200',
  MEDIUM: 'bg-amber-100 text-amber-700 border-amber-200',
  LOW: 'bg-blue-100 text-blue-700 border-blue-200',
};

const STAGES = [
  { id: 1, label: 'Grievance Details / ఫిర్యాదు వివరాలు', icon: FileText },
  { id: 2, label: 'Location & Evidence / ప్రాంతం & ఆధారం', icon: MapPin },
  { id: 3, label: 'Review & Submit / సమీక్ష & సమర్పణ', icon: CheckCircle2 },
];

const LIFECYCLE_STEPS = [
  '1. Complaint Submitted',
  '2. Complaint Acknowledged',
  '3. Department Assigned',
  '4. Officer Assigned',
  '5. Work In Progress',
  '6. Resolution Submitted',
  '7. AI Verification',
  '8. Complaint Resolved',
];

const CP_TEXT = {
  en: {
    submitHeading: 'Submit a Citizen Grievance',
    titleLabel: 'Complaint Title',
    descLabel: 'Detailed Description',
    districtLabel: 'District',
    areaLabel: 'Area / Locality',
    photoLabel: 'Optional Photo Evidence',
    trackHeading: 'Track Complaint',
    trackBtn: 'Track',
    recentHeading: 'My Recent Complaints',
    nextBtn: 'Next',
    backBtn: 'Back',
    speakBtn: 'Speak',
  },
  te: {
    submitHeading: 'పౌర ఫిర్యాదు నమోదు',
    titleLabel: 'ఫిర్యాదు శీర్షిక',
    descLabel: 'పూర్తి వివరాలు',
    districtLabel: 'జిల్లా',
    areaLabel: 'ప్రాంతం',
    photoLabel: 'ఫోటో ఆధారం (ఐచ్ఛికం)',
    trackHeading: 'ఫిర్యాదు ట్రాకింగ్',
    trackBtn: 'ట్రాక్',
    recentHeading: 'నా ఇటీవలి ఫిర్యాదులు',
    nextBtn: 'తదుపరి',
    backBtn: 'వెనుకకు',
    speakBtn: 'మాట్లాడండి',
  },
  hi: {
    submitHeading: 'नागरिक शिकायत दर्ज करें',
    titleLabel: 'शिकायत का शीर्षक',
    descLabel: 'विस्तृत विवरण',
    districtLabel: 'जिला',
    areaLabel: 'क्षेत्र / इलाका',
    photoLabel: 'फोटो प्रमाण (वैकल्पिक)',
    trackHeading: 'शिकायत ट्रैक करें',
    trackBtn: 'ट्रैक',
    recentHeading: 'मेरी हालिया शिकायतें',
    nextBtn: 'आगे',
    backBtn: 'पीछे',
    speakBtn: 'बोलें',
  },
};

export default function CitizenPortal({ user, uiLang = 'en', onOpenAuth }) {
  const txt = CP_TEXT[uiLang] || CP_TEXT.en;
  const [stage, setStage] = useState(1);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [district, setDistrict] = useState('Vijayawada');
  const [customDistrict, setCustomDistrict] = useState('');
  const [area, setArea] = useState('Benz Circle');
  const [customArea, setCustomArea] = useState('');
  const [latitude, setLatitude] = useState(null);
  const [longitude, setLongitude] = useState(null);
  const [locStatus, setLocStatus] = useState('');
  const [image, setImage] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const [trackId, setTrackId] = useState('');
  const [tracked, setTracked] = useState(null);
  const [myList, setMyList] = useState([]);
  const [rating, setRating] = useState(5);
  const [fbComment, setFbComment] = useState('');
  const [reopenReason, setReopenReason] = useState('');
  const speechLang = uiLang === 'te' ? 'te-IN' : uiLang === 'hi' ? 'hi-IN' : 'en-IN';

  const speakText = (text, langCode = 'en-IN') => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = langCode;
    window.speechSynthesis.speak(utter);
  };

  const [listening, setListening] = useState(false);
  const startVoiceInput = (langCode, targetField = 'description') => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      alert('Voice input is supported in Chrome / Edge browsers.');
      return;
    }
    const rec = new SpeechRec();
    rec.lang = langCode;
    rec.interimResults = false;
    setListening(true);
    rec.onresult = (e) => {
      const transcript = e.results[0][0].transcript;
      if (targetField === 'title') {
        setTitle((prev) => (prev ? `${prev} ${transcript}` : transcript));
      } else {
        setDescription((prev) => (prev ? `${prev} ${transcript}` : transcript));
      }
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  };

  const loadMy = () => {
    if (user) {
      api.get('/complaints/my').then((r) => setMyList(r.data)).catch(() => {});
    }
  };

  useEffect(() => {
    loadMy();
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!user) {
      onOpenAuth?.();
      return;
    }
    setError('');
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append('title', title);
      fd.append('description', description);
      fd.append('district', district === '__custom__' ? (customDistrict.trim() || 'Other') : district);
      fd.append('area', area === '__custom__' ? (customArea.trim() || 'Other') : area);
      if (latitude !== null && longitude !== null) {
        fd.append('latitude', String(latitude));
        fd.append('longitude', String(longitude));
      }
      if (image) fd.append('image', image);
      const res = await api.post('/complaints', fd);
      setResult(res.data);
      setTitle('');
      setDescription('');
      setImage(null);
      setStage(1);
      loadMy();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit complaint. Please sign in as a citizen.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleTrack = async (e) => {
    e.preventDefault();
    if (!trackId.trim()) return;
    try {
      const res = await api.get(`/complaints/track/${trackId.trim()}`);
      setTracked(res.data);
    } catch {
      setTracked({ error: 'Complaint ID not found' });
    }
  };

  const handleFeedback = async () => {
    if (!tracked?.complaint_code) return;
    await api.post(`/complaints/${tracked.complaint_code}/feedback`, { rating: Number(rating), comment: fbComment });
    alert('Thank you for your feedback!');
    setFbComment('');
  };

  const handleReopen = async () => {
    if (!tracked?.complaint_code || !reopenReason.trim()) return;
    await api.post(`/complaints/${tracked.complaint_code}/reopen`, { reason: reopenReason });
    const res = await api.get(`/complaints/track/${tracked.complaint_code}`);
    setTracked(res.data);
    setReopenReason('');
  };

  const canGoStage2 = title.trim().length >= 3 && description.trim().length >= 5;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 space-y-6">
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold text-slate-800">{txt.submitHeading}</h2>
                <button type="button" onClick={() => speakText('Submit a Citizen Grievance', 'en-IN')} title="Pronounce heading" className="p-1 rounded-lg bg-slate-100 hover:bg-blue-50 text-slate-600 hover:text-blue-700">
                  <Volume2 className="w-4 h-4" />
                </button>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Supports English, Telugu (తెలుగు), Romanized Telugu (Tenglish), and code-mixed text.
              </p>
            </div>
            <div className="flex gap-1.5 text-[11px]">
              <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 font-medium">English</span>
              <span className="px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 font-medium">తెలుగు</span>
              <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 font-medium">Tenglish</span>
            </div>
          </div>

          <div className="flex items-center justify-between mb-6 bg-slate-50 p-3 rounded-xl border border-slate-200/80">
            {STAGES.map((s, idx) => {
              const Icon = s.icon;
              const active = stage === s.id;
              const done = stage > s.id;
              return (
                <div key={s.id} className="flex items-center flex-1 last:flex-none">
                  <button
                    type="button"
                    onClick={() => (s.id === 1 || canGoStage2) && setStage(s.id)}
                    className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                      active ? 'bg-blue-600 text-white shadow-sm' :
                      done ? 'bg-emerald-100 text-emerald-800' : 'text-slate-500'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span className="hidden sm:inline">{s.id}. {s.label}</span>
                    <span className="sm:hidden">{s.id}</span>
                  </button>
                  {idx < STAGES.length - 1 && (
                    <div className={`flex-1 h-0.5 mx-2 ${done ? 'bg-emerald-400' : 'bg-slate-200'}`} />
                  )}
                </div>
              );
            })}
          </div>

          {error && <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">{error}</div>}

          <form onSubmit={handleSubmit} className="space-y-4">
            {stage === 1 && (
              <div className="space-y-4">
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="block text-sm font-medium text-slate-700">{txt.titleLabel}</label>
                    <div className="flex gap-1.5">
                      <button type="button" onClick={() => startVoiceInput(speechLang, 'title')} className="text-[11px] px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 flex items-center gap-1 font-medium">
                        <Mic className="w-3 h-3" /> {listening ? 'Listening...' : 'Speak'}
                      </button>
                    </div>
                  </div>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., Live electric wire snapped on road / రోడ్డు గుంతలు / water supply ledu"
                    className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>

                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="block text-sm font-medium text-slate-700">{txt.descLabel}</label>
                    <div className="flex gap-1.5">
                      <button type="button" onClick={() => startVoiceInput(speechLang, 'description')} className="text-[11px] px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 flex items-center gap-1 font-medium">
                        <Mic className="w-3 h-3" /> {listening ? 'Listening...' : 'Speak'}
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={4}
                    required
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe the issue, landmark, and how long it has been occurring..."
                    className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>

                <div className="flex justify-end">
                  <button
                    type="button"
                    disabled={!canGoStage2}
                    onClick={() => setStage(2)}
                    className="bg-blue-700 hover:bg-blue-800 text-white font-medium px-5 py-2.5 rounded-xl text-sm flex items-center gap-1.5 disabled:opacity-40 transition"
                  >
                    Next / తదుపరి: Location &amp; Evidence <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {stage === 2 && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1">District <span className="text-xs text-slate-500">/ జిల్లా</span></label>
                    <select
                      value={district}
                      onChange={(e) => {
                        const val = e.target.value;
                        setDistrict(val);
                        if (val !== '__custom__' && DISTRICTS[val]) {
                          setArea(DISTRICTS[val][0]);
                        } else {
                          setArea('__custom__');
                        }
                      }}
                      className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm"
                    >
                      {Object.keys(DISTRICTS).map((d) => (
                        <option key={d} value={d}>{d} / {DISTRICT_TE[d] || d}</option>
                      ))}
                      <option value="__custom__">Other District / ఇతర జిల్లా</option>
                    </select>
                    {district === '__custom__' && (
                      <input
                        type="text"
                        required
                        value={customDistrict}
                        onChange={(e) => setCustomDistrict(e.target.value)}
                        placeholder="Enter your district..."
                        className="mt-2 w-full border border-slate-300 rounded-xl px-3.5 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                      />
                    )}
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1">Area / Locality <span className="text-xs text-slate-500">/ ప్రాంతం</span></label>
                    <select
                      value={area}
                      onChange={(e) => setArea(e.target.value)}
                      className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm"
                    >
                      {(DISTRICTS[district] || []).map((a) => <option key={a} value={a}>{a}</option>)}
                      <option value="__custom__">Other (Enter any area/locality) / ఇతర ప్రాంతం</option>
                    </select>
                    {area === '__custom__' && (
                      <input
                        type="text"
                        required
                        value={customArea}
                        onChange={(e) => setCustomArea(e.target.value)}
                        placeholder="Type your exact area / street / village..."
                        className="mt-2 w-full border border-slate-300 rounded-xl px-3.5 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
                      />
                    )}
                  </div>
                </div>

                <div className="bg-blue-50/50 border border-blue-200 rounded-xl p-3.5 flex flex-wrap items-center justify-between gap-3">
                  <div className="text-xs">
                    <div className="font-semibold text-slate-800">Live GPS Location / లైవ్ లొకేషన్</div>
                    <div className="text-slate-500">
                      {latitude && longitude
                        ? `Captured: ${latitude.toFixed(5)}, ${longitude.toFixed(5)}`
                        : locStatus || 'Optional: Share your exact GPS coordinates for Google Maps'}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      if (!navigator.geolocation) {
                        setLocStatus('Geolocation not supported by browser');
                        return;
                      }
                      setLocStatus('Fetching GPS...');
                      navigator.geolocation.getCurrentPosition(
                        async (pos) => {
                          const lat = pos.coords.latitude;
                          const lon = pos.coords.longitude;
                          setLatitude(lat);
                          setLongitude(lon);
                          setLocStatus('Detecting area...');
                          try {
                            const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`);
                            const data = await r.json();
                            const addr = data.address || {};
                            const detectedArea = addr.suburb || addr.neighbourhood || addr.village || addr.town || addr.city_district || addr.city || '';
                            const detectedCity = addr.city || addr.state_district || addr.county || '';
                            const matchedDist = Object.keys(DISTRICTS).find((d) => detectedCity.toLowerCase().includes(d.toLowerCase()));
                            if (matchedDist) {
                              setDistrict(matchedDist);
                            } else if (detectedCity) {
                              setDistrict('__custom__');
                              setCustomDistrict(detectedCity);
                            }
                            if (detectedArea) {
                              setArea('__custom__');
                              setCustomArea(detectedCity ? `${detectedArea}, ${detectedCity}` : detectedArea);
                            }
                            setLocStatus(`GPS & Area captured: ${detectedArea || 'Coordinates saved'}`);
                          } catch {
                            setLocStatus('GPS captured!');
                          }
                        },
                        () => setLocStatus('Location permission denied')
                      );
                    }}
                    className="bg-[#3157D5] hover:bg-[#2546B8] text-white px-3.5 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition"
                  >
                    <MapPin className="w-3.5 h-3.5" /> Enable Live Location / లైవ్ లొకేషన్
                  </button>
                </div>

                <div className="border-2 border-dashed border-slate-200 rounded-xl p-4 bg-slate-50/60">
                  <label className="flex items-center gap-2 text-sm font-medium text-slate-700 mb-2">
                    <Upload className="w-4 h-4 text-blue-600" /> Optional Photo Evidence <span className="text-xs text-slate-500">/ ఫోటో ఆధారం (ఐచ్ఛికం)</span>
                  </label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => setImage(e.target.files[0])}
                    className="w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-blue-100 file:text-blue-700 file:font-medium"
                  />
                  {image && <p className="text-xs text-emerald-700 mt-2 font-medium">Selected: {image.name}</p>}
                </div>

                <div className="flex justify-between">
                  <button type="button" onClick={() => setStage(1)} className="px-4 py-2.5 rounded-xl border border-slate-300 text-sm font-medium flex items-center gap-1.5 hover:bg-slate-50">
                    <ArrowLeft className="w-4 h-4" /> Back / వెనుకకు
                  </button>
                  <button type="button" onClick={() => setStage(3)} className="bg-blue-700 hover:bg-blue-800 text-white font-medium px-5 py-2.5 rounded-xl text-sm flex items-center gap-1.5">
                    Next / తదుపరి: Review &amp; Submit <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {stage === 3 && (
              <div className="space-y-4">
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-2 text-sm">
                  <div className="text-xs font-bold uppercase text-slate-400">Review Summary</div>
                  <div><span className="text-slate-500">Title:</span> <strong className="text-slate-800">{title}</strong></div>
                  <div><span className="text-slate-500">Description:</span> <p className="text-slate-700 text-xs mt-0.5">{description}</p></div>
                  <div className="flex gap-4 text-xs pt-1">
                    <span><strong className="text-slate-500">Location:</strong> {area}, {district}</span>
                    <span><strong className="text-slate-500">Image:</strong> {image ? image.name : 'None'}</span>
                  </div>
                </div>

                <div className="flex justify-between">
                  <button type="button" onClick={() => setStage(2)} className="px-4 py-2.5 rounded-xl border border-slate-300 text-sm font-medium flex items-center gap-1.5 hover:bg-slate-50">
                    <ArrowLeft className="w-4 h-4" /> Back
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold px-6 py-2.5 rounded-xl text-sm flex items-center gap-2 shadow-sm disabled:opacity-50 transition"
                  >
                    <Sparkles className="w-4 h-4" />
                    {submitting ? 'Analyzing & Routing...' : user ? 'Confirm & Submit Grievance' : 'Sign In to Submit'}
                  </button>
                </div>
              </div>
            )}
          </form>
        </div>

        {result && (
          <div className="bg-gradient-to-br from-emerald-50 to-teal-50 border border-emerald-200 rounded-2xl p-6 space-y-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg font-bold text-emerald-900">Registered: {result.complaint_code}</h3>
              <span className={`px-3 py-1 rounded-full text-xs font-bold border ${PRIO_BADGE[result.priority]}`}>
                {result.priority} • Urgency {result.urgency_score}/100
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-white p-3.5 rounded-xl border border-emerald-100">
              <div><span className="text-slate-500 block">Language</span> <strong className="uppercase text-slate-800">{result.detected_language}</strong></div>
              <div><span className="text-slate-500 block">Department</span> <strong className="text-slate-800">{result.assigned_department}</strong></div>
              <div><span className="text-slate-500 block">Subcategory</span> <strong className="text-slate-800">{result.predicted_subcategory}</strong></div>
              <div><span className="text-slate-500 block">SLA Target</span> <strong className="text-slate-800">{result.sla_hours} hrs</strong></div>
            </div>
            <div className="text-xs text-slate-700 space-y-1">
              <p><strong>AI Explanation:</strong> {result.ai_explanation}</p>
              <p><strong>Urgency Reason:</strong> {result.urgency_reason}</p>
            </div>
            {result.is_duplicate && (
              <p className="text-xs text-amber-800 bg-amber-100 px-3 py-2 rounded-lg font-medium">
                Linked to existing duplicate cluster ({result.total_reports_in_group} total reports). Public impact boosted.
              </p>
            )}
            <div className="bg-white p-4 rounded-xl border border-emerald-100 space-y-1.5 text-sm">
              <p className="text-slate-800">{result.ack_en}</p>
              <p className="text-slate-700 font-medium">{result.ack_te}</p>
            </div>
          </div>
        )}
      </div>

      <div className="space-y-6">
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
              <Search className="w-4 h-4 text-blue-600" /> {txt.trackHeading}
            </h3>
            <button type="button" onClick={() => speakText('Track Complaint', 'en-IN')} title="Pronounce heading" className="p-1 rounded-lg bg-slate-100 hover:bg-blue-50 text-slate-600 hover:text-blue-700">
              <Volume2 className="w-4 h-4" />
            </button>
          </div>
          <form onSubmit={handleTrack} className="flex gap-2 mb-4">
            <input
              type="text"
              value={trackId}
              onChange={(e) => setTrackId(e.target.value)}
              placeholder="Enter ID (e.g. GRV-0001)"
              className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm"
            />
            <button type="submit" className="bg-slate-800 hover:bg-slate-900 text-white px-4 py-2 rounded-xl text-sm font-medium">{txt.trackBtn}</button>
          </form>

          {tracked && (
            tracked.error ? (
              <p className="text-sm text-red-600">{tracked.error}</p>
            ) : (
              <div className="space-y-3 text-xs border-t pt-3">
                <div className="flex justify-between font-bold text-sm">
                  <span>{tracked.complaint_code}</span>
                  <span className="text-blue-700">{tracked.status}</span>
                </div>
                <p className="font-medium text-slate-800">{tracked.title}</p>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 pt-1">
                  {LIFECYCLE_STEPS.map((st, idx) => {
                    const activeIdx =
                      tracked.status === 'Resolved' ? 7 :
                      tracked.status === 'Processing' ? 4 :
                      tracked.status === 'Awaiting Information' ? 5 : 3;
                    const done = idx <= activeIdx;
                    return (
                      <div key={st} className={`text-center py-1.5 px-1 rounded-lg text-[10px] font-semibold border ${
                        done ? 'bg-blue-600 text-white border-blue-600' : 'bg-slate-50 text-slate-400 border-slate-200'
                      }`}>
                        {st}
                      </div>
                    );
                  })}
                </div>

                <div className="bg-slate-50 p-2.5 rounded-xl border border-slate-200 space-y-1 text-[11px]">
                  <div><span className="text-slate-500">Department:</span> <strong className="text-slate-800">{tracked.assigned_department}</strong></div>
                  <div><span className="text-slate-500">Assigned Officer:</span> <strong className="text-slate-800">{tracked.assigned_officer_name}</strong> ({tracked.assigned_officer_badge})</div>
                  <div><span className="text-slate-500">Priority:</span> <strong>{tracked.priority}</strong> ({tracked.urgency_score}/100)</div>
                  <div><span className="text-slate-500">SLA (Service Level Agreement):</span> <strong>{tracked.sla_status}</strong></div>
                  {tracked.sla_due_at && (
                    <div><span className="text-slate-500">Expected Resolution By:</span> <strong className="text-blue-700">{new Date(tracked.sla_due_at).toLocaleString()}</strong></div>
                  )}
                </div>
                {tracked.status === 'Resolved' && user && (
                  <div className="pt-2 border-t space-y-2">
                    <div className="flex gap-2 items-center">
                      <select value={rating} onChange={(e) => setRating(e.target.value)} className="border rounded-lg px-2 py-1">
                        {[5,4,3,2,1].map((n) => <option key={n} value={n}>{n} ★</option>)}
                      </select>
                      <input value={fbComment} onChange={(e) => setFbComment(e.target.value)} placeholder="Feedback..." className="border rounded-lg px-2 py-1 flex-1" />
                      <button onClick={handleFeedback} className="bg-emerald-600 text-white px-2.5 py-1 rounded-lg">Rate</button>
                    </div>
                    <div className="flex gap-2">
                      <input value={reopenReason} onChange={(e) => setReopenReason(e.target.value)} placeholder="Reason to reopen..." className="border rounded-lg px-2 py-1 flex-1" />
                      <button onClick={handleReopen} className="bg-amber-600 text-white px-2.5 py-1 rounded-lg">Reopen</button>
                    </div>
                  </div>
                )}
              </div>
            )
          )}
        </div>

        {user && (
          <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5">
            <h3 className="text-base font-bold text-slate-800 mb-3">{txt.recentHeading}</h3>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {myList.length === 0 ? (
                <p className="text-xs text-slate-500">No complaints submitted yet.</p>
              ) : (
                myList.map((c) => (
                  <div key={c.complaint_code} onClick={() => setTrackId(c.complaint_code)} className="p-3 rounded-xl border border-slate-100 hover:bg-blue-50/50 cursor-pointer text-xs transition">
                    <div className="flex justify-between font-semibold">
                      <span className="text-blue-700">{c.complaint_code}</span>
                      <span className="text-slate-700">{c.status}</span>
                    </div>
                    <p className="text-slate-800 font-medium truncate mt-0.5">{c.title}</p>
                    <p className="text-slate-400 mt-0.5">{c.assigned_department} • {c.priority}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
