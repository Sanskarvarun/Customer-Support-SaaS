import { Package, RefreshCw, RotateCcw, HelpCircle, Headphones } from 'lucide-react';

interface QuickActionsProps {
  onAction: (text: string) => void;
  disabled?: boolean;
}

const QUICK_ACTIONS = [
  { icon: Package,      label: 'Track my order',      text: 'I want to track my order' },
  { icon: RotateCcw,    label: 'Return an item',      text: 'I want to return an item' },
  { icon: RefreshCw,    label: 'Check refund',        text: 'I want to check my refund status' },
  { icon: HelpCircle,   label: 'Cancellation policy', text: 'What is your cancellation policy?' },
  { icon: Headphones,   label: 'Talk to support',     text: 'I need to talk to a human support agent' },
];

export function QuickActions({ onAction, disabled }: QuickActionsProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {QUICK_ACTIONS.map(({ icon: Icon, label, text }) => (
        <button
          key={label}
          onClick={() => onAction(text)}
          disabled={disabled}
          className="flex items-center gap-2 px-3 py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 hover:border-brand-600 rounded-xl text-xs text-slate-300 hover:text-white transition-all duration-150 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Icon size={12} className="text-brand-400" />
          {label}
        </button>
      ))}
    </div>
  );
}
