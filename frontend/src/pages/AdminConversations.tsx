import { useEffect, useState } from 'react';
import { MessageSquare, Eye, X } from 'lucide-react';
import { Sidebar } from '../components/common/Sidebar';
import { AdminConversation } from '../types';
import { adminService } from '../services/tickets';
import { formatDate, getConversationStatusConfig, getSentimentConfig } from '../utils/formatters';

interface ConvMessage {
  id: number;
  sender: string;
  content: string;
  created_at: string;
  category?: string;
  sentiment?: string;
}

export function AdminConversations() {
  const [conversations, setConversations] = useState<AdminConversation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [sentimentFilter, setSentimentFilter] = useState('');
  const [selectedConv, setSelectedConv] = useState<{ conv: AdminConversation; messages: ConvMessage[] } | null>(null);
  const [loadingMessages, setLoadingMessages] = useState(false);

  const load = async () => {
    setIsLoading(true);
    try {
      const data = await adminService.listConversations({
        status: statusFilter || undefined,
        sentiment: sentimentFilter || undefined,
      });
      setConversations(data);
    } catch {
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { load(); }, [statusFilter, sentimentFilter]);

  const openConversation = async (conv: AdminConversation) => {
    setLoadingMessages(true);
    try {
      const data = await adminService.getConversationMessages(conv.id);
      setSelectedConv({ conv, messages: data.messages });
    } finally {
      setLoadingMessages(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-6xl mx-auto px-6 py-8">
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-white">Conversations</h1>
            <p className="text-slate-400 mt-1 text-sm">All customer AI conversations</p>
          </div>

          {/* Filters */}
          <div className="flex gap-3 mb-6">
            <select
              value={statusFilter}
              onChange={e => setStatusFilter(e.target.value)}
              className="input-field w-auto"
            >
              <option value="">All Statuses</option>
              <option value="active">Active</option>
              <option value="resolved">Resolved</option>
              <option value="escalated">Escalated</option>
            </select>
            <select
              value={sentimentFilter}
              onChange={e => setSentimentFilter(e.target.value)}
              className="input-field w-auto"
            >
              <option value="">All Sentiments</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="frustrated">Frustrated</option>
              <option value="angry">Angry</option>
            </select>
          </div>

          {/* Message Detail Modal */}
          {selectedConv && (
            <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4 animate-fade-in">
              <div className="card w-full max-w-2xl max-h-[80vh] flex flex-col">
                <div className="card-header flex items-center justify-between shrink-0">
                  <div>
                    <h3 className="font-semibold text-white">{selectedConv.conv.title || 'Conversation'}</h3>
                    <p className="text-xs text-slate-400">{selectedConv.conv.customer_name} · {selectedConv.messages.length} messages</p>
                  </div>
                  <button onClick={() => setSelectedConv(null)} className="text-slate-400 hover:text-slate-200">
                    <X size={18} />
                  </button>
                </div>
                <div className="overflow-y-auto p-4 space-y-3">
                  {selectedConv.messages.map((msg) => (
                    <div key={msg.id} className={`flex gap-3 ${msg.sender === 'user' ? 'flex-row-reverse' : ''}`}>
                      <div className={`max-w-[80%] px-3 py-2 rounded-xl text-sm ${
                        msg.sender === 'user'
                          ? 'bg-brand-700 text-white'
                          : 'bg-slate-800 border border-slate-700 text-slate-200'
                      }`}>
                        <p className="leading-relaxed">{msg.content}</p>
                        {msg.sentiment && (
                          <span className="text-xs opacity-60 block mt-1">{msg.sentiment}</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Table */}
          <div className="card overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="table-header text-left px-4 py-3">Customer</th>
                  <th className="table-header text-left px-4 py-3">Conversation</th>
                  <th className="table-header text-left px-4 py-3">Sentiment</th>
                  <th className="table-header text-left px-4 py-3">Status</th>
                  <th className="table-header text-left px-4 py-3">Date</th>
                  <th className="table-header text-right px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {isLoading ? (
                  Array.from({ length: 5 }).map((_, i) => (
                    <tr key={i}>
                      {Array.from({ length: 6 }).map((_, j) => (
                        <td key={j} className="px-4 py-3">
                          <div className="skeleton h-3 rounded w-full" />
                        </td>
                      ))}
                    </tr>
                  ))
                ) : conversations.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-12 text-center text-slate-500">No conversations found</td>
                  </tr>
                ) : (
                  conversations.map((conv) => {
                    const statusCfg = getConversationStatusConfig(conv.status);
                    const sentCfg = conv.sentiment ? getSentimentConfig(conv.sentiment) : null;
                    return (
                      <tr key={conv.id} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-4 py-3">
                          <p className="text-sm text-white font-medium">{conv.customer_name}</p>
                          <p className="text-xs text-slate-500">{conv.customer_email}</p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-sm text-slate-300 truncate max-w-[180px]">
                            {conv.title || 'New conversation'}
                          </p>
                          <p className="text-xs text-slate-500">{conv.message_count} messages</p>
                        </td>
                        <td className="px-4 py-3">
                          {sentCfg ? (
                            <span className={sentCfg.badgeClass}>{sentCfg.label}</span>
                          ) : (
                            <span className="text-slate-600 text-xs">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <span className={statusCfg.badgeClass}>{statusCfg.label}</span>
                        </td>
                        <td className="px-4 py-3">
                          <span className="text-xs text-slate-400">{formatDate(conv.created_at)}</span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            onClick={() => openConversation(conv)}
                            className="btn-ghost text-xs py-1"
                          >
                            <Eye size={12} />
                            View
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}
