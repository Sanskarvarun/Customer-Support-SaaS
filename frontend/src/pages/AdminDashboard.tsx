import { useEffect, useState } from 'react';
import { MessageSquare, Ticket, TrendingUp, AlertCircle, CheckCircle, Clock } from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, Legend
} from 'recharts';
import { Sidebar } from '../components/common/Sidebar';
import { AdminAnalytics } from '../types';
import { adminService } from '../services/tickets';

const COLORS = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#3b82f6'];

const SENTIMENT_COLORS: Record<string, string> = {
  positive: '#10b981',
  neutral: '#64748b',
  frustrated: '#f59e0b',
  angry: '#ef4444',
};

const PRIORITY_COLORS: Record<string, string> = {
  low: '#64748b',
  medium: '#3b82f6',
  high: '#f59e0b',
  urgent: '#ef4444',
};

interface StatCardProps {
  label: string;
  value: string | number;
  icon: React.ElementType;
  iconClass: string;
  subtext?: string;
}

function StatCard({ label, value, icon: Icon, iconClass, subtext }: StatCardProps) {
  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm text-slate-400">{label}</p>
          <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${iconClass}`}>
            <Icon size={18} />
          </div>
        </div>
        <p className="text-3xl font-bold text-white">{value}</p>
        {subtext && <p className="text-xs text-slate-500 mt-1">{subtext}</p>}
      </div>
    </div>
  );
}

export function AdminDashboard() {
  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    adminService.getAnalytics()
      .then(setAnalytics)
      .catch(() => setError('Failed to load analytics'))
      .finally(() => setIsLoading(false));
  }, []);

  const tooltipStyle = {
    backgroundColor: '#0f172a',
    border: '1px solid #1e293b',
    borderRadius: '8px',
    color: '#e2e8f0',
    fontSize: '12px',
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-7xl mx-auto px-6 py-8">
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-white">Analytics Dashboard</h1>
            <p className="text-slate-400 mt-1 text-sm">Real-time insights from AI customer support operations</p>
          </div>

          {isLoading && (
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
              {[1,2,3,4,5,6].map(i => (
                <div key={i} className="card p-6 skeleton h-28" />
              ))}
            </div>
          )}

          {error && (
            <div className="p-4 bg-red-950/50 border border-red-800/50 rounded-xl text-red-300 text-sm mb-8">
              {error}
            </div>
          )}

          {analytics && (
            <>
              {/* Stats Cards */}
              <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
                <StatCard
                  label="Total Conversations"
                  value={analytics.summary.total_conversations}
                  icon={MessageSquare}
                  iconClass="bg-brand-900/50 text-brand-400"
                />
                <StatCard
                  label="AI Resolved"
                  value={analytics.summary.ai_resolved}
                  icon={CheckCircle}
                  iconClass="bg-emerald-900/50 text-emerald-400"
                  subtext={`${analytics.summary.resolution_rate}% resolution rate`}
                />
                <StatCard
                  label="Escalated"
                  value={analytics.summary.escalated}
                  icon={AlertCircle}
                  iconClass="bg-amber-900/50 text-amber-400"
                />
                <StatCard
                  label="Open Tickets"
                  value={analytics.summary.open_tickets}
                  icon={Ticket}
                  iconClass="bg-red-900/50 text-red-400"
                />
                <StatCard
                  label="Total Tickets"
                  value={analytics.summary.total_tickets}
                  icon={Clock}
                  iconClass="bg-purple-900/50 text-purple-400"
                />
                <StatCard
                  label="Resolution Rate"
                  value={`${analytics.summary.resolution_rate}%`}
                  icon={TrendingUp}
                  iconClass="bg-blue-900/50 text-blue-400"
                />
              </div>

              {/* Charts */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Conversations over time */}
                <div className="card lg:col-span-2">
                  <div className="card-header">
                    <h3 className="font-semibold text-white text-sm">Conversations Over Time (Last 30 Days)</h3>
                  </div>
                  <div className="card-body pt-4">
                    {analytics.conversations_over_time.length === 0 ? (
                      <div className="h-48 flex items-center justify-center text-slate-500 text-sm">No data yet</div>
                    ) : (
                      <ResponsiveContainer width="100%" height={200}>
                        <LineChart data={analytics.conversations_over_time}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                          <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} />
                          <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
                          <Tooltip contentStyle={tooltipStyle} />
                          <Line
                            type="monotone"
                            dataKey="count"
                            stroke="#6366f1"
                            strokeWidth={2}
                            dot={false}
                            activeDot={{ r: 4, fill: '#6366f1' }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>

                {/* Ticket Categories */}
                <div className="card">
                  <div className="card-header">
                    <h3 className="font-semibold text-white text-sm">Ticket Categories</h3>
                  </div>
                  <div className="card-body pt-4">
                    {analytics.ticket_categories.length === 0 ? (
                      <div className="h-48 flex items-center justify-center text-slate-500 text-sm">No tickets yet</div>
                    ) : (
                      <ResponsiveContainer width="100%" height={200}>
                        <PieChart>
                          <Pie
                            data={analytics.ticket_categories}
                            dataKey="count"
                            nameKey="category"
                            cx="50%"
                            cy="50%"
                            outerRadius={80}
                            label={({ category, count }) => `${category} (${count})`}
                            labelLine={false}
                          >
                            {analytics.ticket_categories.map((_, i) => (
                              <Cell key={i} fill={COLORS[i % COLORS.length]} />
                            ))}
                          </Pie>
                          <Tooltip contentStyle={tooltipStyle} />
                        </PieChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>

                {/* Sentiment Distribution */}
                <div className="card">
                  <div className="card-header">
                    <h3 className="font-semibold text-white text-sm">Customer Sentiment</h3>
                  </div>
                  <div className="card-body pt-4">
                    {analytics.sentiment_distribution.length === 0 ? (
                      <div className="h-48 flex items-center justify-center text-slate-500 text-sm">No messages yet</div>
                    ) : (
                      <ResponsiveContainer width="100%" height={200}>
                        <BarChart data={analytics.sentiment_distribution}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                          <XAxis dataKey="sentiment" tick={{ fill: '#64748b', fontSize: 11 }} />
                          <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
                          <Tooltip contentStyle={tooltipStyle} />
                          <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                            {analytics.sentiment_distribution.map((entry, i) => (
                              <Cell key={i} fill={SENTIMENT_COLORS[entry.sentiment] || '#6366f1'} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
