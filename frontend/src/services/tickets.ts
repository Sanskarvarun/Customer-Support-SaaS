import api from './api';
import { SupportTicket, AdminAnalytics, AdminConversation, AdminTicket } from '../types';

export const ticketsService = {
  async listTickets(): Promise<SupportTicket[]> {
    const res = await api.get('/tickets');
    return res.data;
  },

  async getTicket(ticketNumber: string): Promise<SupportTicket> {
    const res = await api.get(`/tickets/${ticketNumber}`);
    return res.data;
  },

  async createTicket(data: {
    subject: string;
    description: string;
    category: string;
    priority: string;
  }): Promise<SupportTicket> {
    const res = await api.post('/tickets', data);
    return res.data;
  },
};

export const adminService = {
  async getAnalytics(): Promise<AdminAnalytics> {
    const res = await api.get('/admin/analytics');
    return res.data;
  },

  async listConversations(params?: {
    status?: string;
    category?: string;
    sentiment?: string;
    skip?: number;
    limit?: number;
  }): Promise<AdminConversation[]> {
    const res = await api.get('/admin/conversations', { params });
    return res.data;
  },

  async getConversationMessages(conversationId: number) {
    const res = await api.get(`/admin/conversations/${conversationId}/messages`);
    return res.data;
  },

  async listTickets(params?: {
    status?: string;
    priority?: string;
    category?: string;
    skip?: number;
    limit?: number;
  }): Promise<AdminTicket[]> {
    const res = await api.get('/admin/tickets', { params });
    return res.data;
  },

  async updateTicketStatus(ticketNumber: string, status: string) {
    const res = await api.patch(`/admin/tickets/${ticketNumber}/status`, { status });
    return res.data;
  },
};
