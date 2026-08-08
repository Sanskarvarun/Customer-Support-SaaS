import { useEffect, useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { Sidebar } from '../components/common/Sidebar';
import { AdminTicket } from '../types';
import { adminService } from '../services/tickets';
import { formatDate, getPriorityConfig, getTicketStatusConfig } from '../utils/formatters';

const STATUS_OPTIONS = ['open', 'in_progress', 'resolved', 'closed'];

export function AdminTickets() {
  const [tickets, setTickets] = useState<AdminTicket[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  const load = async () => {
    setIsLoading(true);
    try {
      const data = await adminService.listTickets({
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
      });
      setTickets(data);
    } catch {
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { load(); }, [statusFilter, priorityFilter]);

  const handleStatusChange = async (ticketNumber: string, newStatus: string) => {
    setUpdatingId(ticketNumber);
    try {
      await adminService.updateTicketStatus(ticketNumber, newStatus);
      setTickets(prev => prev.map(t =>
        t.ticket_number === ticketNumber ? { ...t, status: newStatus } : t
      ));
    } catch {
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-6xl mx-auto px-6 py-8">
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-white">Support Tickets</h1>
            <p className="text-slate-400 mt-1 text-sm">Manage all customer support tickets</p>
          </div>

          {/* Filters */}
          <div className="flex gap-3 mb-6">
            <select
              value={statusFilter}
              onChange={e => setStatusFilter(e.target.value)}
              className="input-field w-auto"
            >
              <option value="">All Statuses</option>
              <option value="open">Open</option>
              <option value="in_progress">In Progress</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </select>
            <select
              value={priorityFilter}
              onChange={e => setPriorityFilter(e.target.value)}
              className="input-field w-auto"
            >
              <option value="">All Priorities</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>

          {/* Table */}
          <div className="card overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="table-header text-left px-4 py-3">Ticket</th>
                  <th className="table-header text-left px-4 py-3">Customer</th>
                  <th className="table-header text-left px-4 py-3">Subject</th>
                  <th className="table-header text-left px-4 py-3">Category</th>
                  <th className="table-header text-left px-4 py-3">Priority</th>
                  <th className="table-header text-left px-4 py-3">Status</th>
                  <th className="table-header text-left px-4 py-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {isLoading ? (
                  Array.from({ length: 6 }).map((_, i) => (
                    <tr key={i}>
                      {Array.from({ length: 7 }).map((_, j) => (
                        <td key={j} className="px-4 py-3">
                          <div className="skeleton h-3 rounded w-full" />
                        </td>
                      ))}
                    </tr>
                  ))
                ) : tickets.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-12 text-center text-slate-500">No tickets found</td>
                  </tr>
                ) : (
                  tickets.map((ticket) => {
                    const priCfg = getPriorityConfig(ticket.priority);
                    const staCfg = getTicketStatusConfig(ticket.status);
                    const isUpdating = updatingId === ticket.ticket_number;

                    return (
                      <tr key={ticket.id} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-4 py-3">
                          <span className="text-xs font-mono text-brand-400">{ticket.ticket_number}</span>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-sm text-white font-medium">{ticket.customer_name}</p>
                          <p className="text-xs text-slate-500">{ticket.customer_email}</p>
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-sm text-slate-300 max-w-[160px] truncate">{ticket.subject}</p>
                        </td>
                        <td className="px-4 py-3">
                          <span className="text-xs text-slate-400 capitalize">
                            {ticket.category.replace('_', ' ')}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <span className={priCfg.badgeClass}>{priCfg.label}</span>
                        </td>
                        <td className="px-4 py-3">
                          <div className="relative">
                            <select
                              value={ticket.status}
                              onChange={e => handleStatusChange(ticket.ticket_number, e.target.value)}
                              disabled={isUpdating}
                              className={`text-xs rounded-lg px-2 py-1 border appearance-none pr-6 cursor-pointer transition-colors ${staCfg.badgeClass.includes('green') ? 'bg-emerald-900/50 border-emerald-700/50 text-emerald-300' : staCfg.badgeClass.includes('blue') ? 'bg-blue-900/50 border-blue-700/50 text-blue-300' : staCfg.badgeClass.includes('yellow') ? 'bg-amber-900/50 border-amber-700/50 text-amber-300' : 'bg-slate-800 border-slate-700 text-slate-400'} focus:outline-none disabled:opacity-50`}
                            >
                              {STATUS_OPTIONS.map(s => (
                                <option key={s} value={s} className="bg-slate-900 text-slate-200">
                                  {s.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}
                                </option>
                              ))}
                            </select>
                            <ChevronDown size={10} className="absolute right-1.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <span className="text-xs text-slate-400">{formatDate(ticket.created_at)}</span>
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
