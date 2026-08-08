import { Check, Circle } from 'lucide-react';
import { Order } from '../../types';
import { getOrderStatusConfig } from '../../utils/formatters';

const ORDER_STEPS = [
  { key: 'processing', label: 'Processing' },
  { key: 'confirmed', label: 'Confirmed' },
  { key: 'shipped', label: 'Shipped' },
  { key: 'out_for_delivery', label: 'Out for Delivery' },
  { key: 'delivered', label: 'Delivered' },
];

interface OrderStatusCardProps {
  order: {
    order_number: string;
    status: string;
    tracking_number?: string;
    estimated_delivery?: string;
  };
}

export function OrderStatusCard({ order }: OrderStatusCardProps) {
  const config = getOrderStatusConfig(order.status);
  const isCancelled = ['cancelled', 'returned', 'refunded'].includes(order.status);
  const currentStep = config.step;

  return (
    <div className="mt-3 p-4 bg-slate-800/50 border border-slate-700 rounded-xl max-w-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-xs text-slate-400">Order</p>
          <p className="text-sm font-semibold text-white">{order.order_number}</p>
        </div>
        <span className={config.badgeClass}>{config.label}</span>
      </div>

      {!isCancelled && (
        <div className="relative">
          <div className="flex justify-between items-center relative">
            {/* Progress line */}
            <div className="absolute top-3 left-3 right-3 h-0.5 bg-slate-700">
              <div
                className="h-full bg-brand-500 transition-all duration-500"
                style={{ width: `${(currentStep / (ORDER_STEPS.length - 1)) * 100}%` }}
              />
            </div>

            {ORDER_STEPS.map((step, i) => {
              const done = i < currentStep;
              const active = i === currentStep;
              return (
                <div key={step.key} className="flex flex-col items-center gap-1.5 relative z-10">
                  <div className={`w-6 h-6 rounded-full flex items-center justify-center border-2 transition-all duration-300 ${
                    done
                      ? 'bg-brand-600 border-brand-600'
                      : active
                      ? 'border-brand-500 bg-slate-900'
                      : 'border-slate-600 bg-slate-900'
                  }`}>
                    {done ? (
                      <Check size={10} className="text-white" />
                    ) : (
                      <Circle size={6} className={active ? 'text-brand-400' : 'text-slate-600'} fill="currentColor" />
                    )}
                  </div>
                  <span className={`text-[9px] font-medium text-center max-w-[48px] leading-tight ${
                    active ? 'text-brand-400' : done ? 'text-slate-400' : 'text-slate-600'
                  }`}>
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {order.tracking_number && (
        <p className="mt-3 text-xs text-slate-400">
          Tracking: <span className="text-slate-200 font-mono">{order.tracking_number}</span>
        </p>
      )}
      {order.estimated_delivery && !isCancelled && (
        <p className="text-xs text-slate-400 mt-1">
          Est. Delivery: <span className="text-slate-200">{new Date(order.estimated_delivery).toLocaleDateString()}</span>
        </p>
      )}
    </div>
  );
}
