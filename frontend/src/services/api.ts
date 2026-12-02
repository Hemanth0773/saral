const API_BASE_URL = '';

// Queue for pending requests during token refresh
let refreshPromise: Promise<void> | null = null;
let isRefreshing = false;

type ApiErrorPayload = {
  detail?: unknown;
  error?: {
    code?: string;
    message?: string;
  };
  message?: string;
};

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = 'REQUEST_FAILED') {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

function getErrorMessage(payload: ApiErrorPayload, status: number) {
  if (payload?.error?.message) {
    return payload.error.message;
  }

  if (payload?.message) {
    return payload.message;
  }

  if (typeof payload?.detail === 'string') {
    return payload.detail;
  }

  if (payload?.error?.code) {
    return payload.error.code.replace(/_/g, ' ');
  }

  return `Request failed with status ${status}`;
}

async function doRefreshAccessToken(): Promise<void> {
  if (isRefreshing) {
    // Wait for the ongoing refresh to complete
    await refreshPromise;
    return;
  }

  isRefreshing = true;
  refreshPromise = (async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      });
      if (!response.ok) {
        throw new Error('Token refresh failed');
      }
    } finally {
      isRefreshing = false;
      refreshPromise = null;
    }
  })();

  await refreshPromise;
}

async function requestJson<T>(path: string, options: RequestInit = {}, retryCount = 0): Promise<T> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      credentials: 'include', // Important for HttpOnly cookies
      headers: {
        ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...options.headers,
      },
    });
  } catch {
    throw new ApiError(
      'Unable to connect to the Saral backend. Make sure it is running on port 8000.',
      0,
      'BACKEND_UNAVAILABLE',
    );
  }

  const payload = (await response.json().catch(() => ({}))) as ApiErrorPayload;

  // Handle token refresh on 401 - retry once after refresh
  if (response.status === 401 && retryCount === 0) {
    try {
      await doRefreshAccessToken();
      // Retry the original request once
      return requestJson<T>(path, options, 1);
    } catch {
      // Refresh failed, throw the original error
    }
  }

  if (!response.ok) {
    const message = getErrorMessage(payload, response.status);
    const code = payload?.error?.code || (payload?.detail && typeof payload.detail === 'object' ? 'REQUEST_FAILED' : undefined);
    throw new ApiError(message, response.status, code || 'REQUEST_FAILED');
  }

  return payload as T;
}

export type DocumentExtractionResponse = {
  success: boolean;
  document_id: string;
  filename?: string;
  source_url?: string;
  language: string;
  extraction_method: string;
  text: string;
  text_truncated: boolean;
  metadata: {
    document_id: string;
    filename?: string | null;
    language: string;
    page_count: number;
    word_count: number;
    extraction_method: string;
    extracted_at: string;
  };
};

export type InstantSummaryItem = {
  id: string;
  kind: string;
  label: string;
  value: string;
  severity: string;
};

export type ReadabilitySummary = {
  original: {
    word_count: number;
    sentence_count: number;
    average_sentence_length: number;
    flesch_reading_ease: number | null;
    flesch_kincaid_grade: number | null;
  };
  simplified: {
    word_count: number;
    sentence_count: number;
    average_sentence_length: number;
    flesch_reading_ease: number | null;
    flesch_kincaid_grade: number | null;
  };
  target_grade_level: number;
  target_achieved: boolean;
};

export type SimplificationResponse = {
  success: boolean;
  document_id: string;
  original_text: string;
  simplified_text: string;
  target_grade_level: number;
  model_used: string;
  processing_time_ms: number;
  sections: Array<{
    title?: string;
    original_text: string;
    simplified_text: string;
    grade_level_improvement?: number;
  }>;
  preserved_facts: Array<{
    fact_type: string;
    value: string;
    source_text: string;
    preserved_in_simplified: boolean;
  }>;
  key_terms: string[];
  /**
   * The canonical Instant Summary, built by the backend. The Chrome extension
   * renders the same list, so both interfaces show the same facts.
   */
  instant_summary: InstantSummaryItem[];
  /** The measured readability of the result, measured by the backend. */
  readability?: ReadabilitySummary | null;
  validation_passed: boolean;
  validation_failures: string[];
  metadata: Record<string, unknown>;
};

