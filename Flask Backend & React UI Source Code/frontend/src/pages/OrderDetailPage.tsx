import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Bell, UtensilsCrossed } from 'lucide-react';
import { apiClient, extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { resolveOptionalFoodImage } from '../imageAssets';
import { Navbar } from '../components/ui/Navbar';
import { Footer } from '../components/ui/Footer';
import { OrderTimeline } from '../components/OrderTimeline';
import { StatusText } from '../components/ui/StatusText';
import { formatINR } from '../utils/currency';
import type { NotificationRecord, OrderRecord } from '../types';

function OrderItemThumb({ imageUrl, name }: { imageUrl?: string | null; name: string }) {
  const thumb = resolveOptionalFoodImage(imageUrl);
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setImgError(false);
  }, [thumb]);

  if (!thumb || imgError) {
    return (
      <div className="flex h-10 w-12 shrink-0 items-center justify-center rounded-md border border-[#F3D9A4] bg-[#FEF6E7] text-[#9A3412]">
        <UtensilsCrossed className="h-4 w-4 opacity-75" />
      </div>
    );
  }

  return (
    <img
      src={thumb}
      alt={name}
      referrerPolicy="no-referrer"
      onError={() => setImgError(true)}
      className="h-10 w-12 shrink-0 rounded-md bg-[#F4EFE6] object-cover"
    />
  );
}

