import { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getHistoryDetail, deleteHistory, type HistoryItem } from '../services/api';
import {
  ArrowLeft,
  Trash2,
  FileText,
  ChevronDown,
  ChevronUp,
  Loader2,
  AlertCircle,
  FileAudio,
} from 'lucide-react';

function formatDate(dateString: string) {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
}

export function HistoryDetail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [document, setDocument] = useState<HistoryItem | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);

  useEffect(() => {
    if (!id) {
      navigate('/history');
      return;
    }
    loadDocument();
  }, [id, navigate]);

  const loadDocument = async () => {
    if (!user || !id) return;
    setIsLoading(true);
    setError(null);
    try {
      const response = await getHistoryDetail(id);
      setDocument(response.history);
    } catch (err: any) {
      setError(err.message || 'Failed to load document');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!document || !window.confirm('Delete this document? This action cannot be undone.')) return;
    try {
      await deleteHistory(document.id);
      navigate('/history');
    } catch (err: any) {
      setError(err.message || 'Failed to delete document');
    }
  };

  if (!user) return null;

  if (isLoading) {
    return (
      <div className="w-full py-10 px-4 sm:px-6 lg:px-8 flex items-center justify-center min-h-screen bg-[#F9C915]">
        <Loader2 className="w-10 h-10 text-[#1b1b1e] animate-spin" />
      </div>
    );
  }

  if (error || !document) {
    return (
      <div className="w-full py-10 px-4 sm:px-6 lg:px-8 flex flex-col items-center justify-center min-h-screen bg-[#F9C915]">
        <div className="bg-white border-2 border-red-500 rounded-xl p-8 text-center shadow-[4px_4px_0px_#1b1b1e] max-w-md" style={{ border: '3px solid #1b1b1e' }}>
          <AlertCircle className="mx-auto mb-4 text-red-500" size={48} />
          <h2 className="font-extrabold text-red-700 mb-2" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.5rem' }}>Document Not Found</h2>
          <p className="text-red-600 mb-6" style={{ fontFamily: 'Plus Jakarta Sans' }}>{error || 'The requested document could not be found.'}</p>
          <Link
            to="/history"
            className="inline-flex items-center gap-2 px-6 py-3 bg-black text-white font-bold rounded-xl shadow-[2px_2px_0px_#735c00]"
            style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}
          >
            <ArrowLeft className="w-4 h-4" />
            Back to History
          </Link>
        </div>
      </div>
    );
  }

  const audioUrl = document.audio?.url;
  const hasAudio = !!audioUrl && audioUrl.trim() !== '';

  return (
    <div className="w-full bg-[#F9C915] min-h-screen py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto flex flex-col gap-6">
        {/* Top Navigation */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <Link
              to="/history"
              className="inline-flex items-center gap-2 bg-white text-[#1b1b1e] font-bold px-4 py-2 rounded-full shadow-[3px_3px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none active:translate-x-1 active:translate-y-1 transition-all"
              style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}
            >
              <ArrowLeft className="w-4 h-4" />
              <span>Back to History</span>
            </Link>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleDelete}
              className="inline-flex items-center gap-2 bg-red-100 text-red-700 font-bold px-4 py-2 rounded-full shadow-[2px_2px_0px_#1b1b1e] hover:bg-red-200 hover:text-red-800 hover:translate-x-0.5 hover:translate-y-0.5 hover:shadow-[1px_1px_0px_#1b1b1e] active:shadow-none transition-all"
              style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem' }}
              title="Delete document permanently"
            >
              <Trash2 className="w-4 h-4" />
              <span className="hidden sm:inline">Delete</span>
            </button>
          </div>
        </div>

        {/* Document Header */}
        <section className="bg-white rounded-xl p-6 md:p-8 shadow-[6px_6px_0px_#1b1b1e] relative overflow-hidden" style={{ border: '3px solid #1b1b1e' }}>
          <div className="space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1 bg-[#f6f2f7] rounded-md font-bold text-xs text-[#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
              <FileText className="w-3.5 h-3.5" />
              <span>{document.filename || `Document ${document.document_id}`}</span>
            </div>
            <h1 className="font-extrabold tracking-tight" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(1.5rem, 3vw, 2rem)', lineHeight: '1.2', color: '#1b1b1e' }}>
              {document.filename?.replace(/\.[^/.]+$/, '') || `Document ${document.document_id}`}
            </h1>
            <p className="font-medium max-w-3xl" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', lineHeight: '1.6', color: '#4d4632' }}>
              Government Document · Simplified for Cognitive Accessibility
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className="inline-flex items-center gap-1 bg-[#e4e1e5] text-[#1b1b1e] font-bold text-xs px-3 py-1 rounded-md" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                <span className="w-3.5 h-3.5" />
                Processed: {formatDate(document.created_at)}
              </span>
            </div>
          </div>
        </section>

        {/* Simplified Content - Main Focus */}
        <section className="bg-white rounded-xl p-6 md:p-8 shadow-[6px_6px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
          <div className="inline-flex items-center gap-2 bg-[#735c00] text-white px-4 py-1 rounded-full font-bold text-xs uppercase tracking-wider mb-3" style={{ fontFamily: 'Plus Jakarta Sans' }}>
            <FileText className="w-4 h-4" />
            <span>Simplified Document</span>
          </div>
          <h2 className="font-extrabold mb-4" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(1.125rem, 2vw, 1.25rem)', color: '#1b1b1e' }}>
            Simplified Content
          </h2>
          <div className="prose prose-lg max-w-none text-[#1b1b1e] leading-relaxed" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', lineHeight: '1.8' }}>
            {document.simplified_text || (
              <p className="text-[#4d4632] italic">
                This document has not been simplified yet.
              </p>
            )}
          </div>
        </section>

        {/* Original Document - Collapsible */}
        {document.original_text && (
          <section className="bg-white rounded-xl p-6 md:p-8 shadow-[6px_6px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <span className="w-5 h-5 text-[#4d4632]" />
                <h2 className="font-bold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', color: '#1b1b1e' }}>Original Document</h2>
              </div>
              <button
                onClick={() => setShowOriginal(!showOriginal)}
                className="font-bold underline hover:text-[#735c00] transition-colors text-sm"
                style={{ fontFamily: 'Plus Jakarta Sans', color: '#1b1b1e' }}
              >
                {showOriginal ? (
                  <>
                    <ChevronUp className="w-4 h-4 inline mr-1" /> Collapse
                  </>
                ) : (
                  <>
                    <ChevronDown className="w-4 h-4 inline mr-1" /> Expand
                  </>
                )}
              </button>
            </div>
            <div className={`space-y-3 text-[#4d4632] text-sm bg-white p-4 rounded-lg shadow-sm ${!showOriginal ? 'hidden' : ''}`} style={{ fontFamily: 'Plus Jakarta Sans', border: '2px solid #1b1b1e' }}>
              <p className="italic">{document.original_text}</p>
            </div>
          </section>
        )}

        {/* Audio Playback - Only if audio exists */}
        {hasAudio && (
          <section className="bg-white rounded-xl p-6 md:p-8 shadow-[6px_6px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <FileAudio className="w-5 h-5 text-[#735c00]" />
                <h3 className="font-extrabold" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>Audio Playback</h3>
              </div>
            </div>
            <audio
              controls
              className="w-full"
              src={audioUrl}
              onError={() => {
                setError('Unable to load audio file');
              }}
            />
            <p className="font-sm text-xs text-[#4d4632] mt-2" style={{ fontFamily: 'Plus Jakarta Sans' }}>
              Audio playback of the simplified document. If the player doesn't work, the audio file may not be available.
            </p>
          </section>
        )}

        {/* Back to History Link */}
        <div className="flex justify-center">
          <Link
            to="/history"
            className="inline-flex items-center gap-2 bg-white text-[#1b1b1e] font-bold px-6 py-3 rounded-xl shadow-[2px_2px_0px_#1b1b1e] hover:bg-[#f6f2f7] hover:translate-x-0.5 hover:translate-y-0.5 active:shadow-none transition-all"
            style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', textDecoration: 'none' }}
          >
            <ArrowLeft className="w-5 h-5" />
            <span>Back to Document History</span>
          </Link>
        </div>
      </div>
    </div>
  );
}