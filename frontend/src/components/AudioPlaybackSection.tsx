import { useState, useRef, useEffect } from 'react';
import { getAudioUrl, synthesizeSpeech, type TTSResponse } from '../services/api';

type AudioPlaybackSectionProps = {
  initialText?: string;
};

import { SUPPORTED_LANGUAGES } from '../services/languageConfig';
import { voiceLabelFor, progressPercent, formatTime } from './audioPlayerHelpers';

const speedOptions = [0.75, 1, 1.25, 1.5, 2] as const;

export default function AudioPlaybackSection({ initialText }: AudioPlaybackSectionProps) {
  const [selectedLanguage, setSelectedLanguage] = useState<string>('kn');
  const [sourceText, setSourceText] = useState(initialText || '');
  const [userHasEdited, setUserHasEdited] = useState(false);
  const [ttsResult, setTtsResult] = useState<TTSResponse | null>(null);
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [speed, setSpeed] = useState(1);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const text = e.target.value;
    setSourceText(text);
    setUserHasEdited(true);
  };

  // Handle external prefill (only if user hasn't edited)
  useEffect(() => {
    if (initialText && !userHasEdited) {
      setSourceText(initialText);
    }
  }, [initialText, userHasEdited]);

  // Attach real audio-element listeners whenever a new audio source is created.
  // This effect depends on ttsResult so it re-runs after generate() builds the
  // new Audio element, which is when audioRef.current becomes non-null.
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const handleLoaded = () => {
      setDuration(Number.isFinite(audio.duration) ? audio.duration : 0);
    };
    const handleTime = () => setCurrentTime(audio.currentTime);
    const handlePlay = () => setPlaying(true);
    const handlePause = () => setPlaying(false);
    const handleEnded = () => {
      setPlaying(false);
      setCurrentTime(0);
      setDuration(Number.isFinite(audio.duration) ? audio.duration : 0);
    };
    const handleError = () => {
      setPlaying(false);
      setError('Audio could not be played. Please generate it again.');
    };

    audio.addEventListener('loadedmetadata', handleLoaded);
    audio.addEventListener('durationchange', handleLoaded);
    audio.addEventListener('timeupdate', handleTime);
    audio.addEventListener('play', handlePlay);
    audio.addEventListener('pause', handlePause);
    audio.addEventListener('ended', handleEnded);
    audio.addEventListener('error', handleError);

    return () => {
      audio.removeEventListener('loadedmetadata', handleLoaded);
      audio.removeEventListener('durationchange', handleLoaded);
      audio.removeEventListener('timeupdate', handleTime);
      audio.removeEventListener('play', handlePlay);
      audio.removeEventListener('pause', handlePause);
      audio.removeEventListener('ended', handleEnded);
      audio.removeEventListener('error', handleError);
    };
  }, [ttsResult]);

  // Clean up the audio element on unmount.
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.src = '';
        audioRef.current = null;
      }
    };
  }, []);

  const handleGenerateAudio = async () => {
    const text = sourceText.trim();
    if (!text) {
      setError('Enter text to convert to speech.');
      return;
    }

    setLoading(true);
    setError(null);
    setTtsResult(null);
    setPlaying(false);
    setCurrentTime(0);
    setDuration(0);

    try {
      const response = await synthesizeSpeech(text, selectedLanguage);
      setTtsResult(response);

      // Tear down any previous audio instance before creating a new one.
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.src = '';
      }

      const audioUrl = getAudioUrl(response.audio_url);
      const audio = new Audio(audioUrl);
      audio.volume = 1;
      audio.playbackRate = speed;
      audio.preload = 'metadata';
      audioRef.current = audio;

      // Do NOT auto-play - user will click the play button to start playback.
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Audio generation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handlePlayPause = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (playing) {
      audio.pause();
    } else {
      audio.play().catch(() => setError('Playback failed.'));
    }
  };

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const audio = audioRef.current;
    if (!audio || !Number.isFinite(audio.duration) || audio.duration <= 0) return;

    const rect = e.currentTarget.getBoundingClientRect();
    const clickPosition = Math.min(Math.max((e.clientX - rect.left) / rect.width, 0), 1);
    audio.currentTime = clickPosition * audio.duration;
    setCurrentTime(audio.currentTime);
  };

  const handleSpeedChange = (newSpeed: number) => {
    setSpeed(newSpeed);
    if (audioRef.current) {
      audioRef.current.playbackRate = newSpeed;
    }
  };

  const progress = progressPercent(currentTime, duration);
  const voiceLabel = voiceLabelFor(selectedLanguage);

  return (
    <section className="max-w-7xl mx-auto px-6 lg:px-12 py-12 reveal-section" id="audio-playback">
      <div className="bg-white stroke-border rounded-3xl p-8 sm:p-12 card-shadow-lg">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <div className="inline-block bg-[#F9C915] stroke-border-thin px-3.5 py-1 rounded-full text-xs font-black uppercase tracking-wider mb-3">3 / AUDIO PLAYBACK</div>
          <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight mb-3">Listen to Saral</h2>
          <p className="text-neutral-700 font-medium text-base">Hear simplified government information in a clear, natural voice.</p>
        </div>
        <div className="max-w-3xl mx-auto">
          <div className="bg-neutral-50 stroke-border rounded-2xl p-6 mb-6">
            <label className="block text-xs font-extrabold uppercase tracking-wider mb-3 text-neutral-800">Text to listen</label>
            <textarea
              className="w-full bg-white stroke-border-thin rounded-xl px-4 py-3 text-sm font-medium placeholder:text-neutral-400 resize-none min-h-[100px] focus:ring-2 focus:ring-black focus:border-black outline-none"
              onChange={handleInputChange}
              placeholder="Enter or paste text to hear it..."
              value={sourceText}
            />
          </div>
          <div className="flex flex-wrap items-center justify-center gap-3 mb-6">
            <span className="text-xs font-extrabold uppercase tracking-wider text-neutral-800">CHOOSE LANGUAGE:</span>
            {SUPPORTED_LANGUAGES.map((lang) => (
              <button
                key={lang.code}
                className={`btn-tactile text-xs font-bold px-3 py-1.5 rounded-full stroke-border flex items-center gap-1.5 cursor-pointer transition-all ${selectedLanguage === lang.code ? 'bg-black text-white' : 'bg-white hover:bg-neutral-100 text-black'}`}
                onClick={() => setSelectedLanguage(lang.code)}
                type="button"
              >
                <span>{lang.flag_emoji}</span>
                <span>{lang.name}</span>
              </button>
            ))}
          </div>
          <div className="space-y-4">
            <div className="bg-white stroke-border rounded-2xl p-5 flex items-center gap-4">
              <button
                className={`btn-tactile w-14 h-14 rounded-full flex items-center justify-center flex-shrink-0 transition-all ${playing ? 'bg-black text-white' : 'bg-neutral-100 text-black hover:bg-neutral-200'}`}
                onClick={handlePlayPause}
                disabled={loading || !ttsResult}
                type="button"
                aria-label={playing ? 'Pause' : 'Play'}
              >
                {playing ? (
                  <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
                ) : (
                  <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>
                )}
              </button>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 mb-2">
                  <div className="flex items-center gap-1.5 eq-playing" aria-hidden="true" style={{ opacity: playing ? 1 : 0.3 }}>
                    <span className="w-[2px] h-2 bg-black rounded-full"></span>
                    <span className="w-[2px] h-3 bg-black rounded-full"></span>
                    <span className="w-[2px] h-[6px] bg-black rounded-full"></span>
                    <span className="w-[2px] h-4 bg-black rounded-full"></span>
                    <span className="w-[2px] h-[6px] bg-black rounded-full"></span>
                  </div>
                  <span className="text-xs font-bold text-neutral-500 uppercase tracking-wider">Voice: {voiceLabel}</span>
                </div>
                <div className="w-full h-2 bg-neutral-200 stroke-border-thin rounded-full overflow-hidden cursor-pointer" onClick={handleProgressClick}>
                  <div
                    className="h-full bg-black transition-all duration-100"
                    style={{ width: `${progress}%` }}
                  ></div>
                </div>
                <div className="flex justify-between text-[10px] font-bold text-neutral-500 mt-1">
                  <span>{formatTime(currentTime)}</span>
                  <span>{duration > 0 ? formatTime(duration) : '0:00'}</span>
                </div>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                <div className="flex items-center gap-2">
                  {speedOptions
                    .filter(s => s !== 1)
                    .map((s) => (
                      <button
                        key={s}
                        className={`btn-tactile text-xs font-bold px-3 py-1.5 rounded-full stroke-border flex items-center gap-1.5 cursor-pointer transition-all ${speed === s ? 'bg-black text-white' : 'bg-white hover:bg-neutral-100 text-black'}`}
                        onClick={() => handleSpeedChange(s)}
                        type="button"
                      >
                        <span>{s}×</span>
                      </button>
                    ))}
                </div>
              </div>
            </div>
            <button className="btn-tactile w-full bg-black hover:bg-neutral-900 text-white font-extrabold text-sm py-4 rounded-xl stroke-border flex items-center justify-center gap-2 group cursor-pointer disabled:opacity-70 disabled:cursor-wait" disabled={loading} onClick={handleGenerateAudio} type="button">
              <span>{loading ? 'Generating Audio...' : (ttsResult ? 'Regenerate Audio →' : 'Play Audio →')}</span>
              <svg className={`animate-spin h-5 w-5 text-white ${loading ? 'block' : 'hidden'}`} fill="none" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" fill="currentColor"></path>
              </svg>
            </button>
          </div>
          {error && (
            <div role="alert" className="mt-6 bg-[#FEF9C3] stroke-border-thin rounded-xl px-4 py-3 text-xs font-bold text-black text-center">
              {error}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}