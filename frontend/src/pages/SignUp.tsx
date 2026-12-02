import { useState, type FormEvent, type ChangeEvent, useEffect } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

interface FormData {
  fullName: string;
  email: string;
  password: string;
  confirmPassword: string;
  terms: boolean;
}

interface FormErrors {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
  terms?: string;
  general?: string;
}

interface PasswordStrength {
  score: number;
  label: string;
}

export function SignUp() {
  const navigate = useNavigate();
  const location = useLocation();
  const { register, checkPasswordStrength, isAuthenticated } = useAuth();

  // Get the redirect target from location state (set by ProtectedRoute)
  const from = (location.state as { from?: Location })?.from?.pathname || '/';

  // If already authenticated, redirect to homepage
  useEffect(() => {
    if (isAuthenticated) {
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, navigate, from]);

  const [formData, setFormData] = useState<FormData>({
    fullName: '',
    email: '',
    password: '',
    confirmPassword: '',
    terms: false,
  });

  const [errors, setErrors] = useState<FormErrors>({});
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [passwordStrength, setPasswordStrength] = useState<PasswordStrength>({ score: 0, label: '' });
  const [passwordRequirements, setPasswordRequirements] = useState({
    length: false,
    uppercase: false,
    lowercase: false,
    number: false,
    special: false,
  });

  const validateField = (name: string, value: string): string | undefined => {
    switch (name) {
      case 'fullName':
        if (!value.trim()) return 'Full name is required';
        if (value.trim().length < 2) return 'Full name must be at least 2 characters';
        return undefined;
      case 'email':
        if (!value.trim()) return 'Email is required';
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return 'Please enter a valid email address';
        return undefined;
      case 'password':
        if (!value) return 'Password is required';
        if (value.length < 8) return 'Password must be at least 8 characters';
        return undefined;
      case 'confirmPassword':
        if (!value) return 'Please confirm your password';
        if (value !== formData.password) return 'Passwords do not match';
        return undefined;
      case 'terms':
        if (!value) return 'You must accept the terms and conditions';
        return undefined;
      default:
        return undefined;
    }
  };

  const updatePasswordRequirements = (password: string) => {
    setPasswordRequirements({
      length: password.length >= 8,
      uppercase: /[A-Z]/.test(password),
      lowercase: /[a-z]/.test(password),
      number: /[0-9]/.test(password),
      special: /[^A-Za-z0-9]/.test(password),
    });
  };

  const handleChange = async (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value, type } = e.target;
    const checked = (e.target as HTMLInputElement).checked;

    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));

    // Clear field error on change
    if (errors[name as keyof FormErrors]) {
      setErrors(prev => ({ ...prev, [name]: undefined }));
    }

    // Validate field on blur (handled by onBlur)
    if (name === 'password') {
      updatePasswordRequirements(value);
      const strength = await checkPasswordStrength(value);
      setPasswordStrength(strength);
    }
  };

  const handleBlur = (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value, type } = e.target;
    const checked = (e.target as HTMLInputElement).checked;
    const error = validateField(name, type === 'checkbox' ? String(checked) : value);
    if (error) {
      setErrors(prev => ({ ...prev, [name]: error }));
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    // Validate all fields
    const newErrors: FormErrors = {};
    Object.keys(formData).forEach(key => {
      const value = formData[key as keyof FormData];
      const error = validateField(key, typeof value === 'boolean' ? String(value) : value);
      if (error) newErrors[key as keyof FormErrors] = error;
    });

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    setIsLoading(true);
    setErrors({});

    try {
      await register(
        formData.fullName,
        formData.email,
        formData.password,
        formData.confirmPassword
      );
      navigate(from, { replace: true });
    } catch (err: any) {
      setErrors({ general: err.message || 'Registration failed. Please try again.' });
    } finally {
      setIsLoading(false);
    }
  };

  const passwordInputType = showPassword ? 'text' : 'password';
  const confirmPasswordInputType = showConfirmPassword ? 'text' : 'password';

  const requirementItems = [
    { met: passwordRequirements.length, label: 'At least 8 characters' },
    { met: passwordRequirements.uppercase, label: 'One uppercase letter' },
    { met: passwordRequirements.lowercase, label: 'One lowercase letter' },
    { met: passwordRequirements.number, label: 'One number' },
    { met: passwordRequirements.special, label: 'One special character' },
  ];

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
          <span className="material-symbols-outlined text-base font-bold" style={{ fontVariationSettings: "'FILL' 1", color: '#735c00' }}>how_to_reg</span>
          <span className="font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>NEW CITIZEN ONBOARDING</span>
        </div>
        <div className="flex items-center space-x-1.5 bg-white px-3 py-1.5 rounded-lg shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
          <span className="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" style={{ border: '1px solid #1b1b1e' }} />
          <span className="font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Systems Normal</span>
        </div>
      </div>

      {/* Main Card Container */}
      <div className="relative w-full max-w-xl bg-white rounded-xl z-10 transition-all duration-200" style={{ border: '3px solid #1b1b1e', boxShadow: '8px 8px 0px #1b1b1e' }}>
        {/* Card Top Color Accent Ribbon */}
        <div className="w-full h-2.5 rounded-t-[9px]" style={{ backgroundColor: '#FACC15', borderBottom: '3px solid #1b1b1e' }} />
        <div className="p-6 sm:p-10 flex flex-col space-y-6">
          {/* Header Block */}
          <div className="flex flex-col space-y-3">
            {/* Main Heading */}
            <h1 className="font-extrabold tracking-tight leading-none" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(2rem, 5vw, 2.5rem)', lineHeight: '1.1', color: '#1b1b1e' }}>
              Create Your Saral Account
            </h1>
            {/* Supporting Text */}
            <p className="font-medium leading-relaxed" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.6', color: '#4d4632' }}>
              Save your documents, revisit your simplified content, and keep everything in one place.
            </p>
          </div>

          {/* Registration Form */}
          <form onSubmit={handleSubmit} className="flex flex-col gap-5" noValidate>
            {/* Field: Full Name */}
            <div className="flex flex-col gap-1.5">
              <label className="font-bold uppercase tracking-wide flex items-center justify-between" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="fullName">
                <span>Full Legal Name</span>
                <span className="text-xs font-normal" style={{ color: '#4d4632' }}>Required</span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none text-xl" style={{ color: '#4d4632' }}>badge</span>
                <input
                  className="w-full bg-white text-[#1b1b1e] pl-11 pr-4 py-3 rounded-xl focus:outline-none transition-colors"
                  id="fullName"
                  name="fullName"
                  placeholder="Enter your full name"
                  required
                  value={formData.fullName}
                  onChange={handleChange}
                  onBlur={handleBlur}
                  disabled={isLoading}
                  style={{
                    fontFamily: 'Plus Jakarta Sans',
                    fontSize: '1rem',
                    lineHeight: '1.5',
                    border: '2px solid #1b1b1e',
                    backgroundColor: errors.fullName ? '#fff0f0' : 'white',
                  }}
                  type="text"
                />
              </div>
              {errors.fullName && <p className="text-xs text-red-600" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.fullName}</p>}
            </div>

            {/* Field: Email Address */}
            <div className="flex flex-col gap-1.5">
              <label className="font-bold uppercase tracking-wide flex items-center justify-between" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="email">
                <span>Email Address</span>
                <span className="text-xs font-normal" style={{ color: '#4d4632' }}>Official or personal</span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none text-xl" style={{ color: '#4d4632' }}>alternate_email</span>
                <input
                  className="w-full bg-white text-[#1b1b1e] pl-11 pr-4 py-3 rounded-xl focus:outline-none transition-colors"
                  id="email"
                  name="email"
                  placeholder="name@example.com"
                  required
                  value={formData.email}
                  onChange={handleChange}
                  onBlur={handleBlur}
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

            {/* Field: Password */}
            <div className="flex flex-col gap-1.5">
              <label className="font-bold uppercase tracking-wide flex items-center justify-between" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="password">
                <span>Secure Password</span>
                <span className="text-xs font-bold uppercase tracking-wider" style={{ color: '#735c00' }}>{passwordStrength.label || 'Strength'}</span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none text-xl" style={{ color: '#4d4632' }}>lock</span>
                <input
                  className="w-full bg-white text-[#1b1b1e] pl-11 pr-12 py-3 rounded-xl focus:outline-none transition-colors"
                  id="password"
                  name="password"
                  placeholder="Create strong password"
                  required
                  value={formData.password}
                  onChange={handleChange}
                  onBlur={handleBlur}
                  disabled={isLoading}
                  style={{
                    fontFamily: 'Plus Jakarta Sans',
                    fontSize: '1rem',
                    lineHeight: '1.5',
                    border: '2px solid #1b1b1e',
                    backgroundColor: errors.password ? '#fff0f0' : 'white',
                  }}
                  type={passwordInputType}
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  className="absolute right-3.5 p-1 flex items-center justify-center transition-transform active:scale-90"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="Toggle password visibility"
                  style={{ color: '#1b1b1e' }}
                >
                  <span className="material-symbols-outlined text-xl">{showPassword ? 'visibility_off' : 'visibility'}</span>
                </button>
              </div>

              {/* 4-bar Password Strength Indicator */}
              <div aria-label="Password strength meter" className="grid grid-cols-4 gap-2 mt-1.5" role="progressbar" aria-valuenow={passwordStrength.score} aria-valuemin={0} aria-valuemax={4}>
                {[1, 2, 3, 4].map(level => (
                  <div
                    key={level}
                    className="h-2 rounded-full transition-colors"
                    style={{
                      backgroundColor: level <= passwordStrength.score ? '#735c00' : '#e4e1e5',
                    }}
                    title={`Level ${level} ${level <= passwordStrength.score ? 'met' : 'not met'}`}
                  />
                ))}
              </div>

              {/* Password Checklist Requirements */}
              <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 mt-1 pt-1">
                {requirementItems.map((req, idx) => (
                  <div key={idx} className="flex items-center gap-1.5" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.75rem', lineHeight: '1rem', color: '#1b1b1e' }}>
                    <span className="material-symbols-outlined text-base font-bold" style={{
                      fontVariationSettings: "'wght' 700",
                      color: req.met ? '#735c00' : '#4d4632',
                    }}>
                      {req.met ? 'check_circle' : 'radio_button_unchecked'}
                    </span>
                    <span style={{ opacity: req.met ? 1 : 0.5 }}>{req.label}</span>
                  </div>
                ))}
              </div>
              {errors.password && <p className="text-xs text-red-600" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.password}</p>}
            </div>

            {/* Field: Confirm Password */}
            <div className="flex flex-col gap-1.5">
              <label className="font-bold uppercase tracking-wide" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem', color: '#1b1b1e' }} htmlFor="confirmPassword">
                Confirm Password
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined absolute left-3.5 pointer-events-none text-xl" style={{ color: '#4d4632' }}>shield_lock</span>
                <input
                  className="w-full bg-white text-[#1b1b1e] pl-11 pr-12 py-3 rounded-xl focus:outline-none transition-colors"
                  id="confirmPassword"
                  name="confirmPassword"
                  placeholder="Re-enter password"
                  required
                  value={formData.confirmPassword}
                  onChange={handleChange}
                  onBlur={handleBlur}
                  disabled={isLoading}
                  style={{
                    fontFamily: 'Plus Jakarta Sans',
                    fontSize: '1rem',
                    lineHeight: '1.5',
                    border: '2px solid #1b1b1e',
                    backgroundColor: errors.confirmPassword ? '#fff0f0' : 'white',
                  }}
                  type={confirmPasswordInputType}
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  className="absolute right-3.5 p-1 flex items-center justify-center transition-transform active:scale-90"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  aria-label="Toggle password visibility"
                  style={{ color: '#1b1b1e' }}
                >
                  <span className="material-symbols-outlined text-xl">{showConfirmPassword ? 'visibility_off' : 'visibility'}</span>
                </button>
              </div>
              {errors.confirmPassword && <p className="text-xs text-red-600" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.confirmPassword}</p>}
            </div>

            {/* Checkbox: Terms Agreement */}
            <div className="mt-2">
              <label className="flex items-start gap-3 cursor-pointer select-none group">
                <div className="relative flex items-center mt-0.5">
                  <input
                    className="sr-only peer"
                    id="termsCheckbox"
                    name="terms"
                    required
                    type="checkbox"
                    checked={formData.terms}
                    onChange={(e) => {
                      setFormData(prev => ({ ...prev, terms: e.target.checked }));
                      if (errors.terms) setErrors(prev => ({ ...prev, terms: undefined }));
                    }}
                  />
                  <div className="w-5 h-5 rounded bg-white flex items-center justify-center transition-all peer-checked:bg-[#FACC15] peer-focus:outline-none" style={{ border: '2px solid #1b1b1e' }}>
                    <span className="material-symbols-outlined text-base font-extrabold hidden peer-checked:block" style={{ fontVariationSettings: "'wght' 700", color: '#1b1b1e' }}>check</span>
                  </div>
                </div>
                <span className="leading-snug" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', lineHeight: '1.25rem', color: '#4d4632' }}>
                  I agree to Saral's
                  <a className="font-bold underline decoration-2 underline-offset-2 hover:bg-[#FEF9C3] px-1 py-0.5 rounded transition-colors" href="#terms" style={{ color: '#1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem' }}>
                    Terms of Service
                  </a>
                  and
                  <a className="font-bold underline decoration-2 underline-offset-2 hover:bg-[#FEF9C3] px-1 py-0.5 rounded transition-colors" href="#privacy" style={{ color: '#1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.8125rem', lineHeight: '1rem' }}>
                    Privacy Policy
                  </a>.
                </span>
              </label>
              {errors.terms && <p className="text-xs text-red-600 mt-1" style={{ fontFamily: 'Plus Jakarta Sans' }}>{errors.terms}</p>}
            </div>

            {/* General Error */}
            {errors.general && (
              <div className="p-3 bg-red-50 border-2 border-red-500 rounded-lg text-red-700 text-sm" style={{ fontFamily: 'Plus Jakarta Sans' }}>
                {errors.general}
              </div>
            )}

            {/* Submit Action Button */}
            <button
              className="w-full bg-black text-white font-bold py-3.5 px-6 rounded-xl flex items-center justify-center gap-2 transition-all mt-3 active:translate-x-[2px] active:translate-y-[2px] disabled:opacity-50 disabled:cursor-not-allowed"
              type="submit"
              disabled={isLoading}
              style={{ border: '2px solid #1b1b1e', boxShadow: '3px 3px 0px #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.5' }}
            >
              {isLoading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Creating Account...
                </>
              ) : (
                <>
                  <span>Create Account</span>
                  <span className="material-symbols-outlined text-lg">arrow_forward</span>
                </>
              )}
            </button>

            {/* Editorial Divider */}
            <div className="flex items-center gap-3 my-1">
              <div className="h-0.5 flex-1 bg-black/20" />
              <span className="font-extrabold uppercase tracking-widest px-1 py-0.5 rounded text-xs bg-white" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>OR</span>
              <div className="h-0.5 flex-1 bg-black/20" />
            </div>

            {/* Secondary: Google Sign Up Button */}
            <button
              className="w-full bg-white text-[#1b1b1e] font-bold py-3 px-6 rounded-xl flex items-center justify-center gap-3 transition-all hover:bg-[#f6f2f7] active:translate-x-[1px] active:translate-y-[1px] disabled:opacity-50"
              type="button"
              disabled={isLoading}
              style={{ border: '2px solid #1b1b1e', boxShadow: '3px 3px 0px #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.5' }}
            >
              <svg aria-hidden="true" className="w-5 h-5 flex-shrink-0" viewBox="0 0 24 24">
                <path d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.66-5.17 3.66-9.17z" fill="#4285F4" />
                <path d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.26 21.4 7.34 24 12 24z" fill="#34A853" />
                <path d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.98 0 12s.45 3.82 1.25 5.42l4.03-3.15z" fill="#FBBC05" />
                <path d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.34 0 3.26 2.6 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z" fill="#EA4335" />
              </svg>
              <span>Sign up with Google</span>
            </button>

            {/* Card Footer Navigation */}
            <div className="mt-4 pt-4 text-center border-t border-[#e4e1e5] flex items-center justify-center gap-1.5">
              <span style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.5', color: '#4d4632' }}>Already have an account?</span>
              <Link
                to="/login"
                className="font-bold underline decoration-2 underline-offset-4 hover:bg-[#FEF9C3] px-1 py-0.5 rounded transition-colors"
                style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.5', color: '#1b1b1e' }}
              >
                Log in
              </Link>
            </div>
          </form>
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