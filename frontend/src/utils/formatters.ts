import { OrderStatus, TicketPriority, TicketStatus } from '../types';

export function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function formatDateTime(dateStr: string): string {
  return new Date(dateStr).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return formatDate(dateStr);
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(amount);
}

export function getOrderStatusConfig(status: OrderStatus | string) {
  const configs: Record<string, { label: string; badgeClass: string; step: number }> = {
    processing:       { label: 'Processing',       badgeClass: 'badge-slate',  step: 0 },
    confirmed:        { label: 'Confirmed',         badgeClass: 'badge-blue',   step: 1 },
    shipped:          { label: 'Shipped',           badgeClass: 'badge-purple', step: 2 },
    out_for_delivery: { label: 'Out for Delivery',  badgeClass: 'badge-yellow', step: 3 },
    delivered:        { label: 'Delivered',         badgeClass: 'badge-green',  step: 4 },
    cancelled:        { label: 'Cancelled',         badgeClass: 'badge-red',    step: -1 },
    returned:         { label: 'Returned',          badgeClass: 'badge-yellow', step: -1 },
    refunded:         { label: 'Refunded',          badgeClass: 'badge-green',  step: -1 },
  };
  return configs[status] ?? { label: status, badgeClass: 'badge-slate', step: 0 };
}

export function getPriorityConfig(priority: TicketPriority | string) {
  const configs: Record<string, { label: string; badgeClass: string }> = {
    low:    { label: 'Low',    badgeClass: 'badge-slate' },
    medium: { label: 'Medium', badgeClass: 'badge-blue' },
    high:   { label: 'High',   badgeClass: 'badge-yellow' },
    urgent: { label: 'Urgent', badgeClass: 'badge-red' },
  };
  return configs[priority] ?? { label: priority, badgeClass: 'badge-slate' };
}

export function getTicketStatusConfig(status: TicketStatus | string) {
  const configs: Record<string, { label: string; badgeClass: string }> = {
    open:        { label: 'Open',        badgeClass: 'badge-blue' },
    in_progress: { label: 'In Progress', badgeClass: 'badge-yellow' },
    resolved:    { label: 'Resolved',    badgeClass: 'badge-green' },
    closed:      { label: 'Closed',      badgeClass: 'badge-slate' },
  };
  return configs[status] ?? { label: status, badgeClass: 'badge-slate' };
}

export function getSentimentConfig(sentiment: string) {
  const configs: Record<string, { label: string; badgeClass: string; emoji: string }> = {
    positive:   { label: 'Positive',   badgeClass: 'badge-green',  emoji: '😊' },
    neutral:    { label: 'Neutral',    badgeClass: 'badge-slate',  emoji: '😐' },
    frustrated: { label: 'Frustrated', badgeClass: 'badge-yellow', emoji: '😤' },
    angry:      { label: 'Angry',      badgeClass: 'badge-red',    emoji: '😠' },
  };
  return configs[sentiment] ?? { label: sentiment, badgeClass: 'badge-slate', emoji: '❓' };
}

export function getConversationStatusConfig(status: string) {
  const configs: Record<string, { label: string; badgeClass: string }> = {
    active:    { label: 'Active',    badgeClass: 'badge-blue' },
    resolved:  { label: 'Resolved', badgeClass: 'badge-green' },
    escalated: { label: 'Escalated', badgeClass: 'badge-red' },
  };
  return configs[status] ?? { label: status, badgeClass: 'badge-slate' };
}
