import { useState, useEffect } from 'react';
import { ShieldAlert, MapPin, ClipboardList, LayoutDashboard, LogIn, LogOut, Sparkles, CheckCircle2, Home, Layers } from 'lucide-react';
import api from './services/api';
import LandingPage from './pages/LandingPage';
import CitizenPortal from './pages/CitizenPortal';
import OfficerDashboard from './dashboards/OfficerDashboard';
import AdminDashboard from './dashboards/AdminDashboard';
import HotspotMap from './components/HotspotMap';

const NAV_LABELS = {
  en: { home: 'Home', citizen: 'Citizen Portal', map: 'Hotspot Map', officer: 'Officer Workspace', dup: 'Duplicate Detection', admin: 'Admin Center', signIn: 'Sign In', signOut: 'Sign Out' },
  te: { home: 'హోమ్', citizen: 'పౌర పోర్టల్', map: 'మ్యాప్', officer: 'అధికారి వర్క్‌స్పేస్', dup: 'డూప్లికేట్ గుర్తింపు', admin: 'అడ్మిన్ సెంటర్', signIn: 'సైన్ ఇన్', signOut: 'సైన్ అవుట్' },
  hi: { home: 'होम', citizen: 'नागरिक पोर्टल', map: 'हॉटस्पॉट मैप', officer: 'अधिकारी कार्यक्षेत्र', dup: 'डुप्लिकेट जांच', admin: 'एडमिन सेंटर', signIn: 'साइन इन', signOut: 'साइन आउट' },
};

