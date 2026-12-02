import { useState, type FormEvent, type ChangeEvent, useEffect } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

interface FormData {
  email: string;
  password: string;
  rememberMe: boolean;
}

interface FormErrors {
  email?: string;
  password?: string;
  general?: string;
}

export function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated } = useAuth();

  // Get the redirect target from location state (set by ProtectedRoute)
  const from = (location.state as { from?: Location })?.from?.pathname || '/';

  // If already authenticated, redirect to homepage
  useEffect(() => {
    if (isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, from]);

  const [formData, setFormData] = useState<FormData>({
    email: '',
    password: '',
    rememberMe: false,
  });

  const [errors, setErrors] = useState<FormErrors>({});
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const validateField = (name: string, value: string): string | undefined => {
    switch (name) {
      case 'email':
        if (!value.trim()) return 'Email is required';
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return 'Please enter a valid email address';
        return undefined;
      case 'password':
        if (!value) return 'Password is required';
        return undefined;
      default:
        return undefined;
    }
  };

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const { name, value, type } = e.target;
    const checked = type === 'checkbox' ? e.target.checked : undefined;

    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));

    if (errors[name as keyof FormErrors]) {
      setErrors(prev => ({ ...prev, [name]: undefined }));
    }
  };

  const handleBlur = (e: ChangeEvent<HTMLInputElement>) => {
    const { name, value, type } = e.target;
    const checked = type === 'checkbox' ? e.target.checked : undefined;
    const error = validateField(name, type === 'checkbox' ? String(checked) : value);
    if (error) {
      setErrors(prev => ({ ...prev, [name]: error }));
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    const newErrors: FormErrors = {};
    Object.keys(formData).forEach(key => {
      if (key !== 'rememberMe') {
        const value = formData[key as keyof FormData];
        const error = validateField(key, value as string);
        if (error) newErrors[key as keyof FormErrors] = error;
      }
    });

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    setIsLoading(true);
    setErrors({});

    try {
      await login(formData.email, formData.password, formData.rememberMe);
      navigate(from, { replace: true });
    } catch (err: any) {
      setErrors({ general: err.message || 'Login failed. Please check your credentials.' });
    } finally {
      setIsLoading(false);
    }
  };

  const passwordInputType = showPassword ? 'text' : 'password';

  return (
    <div className="w-full py-10 px-4 sm:px-6 lg:px-8 flex flex-col items-center justify-center relative overflow-hidden min-h-screen bg-[#F9C915]">
      {/* Ambient Neo-Brutalist Grid Pattern & Accents */}
      <div className="absolute inset-0 pointer-events-none opacity-10 flex items-center justify-center">
        <svg className="w-full h-full" height="100%" width="100%" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <pattern height="48" id="saral-grid" patternUnits="userSpaceOnUse" width="48">
              <path d="M 48 0 L 0 0 0 48" fill="none" stroke="#1b1b1e" strokeWidth="1.5" />
              <circle cx="24" cy="24" fill="#1b1b1e" r="1.5" />
            </pattern>
          </defs>
          <rect fill="url(#saral-grid)" height="100%" width="100%" />
        </svg>
      </div>

      {/* Architectural Monogram / Watermark Accent Behind Main Card */}
      <div className="absolute -top-12 -left-8 select-none pointer-events-none opacity-15 hidden md:block">
        <span className="font-extrabold uppercase tracking-tighter text-9xl" style={{ fontFamily: 'Plus Jakarta Sans', color: '#FACC15' }}>SARAL</span>
      </div>

      {/* Floating Civic Trust Seal (Top Right Offset) */}
      <div className="max-w-md w-full flex justify-between items-center mb-4 z-10">
        <div className="flex items-center space-x-2 bg-white px-3 py-1.5 rounded-lg shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
          <span className="material-symbols-outlined text-base font-bold" style={{ fontVariationSettings: "'FILL' 1", color: '#735c00' }}>assured_workload</span>
          <span className="font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Official Portal v2.4</span>
        </div>
        <div className="flex items-center space-x-1.5 bg-white px-3 py-1.5 rounded-lg shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
          <span className="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" style={{ border: '1px solid #1b1b1e' }} />
          <span className="font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Systems Normal</span>
        </div>
      </div>

      {/* Main Card Container */}
      <div className="relative w-full max-w-[480px] bg-white rounded-xl z-10 transition-all duration-200" style={{ border: '3px solid #1b1b1e', boxShadow: '8px 8px 0px #1b1b1e' }}>
        {/* Card Top Color Accent Ribbon */}
        <div className="w-full h-2.5 bg-[#FACC15] rounded-t-[9px]" style={{ borderBottom: '3px solid #1b1b1e' }} />
        <div className="p-6 sm:p-8 md:p-10 flex flex-col space-y-6">
          {/* Header Block */}
          <div className="flex flex-col space-y-3">
            {/* Eyebrow Tag */}
            <div className="self-start">
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full" style={{ 
                fontFamily: 'Plus Jakarta Sans', 
                fontSize: '0.75rem', 
                lineHeight: '1rem',
                color: '#1b1b1e',
                backgroundColor: '#FEF9C3',
                border: '2px solid #1b1b1e',
                boxShadow: '1.5px 1.5px 0px #1b1b1e'
              }}>
                <span className="material-symbols-outlined text-xs leading-none" style={{ fontVariationSettings: "'FILL' 1" }}>shield</span>
                <span>SECURE CITIZEN ACCESS</span>
              </span>
            </div>
            {/* Main Heading */}
            <h1 className="font-extrabold tracking-tight leading-none" style={{ 
              fontFamily: 'Plus Jakarta Sans', 
              fontSize: 'clamp(2rem, 5vw, 2.5rem)', 
              lineHeight: '1.1', 
              color: '#1b1b1e' 
            }}>
              Welcome Back!
            </h1>
            {/* Supporting Text */}
            <p className="font-medium" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.6', color: '#4d4632' }}>
              Your simplified documents are waiting for you.
            </p>
          </div>

          {/* Form Elements */}
          <form onSubmit={handleSubmit} className="flex flex-col space-y-5" noValidate>
            {/* Email Input Group */}
            <div className="flex flex-col space-y-1.5">
              <label className="font-bold uppercase tracking-wide flex items-center justify-between" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="email-address">
                <span>Citizen Email ID</span>
                <span className="text-xs font-normal" style={{ color: '#4d4632' }}>Required</span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none select-none text-xl" style={{ color: '#4d4632' }}>mail</span>
                <input
                  className="w-full pl-11 pr-4 py-3 bg-white text-[#1b1b1e] rounded-xl transition duration-150 outline-none focus:outline-none"
                  id="email-address"
                  name="email"
                  placeholder="ananya.rao@example.com"
                  required
                  value={formData.email}
                  onChange={handleChange}
                  onBlur={(e) => {
                    handleBlur(e);
                    e.target.style.boxShadow = 'none';
                  }}
                  onFocus={(e) => {
                    e.target.style.boxShadow = '3px 3px 0px #1b1b1e';
                    e.target.style.backgroundColor = '#ffffff';
                  }}
                  disabled={isLoading}
                  style={{
                    fontFamily: 'Plus Jakarta Sans',
                    fontSize: '1rem',
                    lineHeight: '1.5',
                    border: '2px solid #1b1b1e',
                    backgroundColor: errors.email ? '#fff0f0' : 'white',
                  }}
                  type="email"
                  autoComplete="email"
                />
              </div>
              {errors.email && <p className="text-xs text-red-600" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.email}</p>}
            </div>

            {/* Password Input Group */}
            <div className="flex flex-col space-y-1.5">
              <label className="font-bold uppercase tracking-wide flex items-center justify-between" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="password-field">
                <span>Secure Password</span>
                <span className="text-xs font-normal" style={{ color: '#4d4632' }}>Masked</span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none select-none text-xl" style={{ color: '#4d4632' }}>lock</span>
                <input
                  className="w-full pl-11 pr-12 py-3 bg-white text-[#1b1b1e] rounded-xl transition duration-150 outline-none focus:outline-none tracking-wider"
                  id="password-field"
                  name="password"
                  placeholder="••••••••••••"
                  required
                  value={formData.password}
                  onChange={handleChange}
                  onBlur={(e) => {
                    handleBlur(e);
                    e.target.style.boxShadow = 'none';
                  }}
                  onFocus={(e) => {
                    e.target.style.boxShadow = '3px 3px 0px #1b1b1e';
                    e.target.style.backgroundColor = '#ffffff';
                  }}
                  disabled={isLoading}
                  style={{
                    fontFamily: 'Plus Jakarta Sans',
                    fontSize: '1rem',
                    lineHeight: '1.5',
                    border: '2px solid #1b1b1e',
                    backgroundColor: errors.password ? '#fff0f0' : 'white',
                  }}
                  type={passwordInputType}
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  className="absolute right-2.5 p-1.5 rounded-lg transition-colors duration-150 focus:outline-none flex items-center justify-center"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="Toggle password visibility"
                  style={{ color: '#1b1b1e', backgroundColor: 'transparent' }}
                >
                  <span className="material-symbols-outlined text-xl" id="pwd-icon">{showPassword ? 'visibility_off' : 'visibility'}</span>
                </button>
              </div>
              {errors.password && <p className="text-xs text-red-600" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.password}</p>}
            </div>

            {/* Options Row: Remember Me & Forgot Password */}
            <div className="flex items-center justify-between pt-1 select-none">
              <label className="relative flex items-center space-x-2.5 cursor-pointer group">
                <input
                  className="peer sr-only"
                  id="remember-me-checkbox"
                  type="checkbox"
                  checked={formData.rememberMe}
                  onChange={(e) => setFormData(prev => ({ ...prev, rememberMe: e.target.checked }))}
                />
                <div className="w-5 h-5 rounded flex items-center justify-center bg-white transition-all duration-150 peer-checked:bg-[#FACC15]" style={{ border: '2px solid #1b1b1e' }}>
                  <span className="material-symbols-outlined text-base font-extrabold hidden peer-checked:block" style={{ fontVariationSettings: "'wght' 700", color: '#1b1b1e' }}>check</span>
                </div>
                <span className="group-hover:text-black" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }}>Remember me</span>
              </label>
              <Link
                to="#forgot"
                className="font-bold hover:text-black underline decoration-2 underline-offset-4 transition-all"
                style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }}
              >
                Forgot password?
              </Link>
            </div>

            {/* General Error */}
            {errors.general && (
              <div className="p-3 bg-red-50 border-2 border-red-500 rounded-lg text-red-700 text-sm" style={{ fontFamily: 'Plus Jakarta Sans' }}>
                {errors.general}
              </div>
            )}

            {/* Primary CTA Button */}
            <button
              className="w-full py-3.5 px-6 rounded-xl font-bold tracking-wide flex items-center justify-center space-x-2 cursor-pointer transition-all duration-150 select-none active:translate-x-[2px] active:translate-y-[2px] disabled:opacity-50 disabled:cursor-not-allowed"
              type="submit"
              disabled={isLoading}
              style={{
                border: '3px solid #1b1b1e',
                boxShadow: '4px 4px 0px #1b1b1e',
                backgroundColor: '#1b1b1e',
                color: '#FACC15',
                fontFamily: 'Plus Jakarta Sans',
                fontSize: '1rem',
                lineHeight: '1.5',
              }}
              onMouseDown={(e) => {
                e.currentTarget.style.transform = 'translate(2px, 2px)';
                e.currentTarget.style.boxShadow = '2px 2px 0px #1b1b1e';
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = 'translate(-2px, -2px)';
                e.currentTarget.style.boxShadow = '6px 6px 0px #1b1b1e';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = 'translate(0px, 0px)';
                e.currentTarget.style.boxShadow = '4px 4px 0px #1b1b1e';
              }}
              onMouseUp={(e) => {
                e.currentTarget.style.transform = 'translate(-2px, -2px)';
                e.currentTarget.style.boxShadow = '6px 6px 0px #1b1b1e';
              }}
            >
              {isLoading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-[#FACC15]" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span>Signing In...</span>
                </>
              ) : (
                <>
                  <span>Log In to Saral</span>
                  <span className="material-symbols-outlined text-lg leading-none">arrow_forward</span>
                </>
              )}
            </button>
          </form>

          {/* Divider with tactile Pill Badge */}
          <div className="relative flex items-center justify-center pt-2 pb-1">
            <div className="w-full" style={{ borderTop: '2px solid #1b1b1e' }} />
            <div className="absolute px-4 bg-white">
              <span className="inline-block px-3 py-0.5 rounded-full" style={{
                fontFamily: 'Plus Jakarta Sans',
                fontSize: '0.75rem',
                lineHeight: '1rem',
                color: '#1b1b1e',
                backgroundColor: '#e4e1e5',
                border: '1.5px solid #1b1b1e',
              }}>
                OR CONTINUE WITH
              </span>
            </div>
          </div>

          {/* Google Single Sign-On Button */}
          <button
            className="w-full py-3 px-4 rounded-xl font-bold flex items-center justify-center space-x-3 cursor-pointer transition-all duration-150 select-none active:translate-x-[2px] active:translate-y-[2px] disabled:opacity-50"
            type="button"
            disabled={isLoading}
            style={{
              border: '2px solid #1b1b1e',
              boxShadow: '3px 3px 0px #1b1b1e',
              backgroundColor: 'white',
              color: '#1b1b1e',
              fontFamily: 'Plus Jakarta Sans',
              fontSize: '1rem',
              lineHeight: '1.5',
            }}
            onMouseDown={(e) => {
              e.currentTarget.style.transform = 'translate(2px, 2px)';
              e.currentTarget.style.boxShadow = '1px 1px 0px #1b1b1e';
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translate(-1.5px, -1.5px)';
              e.currentTarget.style.boxShadow = '4.5px 4.5px 0px #1b1b1e';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translate(0px, 0px)';
              e.currentTarget.style.boxShadow = '3px 3px 0px #1b1b1e';
            }}
            onMouseUp={(e) => {
              e.currentTarget.style.transform = 'translate(-1.5px, -1.5px)';
              e.currentTarget.style.boxShadow = '4.5px 4.5px 0px #1b1b1e';
            }}
          >
            <svg aria-hidden="true" className="w-5 h-5 flex-shrink-0" viewBox="0 0 24 24">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" fill="#FBBC05" />
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" fill="#EA4335" />
            </svg>
            <span className="font-bold">Continue with Google</span>
          </button>

          {/* Footer Sign-Up Prompt */}
          <div className="pt-2 text-center">
            <p style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.5', color: '#1b1b1e' }}>
              Don't have an account?
              <Link
                to="/signup"
                className="font-bold underline decoration-[2.5px] decoration-[#1b1b1e] underline-offset-4 hover:bg-[#FEF9C3] px-1 py-0.5 rounded transition-colors duration-150"
                style={{ color: '#1b1b1e', fontFamily: 'Plus Jakarta Sans' }}
              >
                Sign up
              </Link>
            </p>
          </div>
        </div>

        {/* Card Base Accent / Micro Civic Watermark */}
        <div className="px-6 py-2.5 bg-[#f0edf1] rounded-b-[9px] flex items-center justify-between text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#4d4632', borderTop: '2px solid #1b1b1e' }}>
          <span className="flex items-center space-x-1">
            <span className="material-symbols-outlined text-sm leading-none" style={{ color: '#1b1b1e' }}>verified_user</span>
            <span className="font-bold uppercase tracking-wider" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>CITIZEN COMPLIANT</span>
          </span>
          <span className="tracking-widest font-mono" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>IN-UIDAI-READY</span>
        </div>
      </div>

      {/* Visual Trust Footer Note */}
      <div className="mt-8 z-10 max-w-md w-full text-center">
        <div className="inline-flex flex-wrap items-center justify-center gap-2 px-4 py-2 rounded-lg bg-white/80 text-[#1b1b1e] backdrop-blur-sm" style={{ border: '1.5px solid #1b1b1e', boxShadow: '2px 2px 0px #1b1b1e' }}>
          <span className="flex items-center text-xs font-semibold" style={{ fontFamily: 'Plus Jakarta Sans' }}>
            <span className="material-symbols-outlined text-sm mr-1 font-bold" style={{ color: '#1b1b1e' }}>lock</span>
            256-bit civic encryption
          </span>
          <span className="text-[#7f7660] hidden sm:inline">•</span>
          <span className="text-xs font-semibold flex items-center" style={{ fontFamily: 'Plus Jakarta Sans' }}>
            <span className="material-symbols-outlined text-sm mr-1 font-bold" style={{ color: '#1b1b1e' }}>security</span>
            Zero data retention for AI training
          </span>
        </div>
      </div>

      {/* Supplementary Brand Accessibility Badges */}
      <div className="mt-6 flex items-center justify-center space-x-6 text-[#1b1b1e] z-10">
        <div className="flex items-center space-x-1 text-xs font-bold uppercase tracking-wider opacity-80" style={{ fontFamily: 'Plus Jakarta Sans' }}>
          <span className="material-symbols-outlined text-base">language</span>
          <span>Available in 12 Regional Languages</span>
        </div>
      </div>

      {/* Font preload */}
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;700;800&display=swap" rel="stylesheet" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0" rel="stylesheet" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
    </div>
  );
}