export function OrderDetailPage() {
  const { orderId } = useParams();
  const { user, homePathForRole } = useAuth();
  const [order, setOrder] = useState<OrderRecord | null>(null);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [notificationsSimulated, setNotificationsSimulated] = useState<boolean>(true);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [{ data: orderData }, { data: notifData }] = await Promise.all([
          apiClient.get<{ order: OrderRecord }>(`/orders/${orderId}`),
          apiClient
            .get<{ notifications: NotificationRecord[]; simulated: boolean }>(
              `/orders/${orderId}/notifications`
            )
            .catch(() => ({ data: { notifications: [], simulated: true } })),
        ]);
        if (active) {
          setOrder(orderData.order);
          setNotifications(notifData.notifications);
          setNotificationsSimulated(notifData.simulated);
        }
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Unable to load order details'));
      } finally {
        if (active) setLoading(false);
      }
    }
    if (orderId) void load();
    return () => {
      active = false;
    };
  }, [orderId]);

  const canCancel =
    Boolean(order) &&
    user?.role === 'CUSTOMER' &&
    String(order!.customerId) === String(user.id) &&
    !order!.delivery &&
    (order!.status === 'PLACED' || order!.status === 'ACCEPTED');

  async function handleCancelOrder() {
    if (!order || cancelling) return;
    setCancelling(true);
    setError(null);
    try {
      const { data } = await apiClient.post<{ order: OrderRecord }>(`/orders/${order.id}/cancel`);
      setOrder(data.order);
      const { data: notifData } = await apiClient.get<{
        notifications: NotificationRecord[];
        simulated: boolean;
      }>(`/orders/${order.id}/notifications`);
      setNotifications(notifData.notifications);
      setNotificationsSimulated(notifData.simulated);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to cancel order'));
    } finally {
      setCancelling(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F4]">
      <Navbar />
      <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-10">
        <Link
          to={user ? homePathForRole(user.role) : '/customer'}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-600 hover:text-[#1A1918]"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to dashboard</span>
        </Link>

        {loading ? (
          <div className="mt-6 h-64 animate-pulse rounded-xl bg-stone-200/70" />
        ) : error || !order ? (
          <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
            {error || 'Order not found'}
          </div>
        ) : (
          <div className="mt-6 space-y-6 rounded-2xl border border-stone-200 bg-white p-6 sm:p-8">
            <div className="flex flex-col gap-3 border-b border-stone-200 pb-5 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <p className="font-mono text-xs text-stone-500">{order.orderNumber}</p>
                <h1 className="mt-1 font-display text-3xl font-bold text-[#1A1918]">
                  <StatusText status={order.status} />
                </h1>
                <p className="mt-1 text-xs text-stone-500">
                  {order.restaurantName} · Placed {new Date(order.createdAt).toLocaleString()}
                </p>
              </div>
              <span className="font-mono text-xl font-semibold tabular-nums text-[#1C1917]">
                {formatINR(order.total, true)}
              </span>
            </div>

            <OrderTimeline status={order.status} />

            <div className="grid grid-cols-1 gap-6 border-t border-stone-200 pt-6 md:grid-cols-2">
              <div>
                <h2 className="text-xs font-semibold text-stone-500">Order Items</h2>
                <ul className="mt-3 divide-y divide-stone-100 text-sm">
                  {order.items.map((item) => (
                    <li key={item.id} className="flex items-center justify-between gap-3 py-2.5">
                      <div className="flex min-w-0 items-center gap-3">
                        <OrderItemThumb imageUrl={item.imageUrl} name={item.name} />
                        <span className="truncate">
                          <span className="font-mono text-xs text-stone-500">{item.quantity}×</span>{' '}
                          <span className="font-medium text-[#1C1917]">{item.name}</span>
                        </span>
                      </div>
                      <span className="shrink-0 font-mono tabular-nums text-stone-700">
                        {formatINR(item.lineTotal, true)}
                      </span>
                    </li>
                  ))}
                </ul>
                <div className="mt-3 space-y-1 border-t border-stone-200 pt-3 text-xs text-stone-600">
                  <div className="flex justify-between">
                    <span>Subtotal</span>
                    <span className="font-mono tabular-nums">{formatINR(order.subtotal, true)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Delivery Fee</span>
                    <span className="font-mono tabular-nums">
                      {order.deliveryFee === 0 ? 'Free' : formatINR(order.deliveryFee, true)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>GST / Tax (5%)</span>
                    <span className="font-mono tabular-nums">{formatINR(order.tax, true)}</span>
                  </div>
                  <div className="flex justify-between pt-1 text-sm font-semibold text-[#1C1917]">
                    <span>Total</span>
                    <span className="font-mono tabular-nums">{formatINR(order.total, true)}</span>
                  </div>
                </div>
              </div>

              <div className="space-y-4 text-sm">
                <div>
                  <h2 className="text-xs font-semibold text-stone-500">Delivery Information</h2>
                  <p className="mt-2 font-medium text-[#1A1918]">{order.customerName}</p>
                  <p className="mt-1 text-xs leading-relaxed text-stone-600">{order.deliveryAddress}</p>
                  <p className="mt-1 font-mono text-xs text-stone-500">{order.contactPhone}</p>
                </div>
                {order.delivery && (
                  <div className="border-t border-stone-100 pt-4">
                    <h2 className="text-xs font-semibold text-stone-500">Delivery Partner</h2>
                    <p className="mt-2 font-medium text-[#1A1918]">{order.delivery.partnerName}</p>
                    <p className="mt-1 font-mono text-xs text-stone-500">{order.delivery.partnerPhone}</p>
                  </div>
                )}
                {canCancel && (
                  <div className="border-t border-stone-100 pt-4">
                    <button
                      type="button"
                      onClick={() => void handleCancelOrder()}
                      disabled={cancelling}
                      className="rounded-lg border border-red-200 bg-white px-4 py-2 text-xs font-semibold text-red-700 transition hover:bg-red-50 disabled:opacity-50"
                    >
                      {cancelling ? 'Cancelling…' : 'Cancel Order'}
                    </button>
                  </div>
                )}
              </div>
            </div>

            {notifications.length > 0 && (
              <div className="border-t border-stone-200 pt-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="inline-flex items-center gap-1.5 text-xs font-semibold text-stone-500">
                    <Bell className="h-3.5 w-3.5" />
                    <span>Order Notifications</span>
                  </h2>
                  <span className="font-mono text-[11px] text-stone-500">
                    {notificationsSimulated ? 'Local Mock Adapter (SNS-ready)' : 'Amazon SNS Live'}
                  </span>
                </div>
                <ul className="mt-3 divide-y divide-stone-100 text-xs">
                  {notifications.map((note) => (
                    <li key={note.notificationId} className="flex flex-col gap-0.5 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                      <div>
                        <p className="font-medium text-[#1C1917]">{note.subject}</p>
                        <p className="text-stone-600">{note.message}</p>
                      </div>
                      <span className="shrink-0 font-mono text-[11px] text-stone-400">
                        {note.recipientRole} · {new Date(note.createdAt).toLocaleTimeString()}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
