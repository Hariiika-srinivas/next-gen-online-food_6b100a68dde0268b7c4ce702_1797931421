import type { OrderStatus } from '../types';

const FLOW: Array<{ key: OrderStatus; label: string }> = [
  { key: 'PLACED', label: 'Placed' },
  { key: 'ACCEPTED', label: 'Accepted' },
  { key: 'PREPARING', label: 'Preparing' },
  { key: 'READY_FOR_PICKUP', label: 'Ready' },
  { key: 'PICKED_UP', label: 'Picked Up' },
  { key: 'DELIVERED', label: 'Delivered' },
];

export function OrderTimeline({ status }: { status: OrderStatus }) {
  if (status === 'REJECTED') {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
        This order was declined by the restaurant.
      </div>
    );
  }
  if (status === 'CANCELLED') {
    return (
      <div className="rounded-lg border border-stone-200 bg-stone-100 px-4 py-3 text-sm font-medium text-stone-700">
        This order was cancelled before dispatch.
      </div>
    );
  }

  const currentIdx = FLOW.findIndex((step) => step.key === status);

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {FLOW.map((step, index) => {
        const reached = index <= currentIdx;
        return (
          <div key={step.key} className="space-y-1.5">
            <div
              className={`h-1.5 w-full rounded-full transition-colors ${
                reached ? 'bg-[#EA580C]' : 'bg-stone-200'
              }`}
            />
            <p
              className={`text-xs ${
                reached ? 'font-semibold text-[#1A1918]' : 'text-stone-400'
              }`}
            >
              {index + 1}. {step.label}
            </p>
          </div>
        );
      })}
    </div>
  );
}
