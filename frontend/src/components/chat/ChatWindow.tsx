import { useEffect, useRef, useState } from 'react';
import { Send, Loader2, RefreshCw, Bot, User } from 'lucide-react';
import { Message, CitationSource, ChatResponse } from '../../types';
import { formatDateTime } from '../../utils/formatters';
import { CitationCard } from './CitationCard';
import { OrderStatusCard } from './OrderStatusCard';
import { QuickActions } from './QuickActions';

interface LocalMessage extends Message {
  citations?: CitationSource[];
  isTyping?: boolean;
}

interface ChatWindowProps {
  messages: LocalMessage[];
  onSend: (text: string) => Promise<ChatResponse | void>;
  isLoading: boolean;
  error?: string | null;
  onRetry?: () => void;
  isNewConversation?: boolean;
}

export function ChatWindow({
  messages,
  onSend,
  isLoading,
  error,
  onRetry,
  isNewConversation,
}: ChatWindowProps) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const text = input.trim();
    if (!text || isLoading) return;
    setInput('');
    await onSend(text);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const INITIAL_GREETING: LocalMessage = {
    id: -1,
    conversation_id: -1,
    sender: 'assistant',
    content: "Hi! I'm the SupportFlow AI assistant. I can help you **track orders**, understand **return policies**, check **refunds**, **cancel eligible orders**, and connect you with our support team.\n\nHow can I help you today?",
    created_at: new Date().toISOString(),
  };

  const displayMessages = messages.length === 0 && isNewConversation
    ? [INITIAL_GREETING]
    : messages;

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-brand-600 rounded-xl flex items-center justify-center">
            <Bot size={18} className="text-white" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">SupportFlow AI Assistant</h2>
            <div className="flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse-slow" />
              <span className="text-xs text-slate-400">Online · Ready to help</span>
            </div>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
        {/* Quick actions if new chat */}
        {messages.length === 0 && isNewConversation && (
          <div className="animate-fade-in">
            <MessageBubble message={INITIAL_GREETING} />
            <div className="ml-12 mt-3">
              <QuickActions onAction={(text) => onSend(text)} disabled={isLoading} />
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={msg.id ?? i} className="animate-slide-up">
            <MessageBubble message={msg} />
            {msg.citations && msg.citations.length > 0 && (
              <div className="ml-12 mt-2 flex flex-wrap gap-2">
                {msg.citations.map((c, ci) => (
                  <CitationCard key={ci} citation={c} />
                ))}
              </div>
            )}
          </div>
        ))}

        {/* Typing indicator */}
        {isLoading && (
          <div className="flex items-start gap-3 animate-fade-in">
            <div className="w-8 h-8 rounded-full bg-brand-700 flex items-center justify-center shrink-0">
              <Bot size={14} className="text-brand-200" />
            </div>
            <div className="bg-slate-800 border border-slate-700 rounded-2xl rounded-tl-sm px-4 py-3">
              <div className="flex items-center gap-1">
                <div className="w-2 h-2 rounded-full bg-slate-400 typing-dot" />
                <div className="w-2 h-2 rounded-full bg-slate-400 typing-dot" />
                <div className="w-2 h-2 rounded-full bg-slate-400 typing-dot" />
              </div>
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="flex items-center justify-between p-3 bg-red-950/50 border border-red-800/50 rounded-xl text-sm text-red-300">
            <span>{error}</span>
            {onRetry && (
              <button onClick={onRetry} className="flex items-center gap-1 text-red-400 hover:text-red-300 ml-3">
                <RefreshCw size={14} />
                Retry
              </button>
            )}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="px-4 py-4 border-t border-slate-800">
        <form onSubmit={handleSubmit}>
          <div className="flex items-end gap-3 bg-slate-800 border border-slate-700 rounded-2xl px-4 py-3 focus-within:border-brand-500 transition-colors duration-150">
            <textarea
              ref={inputRef}
              id="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about your orders, returns, refunds..."
              rows={1}
              disabled={isLoading}
              className="flex-1 bg-transparent text-sm text-slate-100 placeholder-slate-500 resize-none focus:outline-none min-h-[24px] max-h-[120px] disabled:opacity-50"
              style={{ height: 'auto', overflowY: input.split('\n').length > 4 ? 'auto' : 'hidden' }}
              onInput={(e) => {
                const t = e.currentTarget;
                t.style.height = 'auto';
                t.style.height = `${Math.min(t.scrollHeight, 120)}px`;
              }}
            />
            <button
              type="submit"
              id="chat-send-btn"
              disabled={!input.trim() || isLoading}
              className="w-8 h-8 bg-brand-600 hover:bg-brand-700 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-xl flex items-center justify-center shrink-0 transition-all duration-150"
            >
              {isLoading ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <Send size={14} />
              )}
            </button>
          </div>
          <p className="text-center text-xs text-slate-600 mt-2">
            Press <kbd className="px-1 py-0.5 bg-slate-800 rounded text-slate-500">Enter</kbd> to send · <kbd className="px-1 py-0.5 bg-slate-800 rounded text-slate-500">Shift+Enter</kbd> for new line
          </p>
        </form>
      </div>
    </div>
  );
}

function MessageBubble({ message }: { message: LocalMessage }) {
  const isUser = message.sender === 'user';

  const formatContent = (content: string) => {
    // Basic markdown-style formatting
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code class="px-1 py-0.5 bg-slate-700 rounded text-xs font-mono">$1</code>')
      .replace(/\n/g, '<br/>');
  };

  return (
    <div className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
        isUser ? 'bg-brand-800' : 'bg-slate-700'
      }`}>
        {isUser ? (
          <User size={14} className="text-brand-200" />
        ) : (
          <Bot size={14} className="text-slate-300" />
        )}
      </div>

      {/* Bubble */}
      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div className={`px-4 py-2.5 rounded-2xl text-sm leading-relaxed ${
          isUser
            ? 'bg-brand-600 text-white rounded-tr-sm'
            : 'bg-slate-800 border border-slate-700 text-slate-100 rounded-tl-sm'
        }`}>
          <div
            dangerouslySetInnerHTML={{ __html: formatContent(message.content) }}
          />
        </div>
        <time className="text-xs text-slate-600 px-1">
          {formatDateTime(message.created_at)}
        </time>
      </div>
    </div>
  );
}
