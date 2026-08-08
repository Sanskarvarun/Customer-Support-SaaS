import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Package, Truck, X, RotateCcw, Eye, MessageSquare, Loader2 } from 'lucide-react';
import { Sidebar } from '../components/common/Sidebar';
import { Order } from '../types';
import { ordersService } from '../services/orders';
import { formatDate, formatCurrency, getOrderStatusConfig } from '../utils/formatters';

export function Orders() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    ordersService.listOrders()
      .then(setOrders)
      .catch(() => setError('Failed to load orders'))
      .finally(() => setIsLoading(false));
  }, []);

  const handleChatAction = (action: string, orderNumber: string) => {
    navigate('/chat', { state: { prefill: `${action} ${orderNumber}` } });
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-6 py-8">
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-white">My Orders</h1>
            <p className="text-slate-400 mt-1 text-sm">View and manage your order history</p>
          </div>

          {isLoading && (
            <div className="space-y-4">
              {[1, 2, 3].map(i => (
                <div key={i} className="card p-6">
                  <div className="skeleton h-4 w-32 mb-3 rounded" />
                  <div className="skeleton h-3 w-48 rounded" />
                </div>
              ))}
            </div>
          )}

          {error && (
            <div className="p-4 bg-red-950/50 border border-red-800/50 rounded-xl text-red-300 text-sm">
              {error}
            </div>
          )}

          {!isLoading && !error && orders.length === 0 && (
            <div className="text-center py-16">
              <Package size={48} className="text-slate-700 mx-auto mb-4" />
              <h3 className="text-slate-300 font-medium">No orders yet</h3>
              <p className="text-slate-500 text-sm mt-1">Your order history will appear here</p>
            </div>
          )}

          <div className="space-y-4">
            {orders.map((order) => {
              const statusCfg = getOrderStatusConfig(order.status);
              const canTrack = ['shipped', 'out_for_delivery', 'delivered'].includes(order.status);
              const canCancel = ['processing', 'confirmed'].includes(order.status);
              const canReturn = order.status === 'delivered';

              return (
                <div key={order.id} className="card hover:border-slate-700 transition-colors">
                  <div className="card-body">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-2">
                          <span className="text-white font-semibold text-sm">{order.order_number}</span>
                          <span className={statusCfg.badgeClass}>{statusCfg.label}</span>
                        </div>
                        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
                          <span>{formatDate(order.created_at)}</span>
                          <span>{order.item_count} item{order.item_count !== 1 ? 's' : ''}</span>
                          <span className="font-medium text-slate-300">{formatCurrency(order.total_amount)}</span>
                          {order.estimated_delivery && !['cancelled','returned','refunded'].includes(order.status) && (
                            <span>Est. delivery: {formatDate(order.estimated_delivery)}</span>
                          )}
                          {order.tracking_number && (
                            <span>Tracking: <span className="font-mono text-slate-300">{order.tracking_number}</span></span>
                          )}
                        </div>

                        {/* Items preview */}
                        {order.items.length > 0 && (
                          <div className="mt-3 flex flex-wrap gap-1">
                            {order.items.slice(0, 3).map((item) => (
                              <span key={item.id} className="text-xs px-2 py-1 bg-slate-800 rounded-md text-slate-400">
                                {item.product?.name ?? 'Product'} × {item.quantity}
                              </span>
                            ))}
                            {order.items.length > 3 && (
                              <span className="text-xs px-2 py-1 bg-slate-800 rounded-md text-slate-500">
                                +{order.items.length - 3} more
                              </span>
                            )}
                          </div>
                        )}
                      </div>

                      {/* Actions */}
                      <div className="flex flex-col gap-2 shrink-0">
                        {canTrack && (
                          <button
                            onClick={() => handleChatAction('Track my order', order.order_number)}
                            className="btn-secondary text-xs py-1.5"
                          >
                            <Truck size={12} />
                            Track
                          </button>
                        )}
                        {canCancel && (
                          <button
                            onClick={() => handleChatAction('Cancel order', order.order_number)}
                            className="btn-secondary text-xs py-1.5"
                          >
                            <X size={12} />
                            Cancel
                          </button>
                        )}
                        {canReturn && (
                          <button
                            onClick={() => handleChatAction('Return order', order.order_number)}
                            className="btn-secondary text-xs py-1.5"
                          >
                            <RotateCcw size={12} />
                            Return
                          </button>
                        )}
                        <button
                          onClick={() => handleChatAction('Get details for order', order.order_number)}
                          className="btn-ghost text-xs py-1.5"
                        >
                          <MessageSquare size={12} />
                          Ask AI
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </main>
    </div>
  );
}
