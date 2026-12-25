import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  PackageSearch,
  Bike,
  CheckCircle2,
  MapPin,
  LogOut,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts';
import { apiClient, extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusText } from '../components/ui/StatusText';
import { DELIVERY_PAYOUT_INR, formatINR } from '../utils/currency';
import type { DeliveryAssignment, DeliveryStats, EntityId, OrderRecord } from '../types';

type DelSection = 'overview' | 'available' | 'active' | 'completed';

export function DeliveryDashboard() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [section, setSection] = useState<DelSection>('overview');
  const [stats, setStats] = useState<DeliveryStats | null>(null);
  const [availableOrders, setAvailableOrders] = useState<OrderRecord[]>([]);
  const [assignments, setAssignments] = useState<DeliveryAssignment[]>([]);
  const [loading, setLoading] = useState(true);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await apiClient.get<{
        stats: DeliveryStats;
        availableOrders: OrderRecord[];
        assignments: DeliveryAssignment[];
      }>('/delivery/dashboard');
      setStats(data.stats);
      setAvailableOrders(data.availableOrders);
      setAssignments(data.assignments);
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to load delivery dashboard'), 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  async function handleAccept(orderId: EntityId) {
    try {
      await apiClient.post(`/delivery/orders/${orderId}/accept`);
      showToast('Delivery assignment accepted', 'success');
      await loadDashboard();
      setSection('active');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not accept delivery'), 'error');
    }
  }

  async function handlePickup(deliveryId: EntityId) {
    try {
      await apiClient.patch(`/delivery/assignments/${deliveryId}/pickup`);
      showToast('Marked as picked up', 'success');
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not mark picked up'), 'error');
    }
  }

  async function handleDeliver(deliveryId: EntityId) {
    try {
      await apiClient.patch(`/delivery/assignments/${deliveryId}/deliver`);
      showToast('Order marked delivered', 'success');
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not mark delivered'), 'error');
    }
  }

  async function handleSignOut() {
    await logout();
    navigate('/');
  }

  const activeAssignments = assignments.filter((a) =>
    ['ASSIGNED', 'PICKED_UP'].includes(a.status)
  );
  const completedAssignments = assignments.filter((a) => a.status === 'DELIVERED');

  return (
    <div className="flex min-h-screen bg-[#FAF8F4] text-[#1A1918]">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-stone-200 bg-white lg:flex">
        <div className="border-b border-stone-200 px-6 py-5">
          <Link to="/" className="font-display text-xl font-bold text-[#1C1917]">
            SpiceRoute
          </Link>
          <p className="mt-1 text-xs text-stone-500">Delivery Partner Portal</p>
        </div>

        <nav className="flex-1 space-y-1 p-4" aria-label="Delivery navigation">
          {[
            { id: 'overview' as const, label: 'Overview', icon: LayoutDashboard },
            { id: 'available' as const, label: `Available (${availableOrders.length})`, icon: PackageSearch },
            { id: 'active' as const, label: `Active Trips (${activeAssignments.length})`, icon: Bike },
            { id: 'completed' as const, label: 'Completed', icon: CheckCircle2 },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setSection(id)}
              className={`flex w-full items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition-colors ${
                section === id
                  ? 'bg-[#EA580C]/10 text-[#EA580C]'
                  : 'text-stone-600 hover:bg-stone-100 hover:text-[#1A1918]'
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="border-t border-stone-200 p-4">
          <p className="truncate px-2 text-xs font-medium text-[#1A1918]">{user?.fullName}</p>
          <p className="truncate px-2 text-xs text-stone-500">{user?.email}</p>
          <button
            type="button"
            onClick={handleSignOut}
            className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-stone-300 px-3 py-2 text-xs font-medium text-stone-700 hover:bg-stone-100"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-stone-200 bg-white px-6 py-4">
          <div>
            <p className="text-xs text-stone-500">Delivery Partner Dashboard</p>
            <h1 className="font-display text-2xl font-bold text-[#1A1918]">
              {section === 'overview'
                ? 'Dispatch Overview'
                : section === 'available'
                ? 'Available Pickups'
                : section === 'active'
                ? 'Active Deliveries'
                : 'Completed History'}
            </h1>
          </div>

          <div className="flex items-center gap-2 lg:hidden">
            {(['overview', 'available', 'active', 'completed'] as DelSection[]).map((id) => (
              <button
                key={id}
                type="button"
                onClick={() => setSection(id)}
                className={`rounded-md px-2.5 py-1.5 text-xs font-medium capitalize ${
                  section === id ? 'bg-[#1A1918] text-white' : 'bg-stone-100 text-stone-700'
                }`}
              >
                {id}
              </button>
            ))}
          </div>
        </header>

        <main className="flex-1 p-6">
          {loading ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="h-28 animate-pulse rounded-xl bg-stone-200/70" />
              ))}
            </div>
          ) : section === 'overview' ? (
            <div className="space-y-6">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {[
                  { label: 'Available Pickups', value: stats?.availableCount ?? 0, hint: 'Ready at kitchens' },
                  { label: 'Active Deliveries', value: stats?.activeDeliveries ?? 0, hint: 'Assigned or in transit' },
                  { label: 'Completed Trips', value: stats?.completedDeliveries ?? 0, hint: 'Delivered orders' },
                  { label: 'Est. Trip Payout', value: formatINR(stats?.estimatedEarnings ?? 0), hint: `Sample ₹${DELIVERY_PAYOUT_INR} / trip` },
                ].map((kpi) => (
                  <div key={kpi.label} className="rounded-xl border border-stone-200 bg-white p-5">
                    <p className="text-xs font-medium text-stone-500">{kpi.label}</p>
                    <p className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#1A1918]">
                      {kpi.value}
                    </p>
                    <p className="mt-1 text-xs text-stone-500">{kpi.hint}</p>
                  </div>
                ))}
              </div>

              <div className="rounded-xl border border-stone-200 bg-white p-6">
                <h2 className="font-display text-lg font-semibold text-[#1A1918]">
                  Delivery Activity Breakdown
                </h2>
                <div className="mt-6 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={stats?.breakdown || []} margin={{ top: 8, right: 12, left: -16, bottom: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E7E5E4" vertical={false} />
                      <XAxis dataKey="status" tick={{ fontSize: 12, fill: '#57534E' }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#57534E' }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#1A1918" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          ) : section === 'available' ? (
            availableOrders.length === 0 ? (
              <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center text-sm text-stone-500">
                No orders are currently marked ready for pickup. Check back once a restaurant completes preparation.
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
                {availableOrders.map((order) => (
                  <article key={order.id} className="rounded-xl border border-stone-200 bg-white p-6">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="font-mono text-xs font-medium text-stone-500">
                          {order.orderNumber}
                        </p>
                        <h2 className="mt-1 font-display text-xl font-semibold text-[#1A1918]">
                          {order.restaurantName}
                        </h2>
                      </div>
                      <span className="font-mono text-sm font-semibold tabular-nums text-[#1C1917]">
                        {formatINR(order.total, true)}
                      </span>
                    </div>

                    <div className="mt-4 space-y-2 text-xs text-stone-600">
                      <p className="flex items-start gap-2">
                        <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#EA580C]" />
                        <span>
                          <strong className="text-[#1A1918]">Pickup:</strong> {order.restaurantAddress}
                        </span>
                      </p>
                      <p className="flex items-start gap-2">
                        <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" />
                        <span>
                          <strong className="text-[#1A1918]">Drop-off:</strong> {order.deliveryAddress}
                        </span>
                      </p>
                    </div>

                    <button
                      type="button"
                      onClick={() => void handleAccept(order.id)}
                      className="mt-5 w-full rounded-lg bg-[#EA580C] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#C2410C]"
                    >
                      Accept Delivery Assignment
                    </button>
                  </article>
                ))}
              </div>
            )
          ) : section === 'active' ? (
            activeAssignments.length === 0 ? (
              <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center text-sm text-stone-500">
                No active deliveries assigned to you right now.
              </div>
            ) : (
              <div className="space-y-4">
                {activeAssignments.map((assignment) => (
                  <article key={assignment.id} className="rounded-xl border border-stone-200 bg-white p-6">
                    <div className="flex flex-col gap-3 border-b border-stone-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <p className="font-mono text-xs text-stone-500">
                          {assignment.order.orderNumber} · {assignment.order.restaurantName}
                        </p>
                        <p className="mt-1 text-lg font-semibold">
                          <StatusText status={assignment.order.status} />
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        {assignment.status === 'ASSIGNED' && (
                          <button
                            type="button"
                            onClick={() => void handlePickup(assignment.id)}
                            className="rounded-lg bg-[#1A1918] px-4 py-2 text-xs font-semibold text-white hover:bg-[#EA580C]"
                          >
                            Mark Picked Up
                          </button>
                        )}
                        {assignment.status === 'PICKED_UP' && (
                          <button
                            type="button"
                            onClick={() => void handleDeliver(assignment.id)}
                            className="rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
                          >
                            Mark Delivered
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="mt-4 grid grid-cols-1 gap-4 text-xs text-stone-600 sm:grid-cols-2">
                      <div>
                        <p className="font-semibold text-[#1A1918]">Pickup Location</p>
                        <p className="mt-1">{assignment.pickupAddress}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-[#1A1918]">Customer Drop-off</p>
                        <p className="mt-1">{assignment.dropoffAddress}</p>
                        <p className="mt-1 font-mono text-stone-500">
                          {assignment.order.customerName} · {assignment.order.contactPhone}
                        </p>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )
          ) : completedAssignments.length === 0 ? (
            <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center text-sm text-stone-500">
              No completed deliveries recorded yet.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-stone-200 bg-white">
              <table className="w-full min-w-[640px] border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-stone-200 bg-stone-50 text-xs font-medium text-stone-600">
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Restaurant</th>
                    <th className="px-4 py-3">Drop-off Address</th>
                    <th className="px-4 py-3 text-right">Delivered At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {completedAssignments.map((item) => (
                    <tr key={item.id}>
                      <td className="px-4 py-3 font-mono text-xs font-medium text-[#1A1918]">
                        {item.order.orderNumber}
                      </td>
                      <td className="px-4 py-3 text-xs text-stone-700">{item.order.restaurantName}</td>
                      <td className="px-4 py-3 text-xs text-stone-600">{item.dropoffAddress}</td>
                      <td className="px-4 py-3 text-right font-mono text-xs tabular-nums text-stone-500">
                        {item.deliveredAt ? new Date(item.deliveredAt).toLocaleString() : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
