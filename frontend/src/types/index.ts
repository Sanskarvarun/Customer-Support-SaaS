// Auth
export interface User {
  id: number;
  name: string;
  email: string;
  role: 'customer' | 'admin';
  created_at: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
}

// Chat
export interface CitationSource {
  document_name: string;
  section: string;
  chunk_id: string;
  content: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  sender: 'user' | 'assistant' | 'system';
  content: string;
  category?: string;
  sentiment?: string;
  created_at: string;
}

export interface ChatResponse {
  message: string;
  conversation_id: number;
  message_id: number;
  category?: string;
  sentiment?: string;
  citations?: CitationSource[];
  requires_confirmation?: boolean;
  pending_action?: string;
  pending_action_data?: Record<string, unknown>;
}

export interface Conversation {
  id: number;
  title?: string;
  status: 'active' | 'resolved' | 'escalated';
  created_at: string;
  updated_at: string;
  message_count: number;
}

// Orders
export interface Product {
  id: number;
  name: string;
  category?: string;
  price: number;
  sku: string;
}

export interface OrderItem {
  id: number;
  product_id: number;
  product?: Product;
  quantity: number;
  unit_price: number;
}

export interface Payment {
  id: number;
  payment_method: string;
  payment_status: string;
  transaction_id?: string;
  amount: number;
  created_at: string;
}

export type OrderStatus =
  | 'processing'
  | 'confirmed'
  | 'shipped'
  | 'out_for_delivery'
  | 'delivered'
  | 'cancelled'
  | 'returned'
  | 'refunded';

export interface Order {
  id: number;
  order_number: string;
  status: OrderStatus;
  total_amount: number;
  tracking_number?: string;
  estimated_delivery?: string;
  delivered_at?: string;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  payment?: Payment;
  item_count: number;
}

// Tickets
export type TicketPriority = 'low' | 'medium' | 'high' | 'urgent';
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed';

export interface SupportTicket {
  id: number;
  ticket_number: string;
  user_id: number;
  conversation_id?: number;
  category: string;
  priority: TicketPriority;
  status: TicketStatus;
  subject: string;
  description: string;
  created_at: string;
  updated_at: string;
  user_name?: string;
  user_email?: string;
}

// Admin
export interface AdminAnalytics {
  summary: {
    total_conversations: number;
    ai_resolved: number;
    escalated: number;
    open_tickets: number;
    total_tickets: number;
    resolution_rate: number;
  };
  conversations_over_time: Array<{ date: string; count: number }>;
  ticket_categories: Array<{ category: string; count: number }>;
  sentiment_distribution: Array<{ sentiment: string; count: number }>;
  ticket_priorities: Array<{ priority: string; count: number }>;
}

export interface AdminConversation {
  id: number;
  title?: string;
  status: string;
  customer_name: string;
  customer_email: string;
  category?: string;
  sentiment?: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface AdminTicket {
  id: number;
  ticket_number: string;
  customer_name: string;
  customer_email: string;
  subject: string;
  category: string;
  priority: string;
  status: string;
  created_at: string;
  updated_at: string;
}
