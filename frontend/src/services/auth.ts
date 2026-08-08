import api from './api';
import { User } from '../types';

export interface LoginData { email: string; password: string; }
export interface RegisterData { name: string; email: string; password: string; }

export const authService = {
  async login(data: LoginData): Promise<{ access_token: string }> {
    const res = await api.post('/auth/login', data);
    return res.data;
  },

  async register(data: RegisterData): Promise<{ access_token: string }> {
    const res = await api.post('/auth/register', data);
    return res.data;
  },

  async getMe(): Promise<User> {
    const res = await api.get('/auth/me');
    return res.data;
  },

  async logout(): Promise<void> {
    await api.post('/auth/logout');
    localStorage.removeItem('sf_token');
  },
};
