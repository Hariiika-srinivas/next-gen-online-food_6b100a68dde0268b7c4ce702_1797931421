import type { OrderStatus } from '../../types';

const STATUS_LABELS: Record<OrderStatus, string> = {
  PLACED: 'Order Placed',
  ACCEPTED: 'Accepted',
  PREPARING: 'Preparing',
  READY_FOR_PICKUP: 'Ready for Pickup',
  PICKED_UP: 'Out for Delivery',
  DELIVERED: 'Delivered',
  REJECTED: 'Rejected',
  CANCELLED: 'Cancelled',
};

const STATUS_COLORS: Record<OrderStatus, string> = {
  PLACED: 'text-amber-800',
  ACCEPTED: 'text-orange-700',
  PREPARING: 'text-orange-700',
  READY_FOR_PICKUP: 'text-blue-800',
  PICKED_UP: 'text-indigo-800',
  DELIVERED: 'text-emerald-800',
  REJECTED: 'text-red-700',
  CANCELLED: 'text-stone-600',
};

export function formatOrderStatus(status: OrderStatus | string): string {
  return STATUS_LABELS[status as OrderStatus] || status;
}

export function StatusText({ status, className = '' }: { status: OrderStatus; className?: string }) {
  return (
    <span className={`font-medium ${STATUS_COLORS[status] || 'text-stone-700'} ${className}`}>
      {formatOrderStatus(status)}
    </span>
  );
}
