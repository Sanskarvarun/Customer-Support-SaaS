import { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react';
import { CitationSource } from '../../types';

interface CitationCardProps {
  citation: CitationSource;
}

export function CitationCard({ citation }: CitationCardProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="inline-block max-w-xs">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-2 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 hover:border-slate-600 rounded-lg text-xs text-slate-300 transition-all duration-150"
      >
        <BookOpen size={12} className="text-brand-400 shrink-0" />
        <span className="font-medium truncate max-w-[120px]">{citation.document_name}</span>
        {citation.section && (
          <span className="text-slate-500 truncate max-w-[80px]">· {citation.section}</span>
        )}
        {expanded ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
      </button>

      {expanded && (
        <div className="mt-1 p-3 bg-slate-800 border border-slate-700 rounded-lg text-xs text-slate-400 leading-relaxed max-w-sm animate-fade-in">
          <p className="font-medium text-slate-300 mb-1">{citation.document_name} — {citation.section}</p>
          <p className="line-clamp-6">{citation.content}</p>
        </div>
      )}
    </div>
  );
}
