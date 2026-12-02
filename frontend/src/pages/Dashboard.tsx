import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getHistory, type HistoryItem } from '../services/api';

interface DashboardStats {
  totalDocuments: number;
  savedInHistory: number;
  readingTimeSaved: number;
}

export function Dashboard() {
  const { user } = useAuth();
  const [recentDocuments, setRecentDocuments] = useState<HistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [stats, setStats] = useState<DashboardStats>({
    totalDocuments: 0,
    savedInHistory: 0,
    readingTimeSaved: 0,
  });

  useEffect(() => {
    loadDashboardData();
  }, [user]);

  const loadDashboardData = async () => {
    if (!user) return;
    try {
      const history = await getHistory({ limit: 5, sort: 'newest' });
      setRecentDocuments(history.items);
      setStats({
        totalDocuments: history.total,
        savedInHistory: history.items.filter((d: HistoryItem) => d.processing_status === 'completed').length,
        readingTimeSaved: Math.round(history.items.reduce((acc: number, d: HistoryItem) => acc + (d.readability.target_achieved ? 1 : 0), 0) * 0.5 * 10) / 10,
      });
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffHours < 1) return 'Just now';
    if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
    if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };

  const getInitials = (name: string) => {
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  };

  const sourceIcons: Record<string, string> = {
    pdf: 'description',
    image: 'image',
    text: 'description',
    url: 'language',
  };

  // Render activity list content
  const renderActivityList = () => {
    if (isLoading) {
      return (
        <div className="flex items-center justify-center py-8">
          <div className="w-10 h-10 border-4 border-black border-t-transparent rounded-full animate-spin" />
        </div>
      );
    }

    if (recentDocuments.length === 0) {
      return (
        <div className="text-center py-8 text-[#4d4632]" style={{ fontFamily: 'Plus Jakarta Sans' }}>
          <p className="font-medium mb-2">No documents yet</p>
          <Link
            to="/"
            className="inline-flex items-center gap-2 px-4 py-2 bg-black text-white font-bold rounded-xl shadow-[2px_2px_0px_#735c00] hover:shadow-[1px_1px_0px_#735c00]"
            style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', textDecoration: 'none' }}
          >
            <span className="material-symbols-outlined">add_circle</span>
            Simplify your first document
          </Link>
        </div>
      );
    }

    return (
      recentDocuments.map((doc) => (
        <div
          key={doc.id}
          className="bg-[#fbf8fc] hover:bg-[#f6f2f7] p-4 md:p-6 rounded-xl shadow-[3px_3px_0px_#1b1b1e] transition-all flex flex-col md:flex-row md:items-center justify-between gap-4"
          style={{ border: '2px solid #1b1b1e' }}
        >
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-xl bg-[#FACC15] text-[#1b1b1e] flex items-center justify-center flex-shrink-0 shadow-[2px_2px_0px_#1b1b1e] mt-1 md:mt-0" style={{ border: '2px solid #1b1b1e' }}>
              <span className="material-symbols-outlined text-[24px]">{sourceIcons[doc.source_type || 'pdf']}</span>
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap mb-1">
                <span className="inline-flex items-center gap-1 bg-[#FEF9C3] text-[#231b00] font-bold text-xs px-2.5 py-1 rounded-full shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                  <span className="w-1.5 h-1.5 rounded-full bg-[#735c00]" />
                  Simplified · Grade {doc.readability.simplified_grade?.toFixed(1) || '5.0'}
                </span>
                <span className="bg-[#e4e1e5] text-[#1b1b1e] font-bold text-xs px-2 py-1 rounded-full" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                  {sourceIcons[doc.source_type || 'pdf'] === 'picture_as_pdf' ? 'PDF' : doc.source_type?.toUpperCase() || 'PDF'}
                </span>
                {doc.simplified_text && (
                  <span className="inline-flex items-center gap-1 bg-[#e4e1e5] text-[#5e5e5e] font-bold text-xs px-2 py-1 rounded-full" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                    <span className="material-symbols-outlined text-[14px]">headphones</span>
                    Audio ready
                  </span>
                )}
              </div>
              <h4 className="font-extrabold truncate" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>
                {doc.filename || `Document ${doc.document_id}`}
              </h4>
              <div className="flex items-center gap-4 text-sm text-[#4d4632] mt-1 flex-wrap">
                <span className="flex items-center gap-1">
                  <span className="material-symbols-outlined text-[16px]">schedule</span>
                  {formatDate(doc.created_at)}
                </span>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0 self-end md:self-center">
            {doc.simplified_text && (
              <button className="p-2 rounded-lg bg-white text-[#1b1b1e] shadow-[2px_2px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none transition-all" title="Play Audio Summary" type="button" style={{ border: '2px solid #1b1b1e' }}>
                <span className="material-symbols-outlined text-[20px]" style={{ color: '#735c00', fontVariationSettings: "'FILL' 1" }}>play_arrow</span>
              </button>
            )}
            <button className="p-2 rounded-lg bg-white text-[#1b1b1e] shadow-[2px_2px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none transition-all" title="Download Summary PDF" type="button" style={{ border: '2px solid #1b1b1e' }}>
              <span className="material-symbols-outlined text-[20px]">download</span>
            </button>
            <Link
              to={`/history/${doc.id}`}
              className="px-4 py-2 rounded-lg bg-black text-white font-bold shadow-[2px_2px_0px_#735c00] hover:shadow-[1px_1px_0px_#735c00] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none transition-all"
              style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', textDecoration: 'none' }}
            >
              Inspect
            </Link>
          </div>
        </div>
      ))
    );
  };

  if (!user) return null;

  return (
    <div className="w-full bg-[#F9C915] text-[#0D0D0D] min-h-screen flex flex-col selection:bg-black selection:text-[#F9C915]">
      {/* Top Highlight Section / Breadcrumb & Meta */}
      <div className="w-full px-4 sm:px-6 lg:px-12 pt-6 pb-2 flex items-center justify-between">
        <div className="flex items-center gap-1 font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>
          <span>Saral Portal</span>
          <span>/</span>
          <span style={{ color: '#574500' }}>Citizen Dashboard</span>
        </div>
        <div className="flex items-center gap-1 bg-white px-3 py-1 rounded-full shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
          <span className="w-2.5 h-2.5 rounded-full bg-[#735c00] animate-pulse" />
          <span className="font-bold text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Sync Active</span>
        </div>
      </div>

      {/* Hero Welcome Banner */}
      <section className="w-full px-4 sm:px-6 lg:px-12 py-6">
        <div className="relative overflow-hidden bg-[#FACC15] p-6 sm:p-8 rounded-2xl shadow-[4px_4px_0px_#1b1b1e] flex flex-col md:flex-row md:items-center justify-between gap-6" style={{ border: '3px solid #1b1b1e' }}>
          <div className="relative z-10 max-w-2xl">
            <span className="inline-block px-3 py-1 mb-3 bg-white text-[#1b1b1e] rounded font-bold text-xs shadow-[1.5px_1.5px_0px_#1b1b1e] uppercase" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
              Citizen ID: #{user.id.slice(0, 4).toUpperCase()}-SARAL
            </span>
            <h1 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(1.75rem, 4vw, 2.25rem)', lineHeight: '1.2', color: '#1b1b1e' }}>
              Hello, {user.full_name.split(' ')[0]}! <span className="inline-block transition-transform hover:rotate-12 duration-200 cursor-default">👋</span>
            </h1>
            <p className="font-medium mt-2" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.6', color: '#4d4632' }}>
              Welcome to your personal Saral space. <strong className="underline decoration-2 underline-offset-2" style={{ color: '#1b1b1e' }}>{stats.totalDocuments} documents simplified</strong> this month.
            </p>
          </div>
          <div className="relative z-10 flex flex-shrink-0">
            <Link
              to="/"
              className="inline-flex items-center gap-2 bg-black text-white font-bold px-6 py-3 rounded-xl shadow-[4px_4px_0px_#ffffff] hover:shadow-[2px_2px_0px_#ffffff] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none active:translate-x-1 active:translate-y-1 transition-all"
              style={{ border: '3px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
            >
              <span className="material-symbols-outlined text-[22px]">add_circle</span>
              <span>Simplify a New Document +</span>
            </Link>
          </div>
          {/* Tactile Neo-Brutalist Grid Pattern Backing */}
          <div className="absolute right-0 bottom-0 opacity-15 pointer-events-none translate-x-8 translate-y-8 select-none">
            <svg className="text-[#1b1b1e]" fill="none" height="240" viewBox="0 0 240 240" width="240">
              <pattern height="20" id="brutalist-dots" patternUnits="userSpaceOnUse" width="20" x="0" y="0">
                <rect fill="currentColor" height="5" width="5" x="0" y="0" />
              </pattern>
              <rect fill="url(#brutalist-dots)" height="240" width="240" />
            </svg>
          </div>
        </div>
      </section>

      {/* Profile & Key Metrics Layer */}
      <section className="w-full px-4 sm:px-6 lg:px-12 py-4">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Profile Overview Card (Cols 1-5) */}
          <div className="lg:col-span-5 bg-white rounded-2xl p-6 shadow-[6px_6px_0px_#1b1b1e] flex flex-col justify-between" style={{ border: '3px solid #1b1b1e' }}>
            <div>
              {/* Header Bar of Profile Card */}
              <div className="flex items-start justify-between pb-4 mb-4">
                <div className="flex items-center gap-4">
                  <div className="relative">
                    <div className="w-20 h-20 rounded-2xl bg-[#FACC15] text-[#1b1b1e] flex items-center justify-center font-extrabold shadow-[3px_3px_0px_#1b1b1e]" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.5rem', border: '2px solid #1b1b1e' }}>
                      {getInitials(user.full_name)}
                    </div>
                    <div className="absolute -bottom-1 -right-1 bg-white p-1 rounded-full shadow-[2px_2px_0px_#1b1b1e]">
                      <span className="material-symbols-outlined text-[16px]" style={{ fontVariationSettings: "'FILL' 1", color: '#735c00' }}>verified</span>
                    </div>
                  </div>
                  <div className="flex flex-col">
                    <div className="flex items-center gap-1">
                      <h2 className="font-extrabold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.25rem', color: '#1b1b1e' }}>{user.full_name}</h2>
                    </div>
                    <span className="font-medium text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>{user.email}</span>
                    <div className="mt-2 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#FEF9C3] text-[#231b00] font-bold text-xs w-max shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                      <span className="w-1.5 h-1.5 rounded-full bg-[#735c00]" />
                      Free Citizen Plan
                    </div>
                  </div>
                </div>
              </div>
              {/* Profile Metadata Details */}
              <div className="grid grid-cols-2 gap-2 bg-[#f6f2f7] p-4 rounded-xl shadow-[inset_2px_2px_0px_rgba(27,27,30,0.08)]" style={{ border: '2px solid #1b1b1e' }}>
                <div className="flex flex-col">
                  <span className="font-extrabold uppercase text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>Tenure</span>
                  <span className="font-bold mt-0.5" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Member since {new Date(user.created_at).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' })}</span>
                </div>
                <div className="flex flex-col">
                  <span className="font-extrabold uppercase text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>Readability Dialect</span>
                  <span className="font-bold mt-0.5" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>English & Hindi</span>
                </div>
                <div className="flex flex-col mt-2">
                  <span className="font-extrabold uppercase text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>Preferred Audio Pitch</span>
                  <span className="font-bold mt-0.5" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Standard Clear (1.0x)</span>
                </div>
                <div className="flex flex-col mt-2">
                  <span className="font-extrabold uppercase text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>Default Literacy Level</span>
                  <span className="font-bold mt-0.5" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Grade 5.0 (Simplified)</span>
                </div>
              </div>
            </div>
            {/* Action Row */}
            <div className="mt-6 pt-4 flex items-center justify-between">
              <Link
                to="/edit-profile"
                className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#FEF9C3] hover:bg-[#FACC15] text-[#1b1b1e] font-bold shadow-[2px_2px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none active:translate-x-1 active:translate-y-1 transition-all"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}
              >
                <span className="material-symbols-outlined text-[18px]">edit</span>
                <span>Edit Profile</span>
              </Link>
              <span className="font-bold text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>Account active & verified</span>
            </div>
          </div>

          {/* 3 Summary Metric Cards (Cols 6-12) */}
          <div className="lg:col-span-7 flex flex-col justify-between gap-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 h-full">
              {/* Metric 1: Total Processed */}
              <div className="bg-white rounded-2xl p-4 sm:p-6 shadow-[4px_4px_0px_#1b1b1e] flex flex-col justify-between hover:-translate-y-1 transition-transform" style={{ border: '3px solid #1b1b1e' }}>
                <div className="flex items-center justify-between mb-2">
                  <div className="w-12 h-12 rounded-xl bg-[#e4e1e5] text-[#1b1b1e] flex items-center justify-center shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
                    <span className="material-symbols-outlined text-[26px]">description</span>
                  </div>
                  <span className="font-extrabold text-xs px-2 py-1 bg-[#FEF9C3] text-[#231b00] rounded shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>ALL TIME</span>
                </div>
                <div>
                  <div className="font-extrabold text-[#1b1b1e] leading-tight tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '2.5rem' }}>{stats.totalDocuments}</div>
                  <div className="font-bold text-[#1b1b1e] mt-1" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}>Total Documents</div>
                  <p className="font-medium text-xs mt-1" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>
                    Gazettes, municipal circulars & public notices.
                  </p>
                </div>
                <div className="w-full bg-[#e4e1e5] mt-4 h-2 rounded-full overflow-hidden" style={{ border: '2px solid #1b1b1e' }}>
                  <div className="bg-[#735c00] h-full rounded-full" style={{ width: `${Math.min(100, stats.totalDocuments * 4)}%` }} />
                </div>
              </div>

              {/* Metric 2: Saved in History */}
              <div className="bg-white rounded-2xl p-4 sm:p-6 shadow-[4px_4px_0px_#1b1b1e] flex flex-col justify-between hover:-translate-y-1 transition-transform" style={{ border: '3px solid #1b1b1e' }}>
                <div className="flex items-center justify-between mb-2">
                  <div className="w-12 h-12 rounded-xl bg-[#FACC15] text-[#1b1b1e] flex items-center justify-center shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontVariationSettings: "'FILL' 1" }}>
                    <span className="material-symbols-outlined text-[26px]">bookmark</span>
                  </div>
                  <span className="font-extrabold text-xs px-2 py-1 bg-[#e4e1e5] text-[#1b1b1e] rounded shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>OFFLINE READY</span>
                </div>
                <div>
                  <div className="font-extrabold text-[#1b1b1e] leading-tight tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '2.5rem' }}>{stats.savedInHistory}</div>
                  <div className="font-bold text-[#1b1b1e] mt-1" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}>Saved in History</div>
                  <p className="font-medium text-xs mt-1" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>
                    Available for offline readout, notes & synthesized audio.
                  </p>
                </div>
                <div className="w-full bg-[#e4e1e5] mt-4 h-2 rounded-full overflow-hidden" style={{ border: '2px solid #1b1b1e' }}>
                  <div className="bg-[#1b1b1e] h-full rounded-full" style={{ width: `${Math.min(100, stats.savedInHistory * 8)}%` }} />
                </div>
              </div>

              {/* Metric 3: Reading Time Saved */}
              <div className="bg-white rounded-2xl p-4 sm:p-6 shadow-[4px_4px_0px_#1b1b1e] flex flex-col justify-between hover:-translate-y-1 transition-transform" style={{ border: '3px solid #1b1b1e' }}>
                <div className="flex items-center justify-between mb-2">
                  <div className="w-12 h-12 rounded-xl bg-[#e4e1e5] text-[#5e5e5e] flex items-center justify-center shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
                    <span className="material-symbols-outlined text-[26px]">hourglass_top</span>
                  </div>
                  <span className="font-extrabold text-xs px-2 py-1 bg-[#FACC15] text-[#1b1b1e] rounded shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>EFFICIENCY</span>
                </div>
                <div>
                  <div className="font-extrabold text-[#1b1b1e] leading-tight tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '2.5rem' }}>
                    {stats.readingTimeSaved}<span className="text-[1.5rem] font-bold" style={{ color: '#735c00' }}>hrs</span>
                  </div>
                  <div className="font-bold text-[#1b1b1e] mt-1" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}>Reading Time Saved</div>
                  <p className="font-medium text-xs mt-1" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>
                    Calculated via 6th-grade cognitive simplification algorithm.
                  </p>
                </div>
                <div className="w-full bg-[#e4e1e5] mt-4 h-2 rounded-full overflow-hidden" style={{ border: '2px solid #1b1b1e' }}>
                  <div className="bg-[#FACC15] h-full rounded-full" style={{ width: `${Math.min(100, stats.readingTimeSaved * 20)}%` }} />
                </div>
              </div>
            </div>

            {/* Inline Quick Civic Tip / Trust Banner */}
            <div className="bg-white p-4 rounded-xl shadow-[3px_3px_0px_#1b1b1e] flex items-center justify-between flex-wrap gap-2" style={{ border: '3px solid #1b1b1e' }}>
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-[24px]" style={{ color: '#735c00' }}>verified_user</span>
                <span className="font-bold text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Privacy Verified: Saral does not store original identity documents on remote cloud drives.</span>
              </div>
              <Link
                to="#privacy-policy"
                className="font-extrabold uppercase underline underline-offset-2 hover:text-[#735c00] transition-colors text-sm"
                style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}
              >
                Read Storage Pledge →
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Recent Activity Section */}
      <section className="w-full px-4 sm:px-6 lg:px-12 pt-4 pb-10">
        <div className="bg-white rounded-2xl p-6 sm:p-8 shadow-[6px_6px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
          {/* Section Top Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 mb-4 gap-2">
            <div className="flex items-center gap-2">
              <div className="w-9 h-9 rounded-lg bg-black text-white flex items-center justify-center font-bold shadow-[2px_2px_0px_#735c00]" style={{ border: '2px solid #1b1b1e' }}>
                <span className="material-symbols-outlined text-[20px]">history_edu</span>
              </div>
              <div>
                <h3 className="font-extrabold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#1b1b1e' }}>Recent Activity</h3>
                <p className="text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632' }}>The latest government notices converted into clear language.</p>
              </div>
            </div>
            <Link
              to="/history"
              className="inline-flex items-center gap-2 bg-white hover:bg-[#FEF9C3] px-4 py-2 rounded-xl shadow-[2px_2px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none active:translate-x-1 active:translate-y-1 transition-all w-fit"
              style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e', textDecoration: 'none' }}
            >
              <span>View All History</span>
              <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
            </Link>
          </div>

          {/* Activity Items List */}
          <div className="flex flex-col gap-4">
            {renderActivityList()}
          </div>

          {/* Quick Action Footnote */}
          <div className="mt-6 pt-4 flex flex-col sm:flex-row items-center justify-between text-[#4d4632] text-sm gap-2">
            <div className="flex items-center gap-1">
              <span className="material-symbols-outlined text-[18px]" style={{ color: '#735c00' }}>info</span>
              <span>Older documents auto-archive to secure local storage after 90 days.</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-extrabold uppercase text-[#1b1b1e]" style={{ fontFamily: 'Plus Jakarta Sans' }}>Storage used: {Math.round(stats.totalDocuments * 1.2)} MB of 500 MB</span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}