export default function App() {
  const [tab, setTab] = useState('home');
  const [uiLang, setUiLang] = useState(() => localStorage.getItem('sg_lang') || 'en');
  const t = NAV_LABELS[uiLang] || NAV_LABELS.en;
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('sg_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [showAuth, setShowAuth] = useState(false);
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [phone, setPhone] = useState('');
  const [regRole, setRegRole] = useState('citizen');
  const [regDept, setRegDept] = useState('Municipal');
  const [fullName, setFullName] = useState('');
  const [authError, setAuthError] = useState('');
  const [forgotMsg, setForgotMsg] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('sg_token');
    if (token) {
      api.get('/auth/me').then((r) => {
        setUser(r.data);
        localStorage.setItem('sg_user', JSON.stringify(r.data));
      }).catch(() => {});
    }
  }, []);

  const handleAuth = async (e) => {
    e.preventDefault();
    setAuthError('');
    setForgotMsg('');
    if (isRegister && password !== confirmPassword) {
      setAuthError('Passwords do not match');
      return;
    }
    try {
      const payload = isRegister
        ? {
            email,
            password,
            full_name: fullName,
            phone,
            role: regRole === 'citizen' ? 'citizen' : 'officer',
            department: regRole === 'municipal_officer' ? 'Municipal' : regDept,
          }
        : { email, password };
      const res = await api.post(isRegister ? '/auth/register' : '/auth/login', payload);
      localStorage.setItem('sg_token', res.data.access_token);
      const uObj = { id: res.data.user_id, full_name: res.data.full_name, role: res.data.role };
      localStorage.setItem('sg_user', JSON.stringify(uObj));
      setUser(uObj);
      setShowAuth(false);
      if (res.data.role === 'officer') setTab('officer');
      else if (res.data.role === 'admin') setTab('admin');
      else setTab('citizen');
    } catch (err) {
      setAuthError(err.response?.data?.detail || (err.request ? 'Cannot reach backend server (port 8000)' : 'Authentication failed'));
    }
  };

  const logout = () => {
    localStorage.removeItem('sg_token');
    localStorage.removeItem('sg_user');
    setUser(null);
    setTab('home');
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F3F6F9] text-[#17243A]">
      <div className="h-1.5 w-full bg-gradient-to-r from-[#FF9933] via-white to-[#138808]" />
      <div className="bg-[#0D2540] text-slate-200 text-[11px] py-1.5 px-4 border-b border-white/10">
        <div className="max-w-7xl mx-auto flex justify-between items-center">
          <span>Digital India • Official Public Grievance Redressal Portal</span>
          <span className="hidden sm:inline text-[#FF9933] font-semibold">24x7 Citizen Grievance Services</span>
        </div>
      </div>
      <header className="bg-[#12345A] text-white shadow-md border-b border-white/10 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <button onClick={() => setTab('home')} className="flex items-center gap-3 text-left">
            <div className="p-2 rounded-xl bg-gradient-to-br from-[#3157D5] to-[#20C9D8] shadow-md">
              <ShieldAlert className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold tracking-tight">SmartGrievance AI</span>
                <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#20C9D8]/15 text-[#20C9D8] border border-[#20C9D8]/30">
                  Enterprise
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Every Complaint Matters. Every Solution Counts.</p>
            </div>
          </button>

          <nav className="flex items-center gap-1 text-sm bg-white/5 p-1 rounded-xl border border-white/10">
            <button onClick={() => setTab('home')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'home' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
              <Home className="w-4 h-4" /> {t.home}
            </button>
            {user && (
              <button onClick={() => setTab('citizen')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'citizen' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
                <ClipboardList className="w-4 h-4" /> {t.citizen}
              </button>
            )}
            <button onClick={() => setTab('map')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'map' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
              <MapPin className="w-4 h-4" /> {t.map}
            </button>
            {(user?.role === 'officer' || user?.role === 'admin') && (
              <>
                <button onClick={() => setTab('officer')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'officer' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
                  <LayoutDashboard className="w-4 h-4" /> {t.officer}
                </button>
                <button onClick={() => setTab('duplicates')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'duplicates' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
                  <Layers className="w-4 h-4" /> {t.dup}
                </button>
              </>
            )}
            {user?.role === 'admin' && (
              <button onClick={() => setTab('admin')} className={`px-3 py-1.5 rounded-lg flex items-center gap-1.5 transition font-medium ${tab === 'admin' ? 'bg-[#3157D5] text-white shadow-sm' : 'text-slate-300 hover:text-white hover:bg-white/10'}`}>
                <LayoutDashboard className="w-4 h-4" /> {t.admin}
              </button>
            )}
          </nav>

          <div className="flex items-center gap-2">
            <select
              value={uiLang}
              onChange={(e) => { setUiLang(e.target.value); localStorage.setItem('sg_lang', e.target.value); }}
              className="bg-white/10 text-white border border-white/15 rounded-xl px-2.5 py-1.5 text-xs font-medium outline-none"
            >
              <option value="en" className="text-slate-900">English</option>
              <option value="te" className="text-slate-900">తెలుగు</option>
              <option value="hi" className="text-slate-900">हिन्दी</option>
            </select>
            {user ? (
              <div className="flex items-center gap-2.5 text-xs">
                <div className="flex items-center gap-2 bg-white/10 px-3 py-1.5 rounded-xl border border-white/15">
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#16A579]" />
                  <span className="text-slate-100 font-medium">{user.full_name}</span>
                  <span className="px-1.5 py-0.5 rounded bg-[#3157D5] text-white uppercase text-[10px] font-bold">{user.role}</span>
                </div>
                <button onClick={logout} className="bg-white/10 hover:bg-[#E34D59] px-3 py-1.5 rounded-xl flex items-center gap-1 transition border border-white/15">
                  <LogOut className="w-3.5 h-3.5" /> {t.signOut}
                </button>
              </div>
            ) : (
              <button onClick={() => setShowAuth(true)} className="bg-[#3157D5] hover:bg-[#2546B8] px-4 py-2 rounded-xl text-sm font-semibold flex items-center gap-1.5 shadow-md transition">
                <LogIn className="w-4 h-4" /> {t.signIn}
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-8">
        {tab === 'home' && <LandingPage onNavigate={(dest) => {
          if (dest === 'register') { setIsRegister(true); setShowAuth(true); }
          else if (dest === 'login') { setIsRegister(false); setShowAuth(true); }
          else setTab(dest);
        }} />}
        {tab === 'citizen' && <CitizenPortal user={user} uiLang={uiLang} onOpenAuth={() => setShowAuth(true)} />}
        {tab === 'map' && <HotspotMap />}
        {tab === 'officer' && <OfficerDashboard />}
        {tab === 'duplicates' && <AdminDashboard onlyDuplicates />}
        {tab === 'admin' && <AdminDashboard />}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        SmartGrievance AI • Intelligence Meets Public Service
      </footer>

      {showAuth && (
        <div className="fixed inset-0 bg-[#101B33]/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full overflow-hidden shadow-2xl border border-slate-200">
            <div className="bg-[#101B33] px-6 py-4 text-white flex justify-between items-center">
              <div>
                <h3 className="text-base font-bold flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-[#20C9D8]" />
                  {isRegister ? 'Registration / నమోదు' : 'Sign In / సైన్ ఇన్'}
                </h3>
                <p className="text-[11px] text-slate-300">Access citizen, officer, or admin workflows</p>
              </div>
              <button onClick={() => setShowAuth(false)} className="text-slate-300 hover:text-white text-lg px-2">✕</button>
            </div>

            <div className="p-6 space-y-4">
              {authError && <div className="p-2.5 bg-red-50 border border-red-200 text-[#E34D59] text-xs rounded-xl">{authError}</div>}
              {forgotMsg && <div className="p-2.5 bg-blue-50 border border-blue-200 text-[#3157D5] text-xs rounded-xl">{forgotMsg}</div>}
              <form onSubmit={handleAuth} className="space-y-3">
                {isRegister && (
                  <>
                    <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name / పూర్తి పేరు" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-[#3157D5] outline-none" />
                    <input type="tel" required value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Mobile Number / మొబైల్ నంబర్" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-[#3157D5] outline-none" />
                    <select value={regRole} onChange={(e) => setRegRole(e.target.value)} className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm bg-white">
                      <option value="citizen">Citizen / పౌరుడు</option>
                      <option value="municipal_officer">Municipal Officer / మున్సిపల్ అధికారి</option>
                      <option value="department_officer">Department Officer / శాఖాధికారి</option>
                    </select>
                    {regRole === 'department_officer' && (
                      <select value={regDept} onChange={(e) => setRegDept(e.target.value)} className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm bg-white">
                        {['Health', 'Water', 'Electricity', 'Pollution Control', 'Police', 'Other'].map((d) => (
                          <option key={d} value={d}>{d} Department</option>
                        ))}
                      </select>
                    )}
                  </>
                )}
                <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email address / ఇమెయిల్" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-[#3157D5] outline-none" />
                <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder={isRegister ? 'Create Password / పాస్‌వర్డ్' : 'Password / పాస్‌వర్డ్'} className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-[#3157D5] outline-none" />
                {isRegister && (
                  <input type="password" required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Confirm Password / పాస్‌వర్డ్ నిర్ధారించండి" className="w-full border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-[#3157D5] outline-none" />
                )}
                <button type="submit" className="w-full bg-[#3157D5] hover:bg-[#2546B8] text-white py-2.5 rounded-xl text-sm font-semibold shadow-sm transition">
                  {isRegister ? 'Register / నమోదు చేయండి' : 'Sign In / సైన్ ఇన్'}
                </button>
              </form>
              {!isRegister && (
                <div className="flex justify-end">
                  <button type="button" onClick={() => setForgotMsg('Please contact your department administrator (admin@smartgrievance.gov.in) to reset your password.')} className="text-[11px] text-slate-500 hover:text-[#3157D5]">
                    Forgot Password? / పాస్‌వర్డ్ మర్చిపోయారా?
                  </button>
                </div>
              )}

              {!isRegister && (
                <div className="border-t pt-3 space-y-2">
                  <p className="text-[11px] text-slate-500 font-medium">Dev Demo Quick-Fill (Password: Officer@123 for officers):</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 text-[11px]">
                    <button type="button" onClick={() => { setEmail('citizen@example.com'); setPassword('Citizen@123'); }} className="px-2 py-1.5 bg-slate-50 hover:bg-blue-50 hover:text-[#3157D5] rounded-lg border border-slate-200 font-medium transition">Citizen</button>
                    <button type="button" onClick={() => { setEmail('admin@smartgrievance.gov.in'); setPassword('Admin@123'); }} className="px-2 py-1.5 bg-slate-50 hover:bg-blue-50 hover:text-[#3157D5] rounded-lg border border-slate-200 font-medium transition">Admin</button>
                    <button type="button" onClick={() => { setEmail('officer.municipal@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-blue-50/60 hover:bg-blue-100 text-blue-800 rounded-lg border border-blue-200 font-medium transition">Municipal</button>
                    <button type="button" onClick={() => { setEmail('officer.health@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-emerald-50/60 hover:bg-emerald-100 text-emerald-800 rounded-lg border border-emerald-200 font-medium transition">Health</button>
                    <button type="button" onClick={() => { setEmail('officer.electricity@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-amber-50/60 hover:bg-amber-100 text-amber-800 rounded-lg border border-amber-200 font-medium transition">Electrical</button>
                    <button type="button" onClick={() => { setEmail('officer.pollution@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-slate-900 text-white hover:bg-slate-800 rounded-lg font-medium transition">Pollution</button>
                    <button type="button" onClick={() => { setEmail('officer.water@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-cyan-50/60 hover:bg-cyan-100 text-cyan-800 rounded-lg border border-cyan-200 font-medium transition">Water</button>
                    <button type="button" onClick={() => { setEmail('officer.other@smartgrievance.gov.in'); setPassword('Officer@123'); }} className="px-2 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg border border-slate-200 font-medium transition">Other</button>
                  </div>
                </div>
              )}

              <button onClick={() => setIsRegister(!isRegister)} className="text-xs text-[#3157D5] hover:underline font-medium">
                {isRegister ? 'Already have an account? Sign In / సైన్ ఇన్' : 'New citizen? Register here / ఇక్కడ నమోదు చేయండి'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