export type TranslationResponse = {
  success: boolean;
  translated_text: string;
  source_language: string;
  target_language: string;
  model_used: string;
  character_count: number;
  translated_character_count: number;
  warnings?: string[];
};

export type TTSResponse = {
  success: boolean;
  audio_url: string;
  filename: string;
  language: string;
  voice: string;
  text_length: number;
  file_size_bytes: number;
  content_type: string;
  processing_time_ms: number;
};

// Auth types
export type User = {
  id: string;
  full_name: string;
  email: string;
  preferred_language: string;
  profile_picture_url?: string;
  is_verified: boolean;
  created_at: string;
  last_login_at?: string;
};

export type TokenResponse = {
  success: boolean;
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
};

export type PasswordStrengthResponse = {
  success: boolean;
  score: number;
  label: string;
};

export type HistoryItem = {
  id: string;
  user_id: string;
  document_id: string;
  filename?: string;
  processing_status: string;
  original_language: string;
  selected_language?: string;
  readability: {
    original_grade?: number;
    simplified_grade?: number;
    target_grade?: number;
    target_achieved: boolean;
  };
  simplified_text?: string;
  original_text?: string;
  instant_summary?: InstantSummaryItem[];
  important_facts?: Array<{
    fact_type: string;
    value: string;
    source_text: string;
    preserved_in_simplified: boolean;
  }>;
  validation: {
    status?: string;
    warnings?: unknown;
  };
  processing_time_ms?: number;
  text_length?: number;
  word_count?: number;
  source_type?: string;
  audio?: {
    url?: string;
    language?: string;
    duration_seconds?: number;
  } | null;
  created_at: string;
  updated_at: string;
};

export type HistoryListResponse = {
  success: boolean;
  items: HistoryItem[];
  page: number;
  limit: number;
  total: number;
  total_pages: number;
};

export type HistoryDetailResponse = {
  success: boolean;
  history: HistoryItem;
};

// Auth API functions
export async function login(email: string, password: string, rememberMe = false): Promise<User> {
  const response = await requestJson<TokenResponse>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password, remember_me: rememberMe }),
  });
  return response.user;
}

export async function register(fullName: string, email: string, password: string, confirmPassword: string): Promise<User> {
  const response = await requestJson<TokenResponse>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify({ full_name: fullName, email, password, confirm_password: confirmPassword }),
  });
  return response.user;
}

export async function logout(): Promise<void> {
  await requestJson<{ success: boolean; message: string }>('/api/auth/logout', {
    method: 'POST',
  });
}

export async function getCurrentUser(): Promise<User> {
  const response = await requestJson<{ success: boolean; user: User }>('/api/auth/me');
  return response.user;
}

export async function updateProfile(data: Partial<User>): Promise<User> {
  const response = await requestJson<{ success: boolean; user: User }>('/api/auth/profile', {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
  return response.user;
}

export async function changePassword(currentPassword: string, newPassword: string, confirmPassword: string): Promise<void> {
  await requestJson<{ success: boolean; message: string }>('/api/auth/change-password', {
    method: 'POST',
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword, confirm_password: confirmPassword }),
  });
}

export async function checkPasswordStrength(password: string): Promise<{ score: number; label: string }> {
  const response = await requestJson<PasswordStrengthResponse>('/api/auth/password-strength', {
    method: 'POST',
    body: JSON.stringify({ password }),
  });
  return { score: response.score, label: response.label };
}

export async function refreshAccessToken(): Promise<{ user: User }> {
  const response = await requestJson<{ success: boolean; user: User }>('/api/auth/refresh', {
    method: 'POST',
  });
  return { user: response.user };
}

// User Dashboard & Profile API functions
export type DashboardStats = {
  total_documents: number;
  saved_in_history: number;
  reading_time_saved: number;
};

