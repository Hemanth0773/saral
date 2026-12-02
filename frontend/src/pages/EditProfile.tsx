import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

import { SUPPORTED_LANGUAGES } from '../services/languageConfig';

export function EditProfile() {
  const { user, updateProfile, changePassword } = useAuth();
  const navigate = useNavigate();

  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Personal Details
  const [fullName, setFullName] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState<string>('kn');
  const [profilePicturePreview, setProfilePicturePreview] = useState<string | null>(null);

  // Preferences (loaded from localStorage)
  const [readingLevel, setReadingLevel] = useState<'standard' | 'ultra-simple'>('standard');
  const [speechSpeed, setSpeechSpeed] = useState(1.0);
  const [highContrast, setHighContrast] = useState(false);

  // Security
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [passwordStrength, setPasswordStrength] = useState({ score: 0, label: '' });

  // Load user data and preferences on mount
  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPreferredLanguage(user.preferred_language);
      if (user.profile_picture_url) {
        setProfilePicturePreview(user.profile_picture_url);
      }
    }
    // Load preferences from localStorage
    const prefs = loadPreferences();
    setReadingLevel(prefs.readingLevel);
    setSpeechSpeed(prefs.speechSpeed);
    setHighContrast(prefs.highContrast);
  }, [user]);

  const loadPreferences = (): { readingLevel: 'standard' | 'ultra-simple'; speechSpeed: number; highContrast: boolean } => {
    try {
      const stored = localStorage.getItem('saral_user_preferences');
      if (stored) {
        return { ...defaultPreferences, ...JSON.parse(stored) };
      }
    } catch {
      // Ignore parse errors
    }
    return defaultPreferences;
  };

  const defaultPreferences = {
    readingLevel: 'standard' as 'standard' | 'ultra-simple',
    speechSpeed: 1.0,
    highContrast: false,
  };

  const savePreferences = (prefs: { readingLevel: 'standard' | 'ultra-simple'; speechSpeed: number; highContrast: boolean }) => {
    localStorage.setItem('saral_user_preferences', JSON.stringify(prefs));
  };

  const handleProfilePictureChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
        setError('Only JPG, PNG, or WebP files are allowed');
        return;
      }
      if (file.size > 4 * 1024 * 1024) {
        setError('File size must be less than 4MB');
        return;
      }
      setProfilePicturePreview(URL.createObjectURL(file));
      setError(null);
    }
  }, []);

  const handleSavePersonal = useCallback(async () => {
    setIsSaving(true);
    setError(null);
    try {
      await updateProfile({
        full_name: fullName,
        preferred_language: preferredLanguage,
      });
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      setError(err.message || 'Failed to save profile');
    } finally {
      setIsSaving(false);
    }
  }, [fullName, preferredLanguage, updateProfile]);

  const handleSavePreferences = useCallback(async () => {
    setIsSaving(true);
    setError(null);
    try {
      const prefs = { readingLevel, speechSpeed, highContrast };
      savePreferences(prefs);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      setError(err.message || 'Failed to save preferences');
    } finally {
      setIsSaving(false);
    }
  }, [readingLevel, speechSpeed, highContrast]);

  const handleChangePassword = useCallback(async () => {
    if (newPassword !== confirmNewPassword) {
      setError('New passwords do not match');
      return;
    }
    setIsSaving(true);
    setError(null);
    try {
      await changePassword(currentPassword, newPassword, confirmNewPassword);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      setError(err.message || 'Failed to change password');
    } finally {
      setIsSaving(false);
    }
  }, [currentPassword, newPassword, confirmNewPassword, changePassword]);

  const evaluatePasswordStrength = useCallback(async (pwd: string) => {
    try {
      const { checkPasswordStrength } = await import('../services/api');
      const result = await checkPasswordStrength(pwd);
      setPasswordStrength(result);
    } catch {
      // Fallback to local evaluation
      let score = 0;
      if (pwd.length >= 8) score++;
      if (/[A-Z]/.test(pwd) && /[a-z]/.test(pwd)) score++;
      if (/[0-9]/.test(pwd)) score++;
      if (/[^A-Za-z0-9]/.test(pwd)) score++;
      score = Math.min(score, 4);

      const labels = ['Very Weak', 'Weak', 'Fair', 'Strong', 'Very Strong'];
      setPasswordStrength({ score, label: labels[score] });
    }
  }, []);

  const getInitials = (name: string) => {
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  };

  if (!user) return null;

  return (
    <div className="w-full bg-[#FACC15] px-4 md:px-6 lg:px-12 py-8 min-h-[calc(100vh-5rem)]">
      {/* Header Block */}
      <div className="max-w-4xl mx-auto mb-6">
        <div className="inline-flex items-center gap-2 bg-white px-3 py-1 rounded-full shadow-md mb-2" style={{ border: '2px solid #1b1b1e' }}>
          <span className="material-symbols-outlined text-[18px]" style={{ color: '#735c00' }}>manage_accounts</span>
          <span className="font-bold uppercase tracking-wider text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}>Configuration Hub</span>
        </div>
        <h1 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(1.5rem, 3vw, 2rem)', color: '#1b1b1e' }}>
          Account & Profile Settings
        </h1>
        <p className="font-medium mt-1" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#4d4632' }}>
          Manage your personal details, audio preferences, and security.
        </p>
      </div>

      {/* Success Feedback Banner */}
      {saveSuccess && (
        <div className="max-w-4xl mx-auto mb-6 transition-all duration-300" style={{ animation: 'fadeIn 0.3s ease-out' }}>
          <div className="bg-white p-4 rounded-xl shadow-lg flex items-center justify-between" style={{ border: '2px solid #1b1b1e' }}>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-[#FACC15] flex items-center justify-center shrink-0" style={{ border: '2px solid #1b1b1e' }}>
                <span className="material-symbols-outlined font-bold text-[22px]" style={{ color: '#231b00' }}>check</span>
              </div>
              <div>
                <p className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Profile details updated successfully!</p>
                <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Your reading preferences and audio speed changes are active across all Saral devices.</p>
              </div>
            </div>
            <button
              onClick={() => setSaveSuccess(false)}
              className="p-1 rounded-lg hover:bg-[#f6f2f7] transition-colors"
              style={{ color: '#5e5e5e' }}
              title="Dismiss notification"
            >
              <span className="material-symbols-outlined text-[20px]">close</span>
            </button>
          </div>
        </div>
      )}

      {/* Main Content Card Container */}
      <div className="max-w-4xl mx-auto bg-white rounded-2xl p-6 sm:p-10 shadow-xl" style={{ border: '3px solid #1b1b1e' }}>
        <form className="flex flex-col gap-8" onSubmit={(e) => e.preventDefault()}>
          {error && (
            <div className="bg-red-50 border-2 border-red-500 rounded-xl p-4 flex items-center gap-3" style={{ border: '2px solid #1b1b1e' }}>
              <span className="material-symbols-outlined text-[24px]" style={{ color: '#ba1a1a' }}>error</span>
              <div className="flex-1">
                <p className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', color: '#ba1a1a' }}>Error</p>
                <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#ba1a1a' }}>{error}</p>
              </div>
              <button
                onClick={() => setError(null)}
                className="p-1 rounded-lg hover:bg-red-100 transition-colors"
                style={{ color: '#ba1a1a' }}
                title="Dismiss error"
              >
                <span className="material-symbols-outlined text-[20px]">close</span>
              </button>
            </div>
          )}

          {/* Section 1: Profile Picture & Personal Details */}
          <section className="flex flex-col gap-6">
            <div className="flex items-center gap-2 pb-1">
              <span className="font-extrabold uppercase text-xs px-2.5 py-0.5 rounded" style={{ fontFamily: 'Plus Jakarta Sans', color: '#FACC15', backgroundColor: '#735c00', border: '2px solid #1b1b1e' }}>01</span>
              <h2 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#1b1b1e' }}>Personal Details</h2>
            </div>

            {/* Avatar Uploader Row */}
            <div className="p-4 rounded-xl bg-[#f6f2f7] flex flex-col sm:flex-row sm:items-center justify-between gap-4" style={{ border: '2px solid #1b1b1e' }}>
              <div className="flex items-center gap-4">
                <div className="relative w-20 h-20 rounded-full bg-[#FACC15] flex items-center justify-center overflow-hidden shrink-0 shadow-sm" style={{ border: '2px solid #1b1b1e' }}>
                  {profilePicturePreview ? (
                    <img src={profilePicturePreview} alt="Profile" className="w-full h-full object-cover" />
                  ) : (
                    <span className="font-extrabold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.5rem', color: '#231b00' }}>
                      {getInitials(fullName || user.full_name)}
                    </span>
                  )}
                </div>
                <div className="flex flex-col">
                  <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Profile Portrait</span>
                  <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Accepted formats: JPG, PNG or WebP. Max 4MB.</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <label className="cursor-pointer bg-[#735c00] text-white hover:bg-[#574500] font-bold px-4 py-2.5 rounded-lg shadow-sm transition-all flex items-center gap-1.5 active:translate-y-0.5" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }} htmlFor="avatar-input">
                  <span className="material-symbols-outlined text-[18px]">photo_camera</span>
                  <span>Change Avatar</span>
                </label>
                <input accept="image/*" className="hidden" id="avatar-input" type="file" onChange={handleProfilePictureChange} />
                <button className="bg-[#e4e1e5] hover:bg-[#dcd9dd] font-bold text-[#1b1b1e] px-4 py-2.5 rounded-lg transition-all" type="button" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}>
                  Remove
                </button>
              </div>
            </div>

            {/* Inputs Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Full Name */}
              <div className="flex flex-col gap-1.5">
                <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="full-name">Full Name</label>
                <input
                  className="w-full bg-[#f6f2f7] focus:bg-white font-medium text-[#1b1b1e] px-4 py-3 rounded-lg focus:outline-none transition-all shadow-inner"
                  id="full-name"
                  placeholder="Your name"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                />
              </div>

              {/* Language Dropdown */}
              <div className="flex flex-col gap-1.5">
                <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="language-select">Preferred Primary Language</label>
                <div className="relative">
                  <select
                    className="w-full appearance-none bg-[#f6f2f7] focus:bg-white font-medium text-[#1b1b1e] px-4 py-3 pr-10 rounded-lg focus:outline-none transition-all cursor-pointer shadow-inner"
                    id="language-select"
                    value={preferredLanguage}
                    onChange={(e) => setPreferredLanguage(e.target.value)}
                    style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                  >
                    {SUPPORTED_LANGUAGES.map(lang => (
                      <option key={lang.code} value={lang.code}>{lang.name}</option>
                    ))}
                  </select>
                  <span className="material-symbols-outlined pointer-events-none absolute right-3 top-1/2 -translate-y-1/2" style={{ color: '#5e5e5e' }}>expand_more</span>
                </div>
              </div>

              {/* Email (Locked with Verified Tag) */}
              <div className="flex flex-col gap-1.5 md:col-span-2">
                <div className="flex items-center justify-between">
                  <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="email">Registered Email</label>
                  <span className="inline-flex items-center gap-1 font-bold text-xs px-2 py-0.5 rounded-full" style={{ fontFamily: 'Plus Jakarta Sans', color: '#231b00', backgroundColor: '#FEF9C3', border: '2px solid #1b1b1e' }}>
                    <span className="material-symbols-outlined text-[14px]">verified</span> Verified
                  </span>
                </div>
                <input
                  className="w-full bg-[#e4e1e5] font-medium text-[#5e5e5e] px-4 py-3 rounded-lg cursor-not-allowed select-none"
                  disabled
                  id="email"
                  type="email"
                  value={user.email}
                  style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                />
                <p className="font-sm text-sm flex items-center gap-1 mt-0.5" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>
                  <span className="material-symbols-outlined text-[16px]" style={{ color: '#735c00' }}>info</span>
                  Contact Saral Support to update your verified civic login email.
                </p>
              </div>
            </div>
          </section>

          {/* Section 2: Audio & Accessibility Preferences */}
          <section className="flex flex-col gap-6">
            <div className="flex items-center gap-2 pb-1">
              <span className="font-extrabold uppercase text-xs px-2.5 py-0.5 rounded" style={{ fontFamily: 'Plus Jakarta Sans', color: '#FACC15', backgroundColor: '#735c00', border: '2px solid #1b1b1e' }}>02</span>
              <h2 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#1b1b1e' }}>Audio & Simplification Preferences</h2>
            </div>

            {/* Reading Level Radios */}
            <div className="flex flex-col gap-2">
              <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }}>Target Reading Complexity</span>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <label className="relative flex flex-col p-4 rounded-xl bg-[#f6f2f7] hover:bg-[#e4e1e5] cursor-pointer transition-all has-[:checked]:bg-[#FACC15]" style={{ border: '2px solid #1b1b1e' }}>
                  <input checked={readingLevel === 'standard'} className="peer sr-only" name="reading-level" type="radio" value="standard" onChange={() => setReadingLevel('standard')} />
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Standard Plain Language</span>
                    <div className="w-5 h-5 rounded-full bg-white peer-checked:bg-[#1b1b1e] flex items-center justify-center" style={{ border: '2px solid #1b1b1e' }}>
                      <div className="w-2.5 h-2.5 rounded-full bg-[#735c00] peer-checked:bg-white" />
                    </div>
                  </div>
                  <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>6th Grade reading level. Keeps essential legal technicalities with clear explanations.</span>
                </label>
                <label className="relative flex flex-col p-4 rounded-xl bg-[#f6f2f7] hover:bg-[#e4e1e5] cursor-pointer transition-all has-[:checked]:bg-[#FACC15]" style={{ border: '2px solid #1b1b1e' }}>
                  <input className="peer sr-only" name="reading-level" type="radio" value="ultra-simple" onChange={() => setReadingLevel('ultra-simple')} />
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Ultra Simple Mode</span>
                    <div className="w-5 h-5 rounded-full bg-white peer-checked:bg-[#1b1b1e] flex items-center justify-center" style={{ border: '2px solid #1b1b1e' }}>
                      <div className="w-2.5 h-2.5 rounded-full bg-[#735c00] peer-checked:bg-white" />
                    </div>
                  </div>
                  <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>3rd Grade reading level. Conversational everyday analogies and shortest sentence spans.</span>
                </label>
              </div>
            </div>

            {/* Speech Speed Range Slider */}
            <div className="p-4 rounded-xl bg-[#f6f2f7] flex flex-col gap-3" style={{ border: '2px solid #1b1b1e' }}>
              <div className="flex items-center justify-between">
                <div>
                  <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Default Voice Dictation Speed</span>
                  <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Controls Saral Text-to-Speech audio reader playback pace.</p>
                </div>
                <span className="font-bold bg-white px-3 py-1 rounded-lg text-[#1b1b1e] shadow-sm" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}>{speechSpeed.toFixed(1)}x ({speechSpeed < 1.0 ? 'Slower' : speechSpeed > 1.0 ? speechSpeed >= 1.4 ? 'Fast' : 'Faster' : 'Normal'})</span>
              </div>
              <div className="pt-2">
                <input
                  className="w-full h-3 bg-[#e4e1e5] rounded-lg appearance-none cursor-pointer"
                  id="speed-slider"
                  max="1.5"
                  min="0.8"
                  step="0.1"
                  type="range"
                  value={speechSpeed}
                  onChange={(e) => setSpeechSpeed(parseFloat(e.target.value))}
                  style={{ accentColor: '#735c00' }}
                />
                <div className="flex justify-between font-bold text-xs" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>
                  <span>0.8x (Slower)</span>
                  <span>1.0x</span>
                  <span>1.2x</span>
                  <span>1.5x (Fast)</span>
                </div>
              </div>
            </div>

            {/* High Contrast Mode Toggle */}
            <div className="p-4 rounded-xl bg-[#f6f2f7] flex items-center justify-between gap-4" style={{ border: '2px solid #1b1b1e' }}>
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-xl bg-white flex items-center justify-center shrink-0 shadow-sm" style={{ border: '2px solid #1b1b1e' }}>
                  <span className="material-symbols-outlined text-[24px]" style={{ color: '#1b1b1e' }}>contrast</span>
                </div>
                <div>
                  <span className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>High-Contrast Document Mode</span>
                  <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Forces max-contrast backgrounds and thicker legibility typography.</p>
                </div>
              </div>
              <label className="relative inline-flex items-center cursor-pointer shrink-0">
                <input className="sr-only peer" id="contrast-toggle" type="checkbox" checked={highContrast} onChange={(e) => setHighContrast(e.target.checked)} />
                <div className="w-14 h-8 bg-[#e4e1e5] peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[4px] after:left-[4px] after:bg-white after:rounded-full after:h-6 after:w-6 after:transition-all peer-checked:bg-[#735c00] shadow-inner" style={{ border: '2px solid #1b1b1e' }} />
              </label>
            </div>
          </section>

          {/* Section 3: Security & Password Update */}
          <section className="flex flex-col gap-6">
            <div className="flex items-center gap-2 pb-1">
              <span className="font-extrabold uppercase text-xs px-2.5 py-0.5 rounded" style={{ fontFamily: 'Plus Jakarta Sans', color: '#FACC15', backgroundColor: '#735c00', border: '2px solid #1b1b1e' }}>03</span>
              <h2 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#1b1b1e' }}>Security & Password</h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Current Password */}
              <div className="flex flex-col gap-1.5">
                <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="current-password">Current Password</label>
                <div className="relative">
                  <input
                    className="w-full bg-[#f6f2f7] focus:bg-white font-medium text-[#1b1b1e] px-4 py-3 pr-10 rounded-lg focus:outline-none transition-all shadow-inner"
                    id="current-password"
                    placeholder="••••••••••••"
                    type={showCurrentPassword ? 'text' : 'password'}
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                  />
                  <button
                    className="absolute right-3 top-1/2 -translate-y-1/2"
                    onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                    type="button"
                    style={{ color: '#5e5e5e' }}
                  >
                    <span className="material-symbols-outlined text-[18px]">{showCurrentPassword ? 'visibility_off' : 'visibility'}</span>
                  </button>
                </div>
              </div>

              {/* New Password */}
              <div className="flex flex-col gap-1.5">
                <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="new-password">New Password</label>
                <div className="relative">
                  <input
                    className="w-full bg-[#f6f2f7] focus:bg-white font-medium text-[#1b1b1e] px-4 py-3 pr-10 rounded-lg focus:outline-none transition-all shadow-inner"
                    id="new-password"
                    placeholder="Min. 8 characters"
                    type={showNewPassword ? 'text' : 'password'}
                    value={newPassword}
                    onChange={(e) => { setNewPassword(e.target.value); evaluatePasswordStrength(e.target.value); }}
                    style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                  />
                  <button
                    className="absolute right-3 top-1/2 -translate-y-1/2"
                    onClick={() => setShowNewPassword(!showNewPassword)}
                    type="button"
                    style={{ color: '#5e5e5e' }}
                  >
                    <span className="material-symbols-outlined text-[18px]">{showNewPassword ? 'visibility_off' : 'visibility'}</span>
                  </button>
                </div>
              </div>

              {/* Confirm New Password */}
              <div className="flex flex-col gap-1.5">
                <label className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', color: '#1b1b1e' }} htmlFor="confirm-password">Confirm Password</label>
                <div className="relative">
                  <input
                    className="w-full bg-[#f6f2f7] focus:bg-white font-medium text-[#1b1b1e] px-4 py-3 pr-10 rounded-lg focus:outline-none transition-all shadow-inner"
                    id="confirm-password"
                    placeholder="Match new password"
                    type={showConfirmPassword ? 'text' : 'password'}
                    value={confirmNewPassword}
                    onChange={(e) => setConfirmNewPassword(e.target.value)}
                    style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', border: '2px solid #1b1b1e' }}
                  />
                  <button
                    className="absolute right-3 top-1/2 -translate-y-1/2"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    type="button"
                    style={{ color: '#5e5e5e' }}
                  >
                    <span className="material-symbols-outlined text-[18px]">{showConfirmPassword ? 'visibility_off' : 'visibility'}</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Password Strength Indicator */}
            <div className="p-3 bg-[#f6f2f7] rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-2" style={{ border: '2px solid #1b1b1e' }}>
              <div className="flex items-center gap-2">
                <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Password Security Strength:</span>
                <div className="flex items-center gap-1.5">
                  {[1, 2, 3, 4].map(level => (
                    <div
                      key={level}
                      className="w-8 h-2 rounded transition-all"
                      style={{
                        backgroundColor: level <= passwordStrength.score
                          ? (level <= 1 ? '#ba1a1a' : level <= 2 ? '#FACC15' : '#735c00')
                          : '#e4e1e5',
                      }}
                    />
                  ))}
                </div>
              </div>
              <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: passwordStrength.score <= 1 ? '#ba1a1a' : passwordStrength.score <= 2 ? '#FACC15' : '#735c00' }}>
                {passwordStrength.label || 'Requires letters, numbers & special chars'}
              </span>
            </div>
          </section>

          {/* Section 4: Action Footer */}
          <div className="pt-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleSavePersonal}
                disabled={isSaving}
                className="bg-[#735c00] text-white hover:bg-[#574500] font-bold px-6 py-3 rounded-xl shadow-md active:translate-y-0.5 transition-all flex items-center gap-2"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
              >
                <span className="material-symbols-outlined text-[18px]">save</span>
                <span>{isSaving ? 'Saving...' : 'Save Personal Details'}</span>
              </button>
              <button
                type="button"
                onClick={handleSavePreferences}
                disabled={isSaving}
                className="bg-[#735c00] text-white hover:bg-[#574500] font-bold px-6 py-3 rounded-xl shadow-md active:translate-y-0.5 transition-all flex items-center gap-2"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
              >
                <span className="material-symbols-outlined text-[18px]">save</span>
                <span>{isSaving ? 'Saving...' : 'Save Preferences'}</span>
              </button>
              <button
                type="button"
                onClick={handleChangePassword}
                disabled={isSaving}
                className="bg-[#735c00] text-white hover:bg-[#574500] font-bold px-6 py-3 rounded-xl shadow-md active:translate-y-0.5 transition-all flex items-center gap-2"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
              >
                <span className="material-symbols-outlined text-[18px]">save</span>
                <span>{isSaving ? 'Saving...' : 'Change Password'}</span>
              </button>
              <button
                type="button"
                onClick={() => navigate(-1)}
                className="bg-[#e4e1e5] hover:bg-[#dcd9dd] font-bold text-[#1b1b1e] px-6 py-3 rounded-xl transition-all"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
              >
                Cancel
              </button>
            </div>
            <span className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Last updated on {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</span>
          </div>

          {/* Danger Zone Section */}
          <div className="mt-6 p-6 rounded-2xl bg-[#f6f2f7] flex flex-col gap-4" style={{ border: '3px solid #1b1b1e' }}>
            <div className="flex items-center gap-2 text-red-600">
              <span className="material-symbols-outlined text-[20px]">warning</span>
              <span className="font-extrabold uppercase tracking-wider" style={{ fontFamily: 'Plus Jakarta Sans', color: '#ba1a1a' }}>Danger Zone</span>
            </div>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <p className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Terminate Active Sessions</p>
                <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Signs you out from Saral on all other mobile browsers and desktops.</p>
              </div>
              <button className="bg-white hover:bg-[#f6f2f7] font-bold text-[#1b1b1e] px-4 py-2.5 rounded-lg shadow-sm transition-all whitespace-nowrap active:translate-y-0.5" type="button" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}>
                Log Out of All Devices
              </button>
            </div>
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pt-1">
              <div>
                <p className="font-bold text-red-600" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}>Delete My Account & History</p>
                <p className="font-sm text-sm" style={{ fontFamily: 'Plus Jakarta Sans', color: '#5e5e5e' }}>Permanently wipes all simplified document summaries, notes, and profile analytics.</p>
              </div>
              <button className="bg-red-100 hover:bg-red-200 text-red-700 font-bold px-4 py-2.5 rounded-lg shadow-sm transition-all whitespace-nowrap active:translate-y-0.5 flex items-center gap-1.5 self-start md:self-auto" type="button" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}>
                <span className="material-symbols-outlined text-[18px]">delete_forever</span>
                <span>Delete Account & Records</span>
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}