import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { 
  login as apiLogin, 
  register as apiRegister, 
  logout as apiLogout, 
  getCurrentUser, 
  updateProfile, 
  changePassword, 
  checkPasswordStrength 
} from '../services/api';

interface User {
  id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  profile_picture_url?: string;
  is_verified: boolean;
  created_at: string;
  last_login_at?: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

interface AuthContextType extends AuthState {
  login: (email: string, password: string, rememberMe?: boolean, redirectTo?: string) => Promise<void>;
  register: (fullName: string, email: string, password: string, confirmPassword: string, redirectTo?: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateProfile: (data: Partial<User>) => Promise<void>;
  changePassword: (currentPassword: string, newPassword: string, confirmPassword: string) => Promise<void>;
  checkPasswordStrength: (password: string) => Promise<{ score: number; label: string }>;
  clearError: () => void;
  redirectTo: string | null;
  setRedirectTo: (path: string | null) => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
    error: null,
  });
  const [redirectTo, setRedirectTo] = useState<string | null>(null);

  const clearError = useCallback(() => {
    setState(prev => ({ ...prev, error: null }));
  }, []);

  const setAuth = useCallback((user: User | null) => {
    setState(prev => ({
      ...prev,
      user,
      isAuthenticated: !!user,
      isLoading: false,
      error: null,
    }));
  }, []);

  const setError = useCallback((error: string) => {
    setState(prev => ({ ...prev, error, isLoading: false }));
  }, []);

  const setLoading = useCallback((loading: boolean) => {
    setState(prev => ({ ...prev, isLoading: loading }));
  }, []);

  // Initialize auth state on mount
  useEffect(() => {
    let mounted = true;
    const initAuth = async () => {
      try {
        const user = await getCurrentUser();
        if (mounted) {
          setAuth(user);
        }
      } catch {
        // Not authenticated, clear any stale state
        if (mounted) {
          setAuth(null);
        }
      }
    };
    initAuth();
    return () => { mounted = false; };
  }, [setAuth]);

  const doLogin = async (email: string, password: string, rememberMe = false) => {
    setLoading(true);
    clearError();
    try {
      const user = await apiLogin(email, password, rememberMe);
      setAuth(user);
      // Navigation will be handled by the caller using the redirectTo parameter
    } catch (err: any) {
      setError(err.message || 'Login failed');
      throw err;
    }
  };

  const doRegister = async (fullName: string, email: string, password: string, confirmPassword: string) => {
    setLoading(true);
    clearError();
    try {
      const user = await apiRegister(fullName, email, password, confirmPassword);
      setAuth(user);
      // Navigation will be handled by the caller using the redirectTo parameter
    } catch (err: any) {
      setError(err.message || 'Registration failed');
      throw err;
    }
  };

  const doLogout = async () => {
    setLoading(true);
    try {
      await apiLogout();
      setAuth(null);
      setRedirectTo(null);
    } catch (err: any) {
      // Even if logout fails on server, clear local state
      setAuth(null);
      setRedirectTo(null);
      throw err;
    }
  };

  const refreshUser = async () => {
    try {
      const user = await getCurrentUser();
      setAuth(user);
    } catch {
      setAuth(null);
    }
  };

  const doUpdateProfile = async (data: Partial<User>) => {
    setLoading(true);
    clearError();
    try {
      const user = await updateProfile(data);
      setAuth(user);
    } catch (err: any) {
      setError(err.message || 'Failed to update profile');
      throw err;
    }
  };

  const doChangePassword = async (currentPassword: string, newPassword: string, confirmPassword: string) => {
    setLoading(true);
    clearError();
    try {
      await changePassword(currentPassword, newPassword, confirmPassword);
    } catch (err: any) {
      setError(err.message || 'Failed to change password');
      throw err;
    }
  };

  const doCheckPasswordStrength = async (password: string) => {
    return checkPasswordStrength(password);
  };

  return (
    <AuthContext.Provider value={{ 
      ...state, 
      login: doLogin, 
      register: doRegister, 
      logout: doLogout, 
      refreshUser, 
      updateProfile: doUpdateProfile, 
      changePassword: doChangePassword, 
      checkPasswordStrength: doCheckPasswordStrength, 
      clearError,
      redirectTo,
      setRedirectTo,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}