export async function getDashboardStats(): Promise<DashboardStats> {
  const response = await requestJson<{ success: boolean; stats: DashboardStats }>('/api/user/dashboard/stats');
  return response.stats;
}

export async function uploadProfilePicture(file: File): Promise<{ profile_picture_url: string }> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await requestJson<{ success: boolean; profile_picture_url: string }>('/api/user/profile/picture', {
    method: 'POST',
    body: formData,
  });
  return { profile_picture_url: response.profile_picture_url };
}

export async function removeProfilePicture(): Promise<void> {
  await requestJson<{ success: boolean; message: string }>('/api/user/profile/picture', {
    method: 'DELETE',
  });
}

export type UserPreferences = {
  reading_level: 'standard' | 'ultra-simple';
  speech_speed: number;
  high_contrast: boolean;
};

export async function getPreferences(): Promise<UserPreferences> {
  const response = await requestJson<{ success: boolean; preferences: UserPreferences }>('/api/user/preferences');
  return response.preferences;
}

export async function updatePreferences(prefs: Partial<UserPreferences>): Promise<UserPreferences> {
  const formData = new FormData();
  if (prefs.reading_level) formData.append('reading_level', prefs.reading_level);
  if (prefs.speech_speed !== undefined) formData.append('speech_speed', prefs.speech_speed.toString());
  if (prefs.high_contrast !== undefined) formData.append('high_contrast', prefs.high_contrast.toString());

  const response = await requestJson<{ success: boolean; preferences: UserPreferences }>('/api/user/preferences', {
    method: 'PATCH',
    body: formData,
  });
  return response.preferences;
}

// Document API functions
export function extractDocument(file: File) {
  const formData = new FormData();
  formData.append('file', file);

  return requestJson<DocumentExtractionResponse>('/api/documents/extract', {
    method: 'POST',
    body: formData,
  });
}

export function extractDocumentUrl(url: string) {
  return requestJson<DocumentExtractionResponse>('/api/documents/url', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

export function simplifyDocument(text: string, targetGradeLevel = 5) {
  return requestJson<SimplificationResponse>('/api/documents/simplify', {
    method: 'POST',
    body: JSON.stringify({
      text,
      target_grade_level: targetGradeLevel,
    }),
  });
}

export function translateText(text: string, sourceLanguage: string, targetLanguage: string) {
  return requestJson<TranslationResponse>('/api/translate', {
    method: 'POST',
    body: JSON.stringify({
      text,
      source_language: sourceLanguage,
      target_language: targetLanguage,
    }),
  });
}

export function synthesizeSpeech(text: string, language = 'en') {
  return requestJson<TTSResponse>('/api/tts', {
    method: 'POST',
    body: JSON.stringify({
      text,
      language,
      speed: 1,
    }),
  });
}

// History API functions
export function getHistory(params?: {
  page?: number;
  limit?: number;
  search?: string;
  sort?: string;
  filter?: string;
}) {
  const searchParams = new URLSearchParams();
  if (params?.page) searchParams.set('page', params.page.toString());
  if (params?.limit) searchParams.set('limit', params.limit.toString());
  if (params?.search) searchParams.set('search', params.search);
  if (params?.sort) searchParams.set('sort', params.sort);
  if (params?.filter) searchParams.set('filter', params.filter);

  const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
  return requestJson<HistoryListResponse>(`/api/history${query}`);
}

export function getHistoryDetail(historyId: string) {
  return requestJson<HistoryDetailResponse>(`/api/history/${historyId}`);
}

export function deleteHistory(historyId: string) {
  return requestJson<{ success: boolean; message: string }>(`/api/history/${historyId}`, {
    method: 'DELETE',
  });
}

export function getAudioUrl(audioUrl: string) {
  if (/^https?:\/\//i.test(audioUrl)) {
    return audioUrl;
  }

  return `${API_BASE_URL}${audioUrl}`;
}

export { API_BASE_URL };