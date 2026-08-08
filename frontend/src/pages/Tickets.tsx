import { useEffect, useState } from 'react';
import { Ticket, Plus, X } from 'lucide-react';
import { Sidebar } from '../components/common/Sidebar';
import { SupportTicket } from '../types';
import { ticketsService } from '../services/tickets';
import { formatDate, getPriorityConfig, getTicketStatusConfig } from '../utils/formatters';

export function Tickets() {
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newTicket, setNewTicket] = useState({ subject: '', description: '', category: 'other', priority: 'medium' });
  const [error, setError] = useState<string | null>(null);
  const [selectedTicket, setSelectedTicket] = useState<SupportTicket | null>(null);

  useEffect(() => {
    ticketsService.listTickets()
      .then(setTickets)
      .catch(() => setError('Failed to load tickets'))
      .finally(() => setIsLoading(false));
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const ticket = await ticketsService.createTicket(newTicket);
      setTickets(prev => [ticket, ...prev]);
      setShowCreate(false);
      setNewTicket({ subject: '', description: '', category: 'other', priority: 'medium' });
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to create ticket');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-6 py-8">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-2xl font-bold text-white">Support Tickets</h1>
              <p className="text-slate-400 mt-1 text-sm">Track and manage your support requests</p>
            </div>
            <button
              onClick={() => setShowCreate(true)}
              className="btn-primary"
            >
              <Plus size={16} />
              New Ticket
            </button>
          </div>

          {/* Create Modal */}
          {showCreate && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 px-4 animate-fade-in">
              <div className="card w-full max-w-lg">
                <div className="card-header flex items-center justify-between">
                  <h3 className="font-semibold text-white">Create Support Ticket</h3>
                  <button onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-slate-200">
                    <X size={18} />
                  </button>
                </div>
                <div className="card-body">
                  <form onSubmit={handleCreate} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-300 mb-1.5">Subject</label>
                      <input
                        value={newTicket.subject}
                        onChange={e => setNewTicket(p => ({ ...p, subject: e.target.value }))}
                        className="input-field"
                        placeholder="Brief description of your issue"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-slate-300 mb-1.5">Description</label>
                      <textarea
                        value={newTicket.description}
                        onChange={e => setNewTicket(p => ({ ...p, description: e.target.value }))}
                        className="input-field min-h-[100px] resize-y"
                        placeholder="Describe your issue in detail..."
                        required
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-sm font-medium text-slate-300 mb-1.5">Category</label>
                        <select
                          value={newTicket.category}
                          onChange={e => setNewTicket(p => ({ ...p, category: e.target.value }))}
                          className="input-field"
                        >
                          <option value="order">Order</option>
                          <option value="delivery">Delivery</option>
                          <option value="return_">Return</option>
                          <option value="refund">Refund</option>
                          <option value="cancellation">Cancellation</option>
                          <option value="payment">Payment</option>
                          <option value="damaged_item">Damaged Item</option>
                          <option value="wrong_item">Wrong Item</option>
                          <option value="account">Account</option>
                          <option value="other">Other</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-300 mb-1.5">Priority</label>
                        <select
                          value={newTicket.priority}
                          onChange={e => setNewTicket(p => ({ ...p, priority: e.target.value }))}
                          className="input-field"
                        >
                          <option value="low">Low</option>
                          <option value="medium">Medium</option>
                          <option value="high">High</option>
                          <option value="urgent">Urgent</option>
                        </select>
                      </div>
                    </div>
                    <div className="flex justify-end gap-3 pt-2">
                      <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
                      <button type="submit" disabled={creating} className="btn-primary">
                        {creating ? 'Creating...' : 'Create Ticket'}
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            </div>
          )}

          {/* Ticket Detail Modal */}
          {selectedTicket && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 px-4 animate-fade-in">
              <div className="card w-full max-w-lg">
                <div className="card-header flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-white">{selectedTicket.ticket_number}</h3>
                    <p className="text-xs text-slate-400 mt-0.5">{selectedTicket.subject}</p>
                  </div>
                  <button onClick={() => setSelectedTicket(null)} className="text-slate-400 hover:text-slate-200">
                    <X size={18} />
                  </button>
                </div>
                <div className="card-body space-y-4">
                  <div className="flex gap-2">
                    <span className={getPriorityConfig(selectedTicket.priority).badgeClass}>
                      {getPriorityConfig(selectedTicket.priority).label}
                    </span>
                    <span className={getTicketStatusConfig(selectedTicket.status).badgeClass}>
                      {getTicketStatusConfig(selectedTicket.status).label}
                    </span>
                    <span className="badge badge-slate capitalize">{selectedTicket.category.replace('_', ' ')}</span>
                  </div>
                  <p className="text-sm text-slate-300 leading-relaxed">{selectedTicket.description}</p>
                  <div className="text-xs text-slate-500 pt-2 border-t border-slate-800">
                    <p>Created: {formatDate(selectedTicket.created_at)}</p>
                    <p>Updated: {formatDate(selectedTicket.updated_at)}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {isLoading && (
            <div className="space-y-3">
              {[1, 2, 3].map(i => <div key={i} className="card p-6 skeleton h-20" />)}
            </div>
          )}

          {!isLoading && tickets.length === 0 && (
            <div className="text-center py-16">
              <Ticket size={48} className="text-slate-700 mx-auto mb-4" />
              <h3 className="text-slate-300 font-medium">No support tickets</h3>
              <p className="text-slate-500 text-sm mt-1">Create a ticket or chat with our AI for help</p>
            </div>
          )}

          <div className="space-y-3">
            {tickets.map((ticket) => {
              const priCfg = getPriorityConfig(ticket.priority);
              const staCfg = getTicketStatusConfig(ticket.status);
              return (
                <button
                  key={ticket.id}
                  onClick={() => setSelectedTicket(ticket)}
                  className="card w-full text-left hover:border-slate-700 transition-colors"
                >
                  <div className="card-body">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1.5">
                          <span className="text-xs font-mono text-slate-400">{ticket.ticket_number}</span>
                          <span className={priCfg.badgeClass}>{priCfg.label}</span>
                          <span className={staCfg.badgeClass}>{staCfg.label}</span>
                        </div>
                        <p className="text-sm font-medium text-white truncate">{ticket.subject}</p>
                        <p className="text-xs text-slate-400 mt-0.5 capitalize">{ticket.category.replace('_', ' ')} · {formatDate(ticket.created_at)}</p>
                      </div>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </main>
    </div>
  );
}
