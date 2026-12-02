import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getHistory, deleteHistory, type HistoryItem } from '../services/api';
import {
  FileText,
  Eye,
  Trash2,
  Search,
  Shield,
  Calendar,
  X,
  Loader2,
  AlertCircle,
} from 'lucide-react';

function DocumentList({ documents, onDelete }: { 
  documents: HistoryItem[]; 
  onDelete: (doc: HistoryItem) => void;
}) {
  if (documents.length === 0) {
    return (
      <div className="bg-white border-2 border-[#1b1b1e] rounded-xl p-12 text-center shadow-[4px_4px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
        <FileText className="mx-auto mb-4 text-[#735c00]" size={48} />
        <p className="font-bold text-[#1b1b1e] mb-2" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem' }}>
          No documents match your search
        </p>
        <p className="text-[#4d4632] mb-6" style={{ fontFamily: 'Plus Jakarta Sans' }}>
          Try a different search term or clear the search.
        </p>
        <button
          onClick={() => window.location.reload()}
          className="inline-flex items-center gap-2 px-6 py-3 bg-black text-white font-bold rounded-xl shadow-[2px_2px_0px_#735c00]"
          style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}
        >
          <X className="w-4 h-4" />
          Clear Search
        </button>
      </div>
    );
  }

  return (
    <div className="grid gap-4">
      {documents.map(doc => (
        <article
          key={doc.id}
          className="doc-card bg-white border-2 border-[#1b1b1e] rounded-xl p-4 md:p-6 shadow-[4px_4px_0px_#1b1b1e] hover:-translate-y-0.5 transition-transform duration-150 flex flex-col gap-4"
          style={{ border: '3px solid #1b1b1e' }}
        >
          <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
            <div className="flex items-start gap-4 flex-1 min-w-0">
              <div className="w-12 h-12 rounded-lg bg-[#FACC15] border-2 border-[#1b1b1e] flex items-center justify-center shrink-0 shadow-[2px_2px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e' }}>
                <FileText className="w-6 h-6 text-[#1b1b1e]" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2 flex-wrap mb-2">
                  <span className="inline-flex items-center gap-1 bg-[#FEF9C3] text-[#231b00] font-bold text-xs px-2.5 py-1 rounded-full shadow-[1px_1px_0px_#1b1b1e]" style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}>
                    <Shield className="w-3 h-3 text-[#735c00]" />
                    <span>Simplified · Grade {doc.readability.simplified_grade?.toFixed(1) || '5.0'}</span>
                  </span>
                </div>
                <h2 className="font-extrabold truncate" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem', color: '#1b1b1e' }}>
                  {doc.filename || `Document ${doc.document_id}`}
                </h2>
                <div className="flex items-center gap-3 text-sm text-[#4d4632] mt-1 flex-wrap">
                  <span className="inline-flex items-center gap-1 text-[#1b1b1e] font-semibold" style={{ fontFamily: 'Plus Jakarta Sans' }}>
                    <Calendar className="w-3.5 h-3.5" />
                    {formatDate(doc.created_at)}
                  </span>
                  {doc.filename && (
                    <span className="truncate font-mono text-[11px]" style={{ color: '#4d4632', fontFamily: 'monospace' }}>{doc.filename}</span>
                  )}
                </div>
                {doc.simplified_text && (
                  <p className="text-[#4d4632] mt-3 line-clamp-3" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '0.875rem', lineHeight: '1.6' }}>
                    {doc.simplified_text}
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2 pt-3 border-t border-[#e4e1e5]">
            <div className="flex items-center gap-2 text-xs font-bold text-[#4d4632]" style={{ fontFamily: 'Plus Jakarta Sans' }}>
              <Shield className="w-3.5 h-3.5 text-[#735c00]" />
              <span>Verified</span>
            </div>
            <div className="flex items-center gap-2 justify-end">
              <Link
                to={`/history/${doc.id}`}
                className="inline-flex items-center gap-1.5 px-4 py-2 border-2 border-[#1b1b1e] rounded-lg bg-black text-white hover:bg-[#303033] shadow-[2px_2px_0px_#735c00] hover:shadow-[1px_1px_0px_#735c00] active:shadow-none transition-all font-bold text-xs"
                style={{ fontFamily: 'Plus Jakarta Sans' }}
              >
                <Eye className="w-3.5 h-3.5" />
                <span>View Document</span>
              </Link>
              <button
                onClick={() => onDelete(doc)}
                className="inline-flex items-center gap-1.5 px-3 py-2 border-2 border-[#1b1b1e] rounded-lg bg-white hover:bg-red-100 hover:text-red-700 text-[#1b1b1e] shadow-[2px_2px_0px_#1b1b1e] hover:shadow-[1px_1px_0px_#1b1b1e] active:shadow-none transition-all font-bold text-xs"
                title="Delete document"
                style={{ fontFamily: 'Plus Jakarta Sans' }}
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete</span>
              </button>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}

function LoadingState() {
  return (
    <div className="flex items-center justify-center py-12">
      <Loader2 className="w-10 h-10 border-4 border-black border-t-transparent rounded-full animate-spin text-black" />
    </div>
  );
}

function ErrorState({ error, onRetry }: { error: string; onRetry: () => void }) {
  return (
    <div className="bg-white border-2 border-red-500 rounded-xl p-6 text-center shadow-[4px_4px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
      <AlertCircle className="mx-auto mb-4 text-red-500" size={48} />
      <p className="font-bold text-red-700 mb-2" style={{ fontFamily: 'Plus Jakarta Sans' }}>Error loading documents</p>
      <p className="text-red-600 mb-4" style={{ fontFamily: 'Plus Jakarta Sans' }}>{error}</p>
      <button
        onClick={onRetry}
        className="px-6 py-2 bg-black text-white font-bold rounded-lg shadow-[2px_2px_0px_#1b1b1e]"
        style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}
      >
        Retry
      </button>
    </div>
  );
}

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffHours < 1) return 'Today';
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
};

