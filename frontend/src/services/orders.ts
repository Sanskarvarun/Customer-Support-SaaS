import api from './api';
import { Order } from '../types';

export const ordersService = {
  async listOrders(): Promise<Order[]> {
    const res = await api.get('/orders');
    return res.data;
  },

  async getOrder(orderNumber: string): Promise<Order> {
    const res = await api.get(`/orders/${orderNumber}`);
    return res.data;
  },
};
