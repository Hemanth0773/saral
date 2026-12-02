import { useState, useRef, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { History, UserRound, LogOut } from 'lucide-react';

export default function Navbar() {
  const { user, isAuthenticated, logout, isLoading } = useAuth();
  const location = useLocation();
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleLogout = async () => {
    try {
      await logout();
      setIsMenuOpen(false);
    } catch (err) {
      console.error('Logout failed:', err);
    }
  };

  const getInitials = (name: string) => {
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  };

  // Show loading state while auth is initializing
  if (isLoading) {
    return (
      <header className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-4 sm:py-5 flex items-center justify-between">
        <Link
          to="/"
          aria-label="Saral Home"
          className="group flex shrink-0 items-center gap-1 text-[1.8rem] font-extrabold tracking-tight transition-transform duration-200 active:scale-95"
          style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e', textDecoration: 'none' }}
        >
          <span className="group-hover:tracking-normal transition-all">Saral</span>
          <span className="w-2.5 h-2.5 rounded-full bg-[#735c00] inline-block ml-0.5 group-hover:scale-125 transition-transform" />
        </Link>
        <nav aria-label="Main Navigation" className="flex shrink-0 items-center gap-2 sm:gap-4 lg:gap-6">
          <div className="w-9 h-9 sm:w-10 sm:h-10 shrink-0 rounded-full bg-[#f6f2f7] animate-pulse" style={{ border: '2px solid #1b1b1e' }} />
        </nav>
      </header>
    );
  }

  const isHomePage = location.pathname === '/';

  return (
    <header className={`w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-12 py-4 sm:py-5 flex items-center justify-between transition-all duration-200 ${isScrolled ? 'bg-white/95 backdrop-blur-sm shadow-[0_2px_8px_rgba(27,27,30,0.1)]' : 'bg-transparent'}`} style={{ borderBottom: isScrolled ? '2px solid #1b1b1e' : 'none' }}>
      <Link
        to="/"
        aria-label="Saral Home"
        className="group flex shrink-0 items-center gap-1 text-[1.8rem] font-extrabold tracking-tight transition-transform duration-200 active:scale-95"
        style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e', textDecoration: 'none' }}
      >
        <span className="group-hover:tracking-normal transition-all">Saral</span>
        <span className="w-2.5 h-2.5 rounded-full bg-[#735c00] inline-block ml-0.5 group-hover:scale-125 transition-transform" />
      </Link>

      <nav aria-label="Main Navigation" className="flex shrink-0 items-center gap-2 sm:gap-4 lg:gap-6">
        {/* Always show authenticated user menu when logged in, regardless of page */}
        {isAuthenticated ? (
          <div className="relative" ref={menuRef}>
            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              aria-label="User Profile"
              aria-expanded={isMenuOpen}
              className="w-9 h-9 sm:w-10 sm:h-10 shrink-0 rounded-full bg-white flex items-center justify-center hover:bg-[#f6f2f7] transition-colors cursor-pointer"
              style={{ border: '2px solid #1b1b1e', boxShadow: '2px 2px 0px #1b1b1e' }}
            >
              <span className="font-extrabold text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>
                {getInitials(user?.full_name || 'U')}
              </span>
            </button>

            {isMenuOpen && (
              <div className="absolute right-0 mt-2 w-56 bg-white rounded-xl shadow-[8px_8px_0px_#1b1b1e] py-2 z-50 animate-in fade-in-95" style={{ border: '3px solid #1b1b1e', boxShadow: '8px 8px 0px #1b1b1e' }}>
                <div className="px-4 py-3 border-b border-[#e4e1e5]">
                  <p className="font-extrabold text-sm truncate" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>{user?.full_name}</p>
                  <p className="font-sm text-xs text-[#4d4632] truncate" style={{ fontFamily: 'Plus Jakarta Sans' }}>{user?.email}</p>
                </div>
                <Link
                  to="/history"
                  className="flex items-center gap-3 px-4 py-2.5 text-[#1b1b1e] hover:bg-[#FEF9C3] font-bold text-sm"
                  style={{ fontFamily: 'Plus Jakarta Sans' }}
                  onClick={() => setIsMenuOpen(false)}
                >
                  <History className="w-5 h-5" />
                  My History
                </Link>
                <Link
                  to="/edit-profile"
                  className="flex items-center gap-3 px-4 py-2.5 text-[#1b1b1e] hover:bg-[#FEF9C3] font-bold text-sm"
                  style={{ fontFamily: 'Plus Jakarta Sans' }}
                  onClick={() => setIsMenuOpen(false)}
                >
                  <UserRound className="w-5 h-5" />
                  Edit Profile
                </Link>
                <div className="border-t border-[#e4e1e5] my-2" />
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-3 px-4 py-2.5 text-red-600 hover:bg-red-50 font-bold text-sm w-full text-left"
                  style={{ fontFamily: 'Plus Jakarta Sans' }}
                >
                  <LogOut className="w-5 h-5" />
                  Log Out
                </button>
              </div>
            )}
          </div>
        ) : (
          // Not authenticated - show appropriate nav based on page
          <>
            {isHomePage ? (
              <>
                <a className="hidden md:inline-block text-sm font-bold hover:underline transition-all underline-offset-4 decoration-2" href="#how-it-works" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e', textDecoration: 'none' }}>
                  How It Works
                </a>
                <button
                  aria-label="Go to audio playback"
                  className="bg-white hover:bg-[#f6f2f7] text-xs font-bold px-2.5 sm:px-3.5 py-2 rounded-full flex shrink-0 items-center gap-1.5 cursor-pointer"
                  onClick={() => document.getElementById('audio-playback')?.scrollIntoView({ behavior: 'smooth' })}
                  type="button"
                  style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', boxShadow: '2px 2px 0px #1b1b1e' }}
                >
                  <svg className="w-4 h-4 shrink-0" fill="none" stroke="currentColor" strokeWidth="2.2" viewBox="0 0 24 24">
                    <path d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" strokeLinecap="round" strokeLinejoin="round" stroke="#1b1b1e" />
                  </svg>
                  <span className="shrink-0">TTS</span>
                </button>
                <button
                  aria-label="Go to translation"
                  className="bg-white hover:bg-[#f6f2f7] text-xs font-bold px-2.5 sm:px-3.5 py-2 rounded-full flex shrink-0 items-center gap-1.5 cursor-pointer"
                  onClick={() => document.getElementById('translation')?.scrollIntoView({ behavior: 'smooth' })}
                  type="button"
                  style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', boxShadow: '2px 2px 0px #1b1b1e' }}
                >
                  <span className="shrink-0">Translate</span>
                </button>
                <Link
                  to="/signup"
                  className="bg-black text-white hover:bg-[#303030] text-xs sm:text-sm font-bold px-4 sm:px-6 py-2 sm:py-2.5 rounded-full shrink-0 inline-block"
                  style={{ border: '2px solid #1b1b1e', boxShadow: '2px 2px 0px #1b1b1e', fontFamily: 'Plus Jakarta Sans', textDecoration: 'none' }}
                >
                  Get Started
                </Link>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="bg-white hover:bg-[#f6f2f7] text-xs sm:text-sm font-bold px-4 py-2 rounded-full shrink-0"
                  style={{ border: '2px solid #1b1b1e', boxShadow: '2px 2px 0px #1b1b1e', fontFamily: 'Plus Jakarta Sans', textDecoration: 'none', color: '#1b1b1e' }}
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  className="bg-black text-white hover:bg-[#303030] text-xs sm:text-sm font-bold px-4 sm:px-6 py-2 rounded-full shrink-0"
                  style={{ border: '2px solid #1b1b1e', boxShadow: '2px 2px 0px #1b1b1e', fontFamily: 'Plus Jakarta Sans', textDecoration: 'none' }}
                >
                  Get Started
                </Link>
              </>
            )}
          </>
        )}
      </nav>
    </header>
  );
}