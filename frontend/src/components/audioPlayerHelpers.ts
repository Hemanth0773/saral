/**
 * Pure helpers for the audio player, extracted so they can be unit tested
 * without a DOM or React renderer.
 */

/** Human-readable voice label per language, mirroring the backend voice map. */
export const LANGUAGE_VOICE_LABELS: Record<string, string> = {
  en: 'English US',
  kn: 'Kannada Neural',
  hi: 'Hindi Neural',
  te: 'Telugu Neural',
  ta: 'Tamil Neural',
  ml: 'Malayalam Neural',
  mr: 'Marathi Neural',
  bn: 'Bengali Neural',
  gu: 'Gujarati Neural',
  pa: 'Punjabi (Multilingual)',
  or: 'Odia (Unsupported)',
  ur: 'Urdu Neural',
};

export function voiceLabelFor(code: string): string {
  return LANGUAGE_VOICE_LABELS[code] || code;
}

/** Progress percentage (0-100) from current time and duration. */
export function progressPercent(currentTime: number, duration: number): number {
  if (!Number.isFinite(duration) || duration <= 0) return 0;
  if (!Number.isFinite(currentTime) || currentTime < 0) return 0;
  return Math.min((currentTime / duration) * 100, 100);
}

/** Formats seconds as m:ss, safe for invalid input. */
export function formatTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}