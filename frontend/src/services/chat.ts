import api from './api';
import { Conversation, Message, ChatResponse } from '../types';

export interface SendMessageData {
  message: string;
  conversation_id?: number;
  confirm_action?: boolean;
  pending_action?: string;
  pending_action_data?: Record<string, unknown>;
}

export const chatService = {
  async sendMessage(data: SendMessageData): Promise<ChatResponse> {
    const res = await api.post('/chat/message', data);
    return res.data;
  },

  async listConversations(): Promise<Conversation[]> {
    const res = await api.get('/chat/conversations');
    return res.data;
  },

  async getMessages(conversationId: number): Promise<Message[]> {
    const res = await api.get(`/chat/conversations/${conversationId}/messages`);
    return res.data;
  },
};