export function History() {
  const { user } = useAuth();

  const [documents, setDocuments] = useState<HistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  const fetchDocuments = useCallback(async () => {
    if (!user) return;
    setIsLoading(true);
    setError(null);
    try {
      const response = await getHistory({
        search: searchQuery || undefined,
      });
      setDocuments(response.items);
    } catch (err: any) {
      setError(err.message || 'Failed to load documents');
    } finally {
      setIsLoading(false);
    }
  }, [user, searchQuery]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const handleSearch = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearchQuery(e.target.value);
  };

  const handleDeleteClick = async (doc: HistoryItem) => {
    if (!window.confirm('Delete this document? This action cannot be undone.')) return;
    try {
      await deleteHistory(doc.id);
      fetchDocuments();
    } catch (err: any) {
      setError(err.message || 'Failed to delete document');
    }
  };

  const filteredDocuments = documents.filter(doc => 
    doc.filename?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    doc.document_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
    doc.simplified_text?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (!user) return null;

  return (
    <div className="w-full bg-[#FACC15] px-4 sm:px-6 lg:px-12 py-6 lg:py-8 min-h-screen">
      <div className="max-w-4xl mx-auto flex flex-col gap-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-2">
          <div>
            <h1 className="font-extrabold tracking-tight leading-none" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: 'clamp(1.75rem, 4vw, 2.5rem)', lineHeight: '1.1', color: '#1b1b1e' }}>
              My Document History
            </h1>
            <p className="font-medium mt-1" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem', lineHeight: '1.6', color: '#4d4632' }}>
              All your simplified documents in one place.
            </p>
          </div>
        </div>

        {/* Search */}
        <div className="bg-white border-2 border-[#1b1b1e] rounded-xl p-4 md:p-6 shadow-[4px_4px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
          <div className="relative flex-1">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none text-[22px]" style={{ color: '#1b1b1e' }} />
            <input
              className="w-full pl-11 pr-4 py-3 bg-white text-[#1b1b1e] border-2 border-[#1b1b1e] rounded-lg placeholder:text-[#5e5e5e] focus:outline-none focus:ring-2 focus:ring-[#1b1b1e] focus:border-[#1b1b1e] shadow-[2px_2px_0px_#1b1b1e]"
              id="document-search-input"
              placeholder="Search your documents..."
              type="text"
              value={searchQuery}
              onChange={handleSearch}
              style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1rem' }}
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 p-1 text-[#5e5e5e] hover:text-[#1b1b1e] transition-colors"
                aria-label="Clear search"
              >
                <X className="w-5 h-5" />
              </button>
            )}
          </div>
        </div>

        {/* Document List */}
        <div className="flex flex-col gap-4" id="history-container-populated">
          {isLoading ? (
            <LoadingState />
          ) : error ? (
            <ErrorState error={error} onRetry={fetchDocuments} />
          ) : filteredDocuments.length === 0 ? (
            <div className="bg-white border-2 border-[#1b1b1e] rounded-xl p-12 text-center shadow-[4px_4px_0px_#1b1b1e]" style={{ border: '3px solid #1b1b1e' }}>
              <p className="font-bold text-[#1b1b1e] mb-2" style={{ fontFamily: 'Plus Jakarta Sans', fontSize: '1.125rem' }}>
                You haven't simplified any documents yet.
              </p>
              <p className="text-[#4d4632] mb-6" style={{ fontFamily: 'Plus Jakarta Sans' }}>
                Start simplifying documents to see them here.
              </p>
              <Link
                to="/"
                className="inline-flex items-center gap-2 px-6 py-3 bg-black text-white font-bold rounded-xl shadow-[2px_2px_0px_#735c00]"
                style={{ border: '2px solid #1b1b1e', fontFamily: 'Plus Jakarta Sans' }}
              >
                <FileText className="w-4 h-4" />
                Simplify a Document
              </Link>
            </div>
          ) : (
            <DocumentList
              documents={filteredDocuments}
              onDelete={handleDeleteClick}
            />
          )}
        </div>
      </div>
    </div>
  );
}