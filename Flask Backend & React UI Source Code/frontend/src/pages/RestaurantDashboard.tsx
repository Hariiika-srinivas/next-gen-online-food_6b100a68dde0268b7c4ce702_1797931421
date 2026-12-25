import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  ClipboardList,
  UtensilsCrossed,
  Store,
  Plus,
  Pencil,
  Trash2,
  LogOut,
  Check,
  X,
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
import { invalidateCatalogCache } from '../api/catalogCache';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { IMAGE_PRESET_OPTIONS, resolveOptionalFoodImage } from '../imageAssets';
import { formatINR } from '../utils/currency';
import {
  DAY_CODES,
  DAY_LABELS,
  SCHEDULE_PRESETS,
} from '../utils/availability';
import { StatusText, formatOrderStatus } from '../components/ui/StatusText';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import type {
  AvailabilityWindow,
  CuisineOrigin,
  DayCode,
  EntityId,
  MenuItem,
  OrderRecord,
  OrderStatus,
  Restaurant,
  RestaurantStats,
} from '../types';

const TIMEZONE_OPTIONS = [
  'Asia/Kolkata',
  'UTC',
  'Asia/Dubai',
  'Asia/Singapore',
  'Europe/London',
  'America/New_York',
];

type RestSection = 'overview' | 'orders' | 'menu' | 'profile';

const REGION_CHOICES = [
  'North Indian',
  'South Indian',
  'East Indian',
  'West Indian',
  'Korean',
  'Japanese',
  'Chinese',
  'Italian',
  'Mexican',
];

function MenuThumb({ imageUrl, name }: { imageUrl?: string | null; name: string }) {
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

export function RestaurantDashboard() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [section, setSection] = useState<RestSection>('overview');
  const [restaurant, setRestaurant] = useState<Restaurant | null>(null);
  const [stats, setStats] = useState<RestaurantStats | null>(null);
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const [orderFilter, setOrderFilter] = useState<'ALL' | 'PENDING' | 'ACTIVE' | 'DONE'>('ALL');
  const [deleteTarget, setDeleteTarget] = useState<MenuItem | null>(null);
  const [editingItem, setEditingItem] = useState<MenuItem | null>(null);
  const [showItemForm, setShowItemForm] = useState(false);

  const [itemName, setItemName] = useState('');
  const [itemCategory, setItemCategory] = useState('Curries');
  const [itemCuisineOrigin, setItemCuisineOrigin] = useState<CuisineOrigin>('INDIAN');
  const [itemRegion, setItemRegion] = useState('North Indian');
  const [itemSpice, setItemSpice] = useState('Medium');
  const [itemPortion, setItemPortion] = useState('Serves 1–2');
  const [itemTags, setItemTags] = useState('');
  const [itemPrice, setItemPrice] = useState('');
  const [itemDesc, setItemDesc] = useState('');
  const [itemIngredients, setItemIngredients] = useState('');
  const [itemPrep, setItemPrep] = useState('20');
  const [itemVeg, setItemVeg] = useState(true);
  const [itemAvailable, setItemAvailable] = useState(true);
  const [itemImage, setItemImage] = useState('');
  const [itemSchedule, setItemSchedule] = useState<AvailabilityWindow[]>([]);
  const [savingItem, setSavingItem] = useState(false);

  const [restName, setRestName] = useState('');
  const [restCuisine, setRestCuisine] = useState('');
  const [restOrigin, setRestOrigin] = useState<CuisineOrigin>('INDIAN');
  const [restRegion, setRestRegion] = useState('North Indian');
  const [restCountryOrState, setRestCountryOrState] = useState('India');
  const [restDesc, setRestDesc] = useState('');
  const [restAddress, setRestAddress] = useState('');
  const [restPhone, setRestPhone] = useState('');
  const [restEta, setRestEta] = useState('30');
  const [restOpen, setRestOpen] = useState(true);
  const [restTimezone, setRestTimezone] = useState('Asia/Kolkata');
  const [restOpenTime, setRestOpenTime] = useState('07:00');
  const [restCloseTime, setRestCloseTime] = useState('23:00');
  const [restOperatingDays, setRestOperatingDays] = useState<DayCode[]>([...DAY_CODES]);
  const [savingProfile, setSavingProfile] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await apiClient.get<{
        restaurant: Restaurant;
        stats: RestaurantStats;
        orders: OrderRecord[];
      }>('/restaurant/dashboard');
      setRestaurant(data.restaurant);
      setStats(data.stats);
      setOrders(data.orders);

      setRestName(data.restaurant.name);
      setRestCuisine(data.restaurant.cuisine);
      setRestOrigin(data.restaurant.cuisineOrigin || 'INDIAN');
      setRestRegion(data.restaurant.region || data.restaurant.cuisine || 'North Indian');
      setRestCountryOrState(data.restaurant.countryOrState || 'India');
      setRestDesc(data.restaurant.description);
      setRestAddress(data.restaurant.address);
      setRestPhone(data.restaurant.phone);
      setRestEta(String(data.restaurant.deliveryTimeMins));
      setRestOpen(data.restaurant.isOpen);
      setRestTimezone(data.restaurant.timezone || 'Asia/Kolkata');
      setRestOpenTime(data.restaurant.openTime || '07:00');
      setRestCloseTime(data.restaurant.closeTime || '23:00');
      setRestOperatingDays(
        data.restaurant.operatingDays && data.restaurant.operatingDays.length > 0
          ? data.restaurant.operatingDays
          : [...DAY_CODES]
      );
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to load restaurant dashboard'), 'error');
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  function openNewItem() {
    setEditingItem(null);
    setItemName('');
    setItemCategory('Curries');
    setItemCuisineOrigin(restaurant?.cuisineOrigin || 'INDIAN');
    setItemRegion(restaurant?.region || 'North Indian');
    setItemSpice('Medium');
    setItemPortion('Serves 1–2');
    setItemTags('');
    setItemPrice('');
    setItemDesc('');
    setItemIngredients('');
    setItemPrep('20');
    setItemVeg(true);
    setItemAvailable(true);
    setItemImage('');
    setItemSchedule([]);
    setShowItemForm(true);
  }

  function openEditItem(item: MenuItem) {
    setEditingItem(item);
    setItemName(item.name);
    setItemCategory(item.category);
    setItemCuisineOrigin(item.cuisineOrigin || 'INDIAN');
    setItemRegion(item.region || 'North Indian');
    setItemSpice(item.spiceLevel || 'Medium');
    setItemPortion(item.portionInfo || 'Serves 1');
    setItemTags((item.tags || []).join(', '));
    setItemPrice(String(item.price));
    setItemDesc(item.description);
    setItemIngredients(item.ingredients || '');
    setItemPrep(String(item.prepMinutes));
    setItemVeg(item.isVeg);
    setItemAvailable(item.isAvailable);
    setItemImage(item.imageUrl ?? '');
    setItemSchedule(
      Array.isArray(item.availabilitySchedule)
        ? item.availabilitySchedule.map((w) => ({ ...w, days: [...w.days] }))
        : []
    );
    setShowItemForm(true);
  }

  function handleAddWindow() {
    setItemSchedule((prev) => [
      ...prev,
      { days: [...DAY_CODES], start: '11:30', end: '15:30', label: '' },
    ]);
  }

  function handleUpdateWindow(idx: number, patch: Partial<AvailabilityWindow>) {
    setItemSchedule((prev) =>
      prev.map((w, i) => (i === idx ? { ...w, ...patch } : w))
    );
  }

  function handleToggleWindowDay(idx: number, day: DayCode) {
    setItemSchedule((prev) =>
      prev.map((w, i) => {
        if (i !== idx) return w;
        const exists = w.days.includes(day);
        const nextDays = exists ? w.days.filter((d) => d !== day) : [...w.days, day];
        return { ...w, days: nextDays.length > 0 ? nextDays : [day] };
      })
    );
  }

  function handleRemoveWindow(idx: number) {
    setItemSchedule((prev) => prev.filter((_, i) => i !== idx));
  }

  function handleToggleOperatingDay(day: DayCode) {
    setRestOperatingDays((prev) => {
      const exists = prev.includes(day);
      const next = exists ? prev.filter((d) => d !== day) : [...prev, day];
      return next.length > 0 ? next : [day];
    });
  }

  async function handleSaveMenuItem(event: FormEvent) {
    event.preventDefault();
    setSavingItem(true);
    try {
      const invalidWindow = itemSchedule.find((w) => !w.start || !w.end || w.start === w.end);
      if (invalidWindow) {
        showToast('Each availability window must have distinct start and end times.', 'error');
        setSavingItem(false);
        return;
      }
      const payload = {
        name: itemName.trim(),
        category: itemCategory.trim(),
        cuisine: itemRegion.trim(),
        cuisineOrigin: itemCuisineOrigin,
        region: itemRegion.trim(),
        spiceLevel: itemSpice,
        portionInfo: itemPortion.trim() || 'Serves 1',
        tags: itemTags.trim(),
        description: itemDesc.trim(),
        ingredients: itemIngredients.trim(),
        price: Number(itemPrice),
        prepMinutes: Number(itemPrep),
        isVeg: itemVeg,
        isAvailable: itemAvailable,
        imageUrl: itemImage.trim(),
        availabilitySchedule: itemSchedule.map((w) => ({
          days: w.days,
          start: w.start,
          end: w.end,
          ...(w.label?.trim() ? { label: w.label.trim() } : {}),
        })),
      };
      if (editingItem) {
        await apiClient.put(`/restaurant/menu/${editingItem.id}`, payload);
        showToast(`Updated ${payload.name}`, 'success');
      } else {
        await apiClient.post('/restaurant/menu', payload);
        showToast(`Added ${payload.name} to menu`, 'success');
      }
      invalidateCatalogCache();
      setShowItemForm(false);
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not save menu item'), 'error');
    } finally {
      setSavingItem(false);
    }
  }

  async function handleToggleAvailability(item: MenuItem) {
    try {
      await apiClient.put(`/restaurant/menu/${item.id}`, {
        isAvailable: !item.isAvailable,
      });
      invalidateCatalogCache();
      showToast(`${item.name} marked ${!item.isAvailable ? 'available' : 'unavailable'}`, 'success');
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not update availability'), 'error');
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    try {
      await apiClient.delete(`/restaurant/menu/${deleteTarget.id}`);
      invalidateCatalogCache();
      showToast(`Deleted ${deleteTarget.name}`, 'success');
      setDeleteTarget(null);
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not delete menu item'), 'error');
    }
  }

  async function handleOrderStatus(orderId: EntityId, status: OrderStatus) {
    try {
      await apiClient.patch(`/restaurant/orders/${orderId}/status`, { status });
      showToast(`Order marked ${formatOrderStatus(status)}`, 'success');
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Unable to update order status'), 'error');
    }
  }

  async function handleSaveProfile(event: FormEvent) {
    event.preventDefault();
    setSavingProfile(true);
    try {
      await apiClient.put('/restaurant/profile', {
        name: restName.trim(),
        cuisine: restCuisine.trim(),
        cuisineOrigin: restOrigin,
        region: restRegion.trim(),
        countryOrState: restCountryOrState.trim(),
        description: restDesc.trim(),
        address: restAddress.trim(),
        phone: restPhone.trim(),
        deliveryTimeMins: Number(restEta),
        isOpen: restOpen,
        timezone: restTimezone,
        openTime: restOpenTime,
        closeTime: restCloseTime,
        operatingDays: restOperatingDays,
      });
      invalidateCatalogCache();
      showToast('Restaurant profile saved', 'success');
      await loadDashboard();
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not save restaurant profile'), 'error');
    } finally {
      setSavingProfile(false);
    }
  }

  const filteredOrders = orders.filter((order) => {
    if (orderFilter === 'PENDING') return order.status === 'PLACED';
    if (orderFilter === 'ACTIVE') {
      return ['ACCEPTED', 'PREPARING', 'READY_FOR_PICKUP', 'PICKED_UP'].includes(order.status);
    }
    if (orderFilter === 'DONE') {
      return ['DELIVERED', 'REJECTED'].includes(order.status);
    }
    return true;
  });

  const chartData = (stats?.statusBreakdown || []).map((entry) => ({
    label: formatOrderStatus(entry.status),
    count: entry.count,
  }));

  async function handleSignOut() {
    await logout();
    navigate('/');
  }

  return (
    <div className="flex min-h-screen bg-[#FAF8F4] text-[#1A1918]">
      {/* Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-stone-200 bg-white lg:flex">
        <div className="border-b border-stone-200 px-6 py-5">
          <Link to="/" className="font-display text-xl font-bold text-[#1C1917]">
            SpiceRoute
          </Link>
          <p className="mt-1 truncate text-xs text-stone-500">{restaurant?.name || 'Kitchen Portal'}</p>
        </div>

        <nav className="flex-1 space-y-1 p-4" aria-label="Restaurant navigation">
          {[
            { id: 'overview' as const, label: 'Overview', icon: LayoutDashboard },
            { id: 'orders' as const, label: 'Orders Queue', icon: ClipboardList },
            { id: 'menu' as const, label: 'Menu Management', icon: UtensilsCrossed },
            { id: 'profile' as const, label: 'Restaurant Profile', icon: Store },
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

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-stone-200 bg-white px-6 py-4">
          <div>
            <p className="text-xs text-stone-500">Restaurant Dashboard</p>
            <h1 className="font-display text-2xl font-bold text-[#1A1918]">
              {section === 'overview'
                ? 'Overview & Analytics'
                : section === 'orders'
                ? 'Incoming Orders'
                : section === 'menu'
                ? 'Menu Management'
                : 'Restaurant Profile'}
            </h1>
          </div>

          <div className="flex items-center gap-2 lg:hidden">
            {(['overview', 'orders', 'menu', 'profile'] as RestSection[]).map((id) => (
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

          {section === 'menu' && (
            <button
              type="button"
              onClick={openNewItem}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#EA580C] px-4 py-2 text-xs font-semibold text-white hover:bg-[#C2410C]"
            >
              <Plus className="h-4 w-4" />
              <span>Add Menu Item</span>
            </button>
          )}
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
                  { label: 'Pending Orders', value: stats?.pendingOrders ?? 0, hint: 'Awaiting decision' },
                  { label: 'Active Orders', value: stats?.acceptedOrders ?? 0, hint: 'In kitchen or transit' },
                  { label: 'Completed Orders', value: stats?.completedOrders ?? 0, hint: 'Successfully delivered' },
                  { label: 'Gross Food Sales', value: formatINR(stats?.totalRevenue ?? 0), hint: 'Non-rejected orders' },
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
                  Order Volume by Status
                </h2>
                <p className="mt-0.5 text-xs text-stone-500">
                  Calculated directly from stored SQLite order records for {restaurant?.name}.
                </p>
                <div className="mt-6 h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E7E5E4" vertical={false} />
                      <XAxis
                        dataKey="label"
                        tick={{ fontSize: 11, fill: '#57534E' }}
                        interval={0}
                        angle={-15}
                        textAnchor="end"
                      />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#57534E' }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#EA580C" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          ) : section === 'orders' ? (
            <div className="space-y-5">
              <div className="inline-flex items-center gap-1 rounded-lg bg-stone-200/70 p-1">
                {(['ALL', 'PENDING', 'ACTIVE', 'DONE'] as const).map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setOrderFilter(f)}
                    className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                      orderFilter === f ? 'bg-white text-[#1A1918] shadow-xs' : 'text-stone-600'
                    }`}
                  >
                    {f === 'ALL' ? 'All' : f === 'PENDING' ? 'Pending' : f === 'ACTIVE' ? 'In Progress' : 'Closed'}
                  </button>
                ))}
              </div>

              {filteredOrders.length === 0 ? (
                <div className="rounded-xl border border-stone-200 bg-white px-6 py-14 text-center text-sm text-stone-500">
                  No orders in this filter.
                </div>
              ) : (
                <div className="space-y-4">
                  {filteredOrders.map((order) => (
                    <article key={order.id} className="rounded-xl border border-stone-200 bg-white p-5">
                      <div className="flex flex-col gap-3 border-b border-stone-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
                        <div>
                          <p className="text-xs text-stone-500">
                            <span className="font-mono font-medium text-[#1A1918]">{order.orderNumber}</span>
                            {' · '}
                            {order.customerName}
                            {' · '}
                            {new Date(order.createdAt).toLocaleString()}
                          </p>
                          <p className="mt-1 text-base font-semibold">
                            <StatusText status={order.status} />
                          </p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <span className="mr-2 font-mono text-sm font-semibold tabular-nums text-[#1C1917]">
                            {formatINR(order.subtotal, true)}
                          </span>
                          {order.status === 'PLACED' && (
                            <>
                              <button
                                type="button"
                                onClick={() => void handleOrderStatus(order.id, 'ACCEPTED')}
                                className="inline-flex items-center gap-1 rounded-lg bg-[#EA580C] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#C2410C]"
                              >
                                <Check className="h-3.5 w-3.5" />
                                <span>Accept</span>
                              </button>
                              <button
                                type="button"
                                onClick={() => void handleOrderStatus(order.id, 'REJECTED')}
                                className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
                              >
                                <X className="h-3.5 w-3.5" />
                                <span>Reject</span>
                              </button>
                            </>
                          )}
                          {order.status === 'ACCEPTED' && (
                            <button
                              type="button"
                              onClick={() => void handleOrderStatus(order.id, 'PREPARING')}
                              className="rounded-lg bg-[#1A1918] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#EA580C]"
                            >
                              Start Preparing
                            </button>
                          )}
                          {(order.status === 'ACCEPTED' || order.status === 'PREPARING') && (
                            <button
                              type="button"
                              onClick={() => void handleOrderStatus(order.id, 'READY_FOR_PICKUP')}
                              className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-800"
                            >
                              Mark Ready for Pickup
                            </button>
                          )}
                        </div>
                      </div>

                      <div className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-stone-600">
                        {order.items.map((line) => (
                          <span key={line.id}>
                            <span className="font-mono font-medium">{line.quantity}×</span> {line.name}
                          </span>
                        ))}
                      </div>
                      <p className="mt-2 text-xs text-stone-500">Deliver to: {order.deliveryAddress}</p>
                    </article>
                  ))}
                </div>
              )}
            </div>
          ) : section === 'menu' ? (
            <div className="space-y-6">
              {showItemForm && (
                <form
                  onSubmit={handleSaveMenuItem}
                  className="rounded-xl border border-stone-200 bg-white p-6"
                >
                  <div className="mb-4 flex items-center justify-between">
                    <h2 className="font-display text-lg font-semibold text-[#1A1918]">
                      {editingItem ? `Edit ${editingItem.name}` : 'New Menu Item'}
                    </h2>
                    <button
                      type="button"
                      onClick={() => setShowItemForm(false)}
                      className="text-xs text-stone-500 hover:text-[#1A1918]"
                    >
                      Cancel
                    </button>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                    <div>
                      <label htmlFor="mi-name" className="mb-1 block text-xs font-medium text-stone-700">
                        Dish Name
                      </label>
                      <input
                        id="mi-name"
                        type="text"
                        required
                        value={itemName}
                        onChange={(e) => setItemName(e.target.value)}
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label htmlFor="mi-cat" className="mb-1 block text-xs font-medium text-stone-700">
                        Category
                      </label>
                      <input
                        id="mi-cat"
                        type="text"
                        required
                        value={itemCategory}
                        onChange={(e) => setItemCategory(e.target.value)}
                        placeholder="Biryani, Pizza, Curry"
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label htmlFor="mi-price" className="mb-1 block text-xs font-medium text-stone-700">
                        Price (₹)
                      </label>
                      <input
                        id="mi-price"
                        type="number"
                        step="1"
                        min="10"
                        required
                        value={itemPrice}
                        onChange={(e) => setItemPrice(e.target.value)}
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm font-mono focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-4">
                    <div>
                      <label htmlFor="mi-origin" className="mb-1 block text-xs font-medium text-stone-700">
                        Cuisine Origin
                      </label>
                      <select
                        id="mi-origin"
                        value={itemCuisineOrigin}
                        onChange={(e) => setItemCuisineOrigin(e.target.value as CuisineOrigin)}
                        className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      >
                        <option value="INDIAN">Indian</option>
                        <option value="INTERNATIONAL">International</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="mi-region" className="mb-1 block text-xs font-medium text-stone-700">
                        Region / Cuisine
                      </label>
                      <select
                        id="mi-region"
                        value={itemRegion}
                        onChange={(e) => setItemRegion(e.target.value)}
                        className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      >
                        {REGION_CHOICES.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label htmlFor="mi-spice" className="mb-1 block text-xs font-medium text-stone-700">
                        Spice Level
                      </label>
                      <select
                        id="mi-spice"
                        value={itemSpice}
                        onChange={(e) => setItemSpice(e.target.value)}
                        className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      >
                        <option value="Mild">Mild</option>
                        <option value="Medium">Medium</option>
                        <option value="Spicy">Spicy</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="mi-portion" className="mb-1 block text-xs font-medium text-stone-700">
                        Portion Info
                      </label>
                      <input
                        id="mi-portion"
                        type="text"
                        value={itemPortion}
                        onChange={(e) => setItemPortion(e.target.value)}
                        placeholder="Serves 2, 1 Dosa + Sambar"
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div>
                      <label htmlFor="mi-desc" className="mb-1 block text-xs font-medium text-stone-700">
                        Description
                      </label>
                      <input
                        id="mi-desc"
                        type="text"
                        value={itemDesc}
                        onChange={(e) => setItemDesc(e.target.value)}
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label htmlFor="mi-ingredients" className="mb-1 block text-xs font-medium text-stone-700">
                        Key Ingredients
                      </label>
                      <input
                        id="mi-ingredients"
                        type="text"
                        value={itemIngredients}
                        onChange={(e) => setItemIngredients(e.target.value)}
                        placeholder="Paneer, heirloom tomato, cream, kasuri methi"
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
                    <div>
                      <label htmlFor="mi-tags" className="mb-1 block text-xs font-medium text-stone-700">
                        Tags (comma-separated)
                      </label>
                      <input
                        id="mi-tags"
                        type="text"
                        value={itemTags}
                        onChange={(e) => setItemTags(e.target.value)}
                        placeholder="signature, street food, popular"
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label htmlFor="mi-img-preset" className="mb-1 block text-xs font-medium text-stone-700">
                        Photo Preset
                      </label>
                      <select
                        id="mi-img-preset"
                        value={
                          IMAGE_PRESET_OPTIONS.some((c) => c.key === itemImage)
                            ? itemImage
                            : '__custom__'
                        }
                        onChange={(e) => {
                          if (e.target.value !== '__custom__') {
                            setItemImage(e.target.value);
                          }
                        }}
                        className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                      >
                        {!IMAGE_PRESET_OPTIONS.some((c) => c.key === itemImage) && (
                          <option value="__custom__">Current custom image path</option>
                        )}
                        {IMAGE_PRESET_OPTIONS.map((c) => (
                          <option key={c.key || 'minimal'} value={c.key}>
                            {c.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label htmlFor="mi-img-path" className="mb-1 block text-xs font-medium text-stone-700">
                        Image Key or Path
                      </label>
                      <input
                        id="mi-img-path"
                        type="text"
                        value={itemImage}
                        onChange={(e) => setItemImage(e.target.value)}
                        placeholder="/images/dishes/dish-name.jpg"
                        className="w-full rounded-lg border border-stone-300 px-3 py-2 font-mono text-xs focus:border-[#C2410C] focus:outline-none"
                      />
                    </div>
                  </div>

                  {/* Time-Based Availability Schedule Editor */}
                  <div className="mt-5 space-y-3 rounded-lg border border-stone-200 bg-stone-50/70 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-xs font-semibold text-[#1C1917]">
                          Time-Based Serving Schedule
                        </p>
                        <p className="text-[11px] text-stone-500">
                          Leave empty to serve all day during restaurant hours. Set end time earlier than start time for overnight windows (e.g. 21:00–01:00).
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <select
                          aria-label="Apply schedule preset"
                          defaultValue=""
                          onChange={(e) => {
                            const preset = SCHEDULE_PRESETS.find((p) => p.id === e.target.value);
                            if (preset) {
                              setItemSchedule(preset.windows.map((w) => ({ ...w, days: [...w.days] })));
                            }
                            e.target.value = '';
                          }}
                          className="rounded-md border border-stone-300 bg-white px-2.5 py-1.5 text-xs focus:border-[#C2410C] focus:outline-none"
                        >
                          <option value="">Apply preset...</option>
                          {SCHEDULE_PRESETS.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.label}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={handleAddWindow}
                          className="inline-flex items-center gap-1 rounded-md border border-stone-300 bg-white px-2.5 py-1.5 text-xs font-medium text-[#1C1917] hover:border-[#C2410C] hover:text-[#C2410C]"
                        >
                          <Plus className="h-3.5 w-3.5" />
                          <span>Add Window</span>
                        </button>
                      </div>
                    </div>

                    {itemSchedule.length === 0 ? (
                      <p className="text-xs text-stone-500">
                        Serving all day during kitchen operating hours ({restOpenTime}–{restCloseTime}, {restTimezone}).
                      </p>
                    ) : (
                      <div className="space-y-2.5">
                        {itemSchedule.map((win, idx) => (
                          <div
                            key={idx}
                            className="space-y-2 rounded-lg border border-stone-200 bg-white p-3"
                          >
                            <div className="flex flex-wrap items-end gap-3">
                              <div>
                                <label className="mb-1 block text-[11px] font-medium text-stone-600">
                                  Label
                                </label>
                                <input
                                  type="text"
                                  value={win.label || ''}
                                  onChange={(e) => handleUpdateWindow(idx, { label: e.target.value })}
                                  placeholder="Breakfast / Dinner"
                                  className="w-36 rounded-md border border-stone-300 px-2.5 py-1.5 text-xs focus:border-[#C2410C] focus:outline-none"
                                />
                              </div>
                              <div>
                                <label className="mb-1 block text-[11px] font-medium text-stone-600">
                                  Start
                                </label>
                                <input
                                  type="time"
                                  value={win.start}
                                  onChange={(e) => handleUpdateWindow(idx, { start: e.target.value })}
                                  className="rounded-md border border-stone-300 px-2 py-1.5 font-mono text-xs focus:border-[#C2410C] focus:outline-none"
                                />
                              </div>
                              <div>
                                <label className="mb-1 block text-[11px] font-medium text-stone-600">
                                  End
                                </label>
                                <input
                                  type="time"
                                  value={win.end}
                                  onChange={(e) => handleUpdateWindow(idx, { end: e.target.value })}
                                  className="rounded-md border border-stone-300 px-2 py-1.5 font-mono text-xs focus:border-[#C2410C] focus:outline-none"
                                />
                              </div>
                              {win.end < win.start && (
                                <span className="pb-1.5 text-[11px] font-medium text-[#B45309]">
                                  Crosses midnight
                                </span>
                              )}
                              <button
                                type="button"
                                onClick={() => handleRemoveWindow(idx)}
                                className="ml-auto rounded-md p-1.5 text-stone-400 hover:bg-red-50 hover:text-red-700"
                                aria-label={`Remove window ${idx + 1}`}
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </div>
                            <div className="flex flex-wrap items-center gap-1.5">
                              {DAY_CODES.map((day) => {
                                const active = win.days.includes(day);
                                return (
                                  <button
                                    key={day}
                                    type="button"
                                    onClick={() => handleToggleWindowDay(idx, day)}
                                    className={`rounded px-2 py-1 text-[11px] font-medium transition-colors ${
                                      active
                                        ? 'bg-[#1C1917] text-white'
                                        : 'bg-stone-100 text-stone-500 hover:bg-stone-200'
                                    }`}
                                  >
                                    {DAY_LABELS[day]}
                                  </button>
                                );
                              })}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 flex flex-wrap items-center gap-6">
                    <label className="inline-flex items-center gap-2 text-xs text-stone-700">
                      <input
                        type="checkbox"
                        checked={itemVeg}
                        onChange={(e) => setItemVeg(e.target.checked)}
                      />
                      Vegetarian
                    </label>
                    <label className="inline-flex items-center gap-2 text-xs text-stone-700">
                      <input
                        type="checkbox"
                        checked={itemAvailable}
                        onChange={(e) => setItemAvailable(e.target.checked)}
                      />
                      Available for ordering
                    </label>
                    <div className="flex items-center gap-2 text-xs text-stone-700">
                      <label htmlFor="mi-prep">Prep mins:</label>
                      <input
                        id="mi-prep"
                        type="number"
                        min="1"
                        max="180"
                        value={itemPrep}
                        onChange={(e) => setItemPrep(e.target.value)}
                        className="w-20 rounded-md border border-stone-300 px-2 py-1 text-xs font-mono"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={savingItem}
                      className="ml-auto rounded-lg bg-[#EA580C] px-5 py-2 text-xs font-semibold text-white hover:bg-[#C2410C] disabled:opacity-60"
                    >
                      {savingItem ? 'Saving...' : editingItem ? 'Save Item' : 'Create Item'}
                    </button>
                  </div>
                </form>
              )}

              <div className="overflow-x-auto rounded-xl border border-stone-200 bg-white">
                <table className="w-full min-w-[680px] border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-stone-200 bg-stone-50 text-xs font-medium text-stone-600">
                      <th className="px-4 py-3">Dish</th>
                      <th className="px-4 py-3">Category</th>
                      <th className="px-4 py-3 text-right">Price</th>
                      <th className="px-4 py-3">Availability</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {(restaurant?.menuItems || []).map((item) => (
                      <tr key={item.id} className="hover:bg-stone-50/70">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-3">
                            <MenuThumb imageUrl={item.imageUrl} name={item.name} />
                            <div className="min-w-0">
                              <p className="font-medium text-[#1C1917]">{item.name}</p>
                              <p className="text-xs text-stone-500">
                                {item.isVeg ? 'Veg' : 'Non-Veg'} · {item.region} · {item.spiceLevel} · {item.prepMinutes} min
                              </p>
                              {item.ingredients && (
                                <p className="max-w-xs truncate text-[11px] text-stone-400">
                                  {item.ingredients}
                                </p>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3 text-xs text-stone-600">{item.category}</td>
                        <td className="px-4 py-3 text-right font-mono text-sm tabular-nums text-[#1C1917]">
                          {formatINR(item.price)}
                        </td>
                        <td className="px-4 py-3">
                          <div className="space-y-0.5">
                            <button
                              type="button"
                              onClick={() => void handleToggleAvailability(item)}
                              className={`text-xs font-semibold underline-offset-4 hover:underline ${
                                item.isAvailable && (!item.availability || item.availability.isAvailableNow)
                                  ? 'text-emerald-700'
                                  : item.isAvailable && item.availability?.state === 'AVAILABLE_FROM'
                                  ? 'text-[#B45309]'
                                  : 'text-stone-400'
                              }`}
                            >
                              {item.availability ? item.availability.label : item.isAvailable ? 'Available' : 'Sold out'}
                            </button>
                            {item.availability?.scheduleLabel && (
                              <p className="max-w-[200px] truncate text-[11px] text-stone-400" title={item.availability.scheduleLabel}>
                                {item.availability.scheduleLabel}
                              </p>
                            )}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="inline-flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => openEditItem(item)}
                              className="rounded-md p-1.5 text-stone-500 hover:bg-stone-100 hover:text-[#1A1918]"
                              aria-label={`Edit ${item.name}`}
                            >
                              <Pencil className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeleteTarget(item)}
                              className="rounded-md p-1.5 text-stone-500 hover:bg-red-50 hover:text-red-700"
                              aria-label={`Delete ${item.name}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <form
              onSubmit={handleSaveProfile}
              className="max-w-2xl space-y-4 rounded-xl border border-stone-200 bg-white p-6"
            >
              <h2 className="font-display text-xl font-semibold text-[#1A1918]">
                Kitchen Details
              </h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="r-name" className="mb-1 block text-xs font-medium text-stone-700">
                    Restaurant Name
                  </label>
                  <input
                    id="r-name"
                    type="text"
                    required
                    value={restName}
                    onChange={(e) => setRestName(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="r-cuisine" className="mb-1 block text-xs font-medium text-stone-700">
                    Cuisine
                  </label>
                  <input
                    id="r-cuisine"
                    type="text"
                    required
                    value={restCuisine}
                    onChange={(e) => setRestCuisine(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div>
                  <label htmlFor="r-origin" className="mb-1 block text-xs font-medium text-stone-700">
                    Cuisine Origin
                  </label>
                  <select
                    id="r-origin"
                    value={restOrigin}
                    onChange={(e) => setRestOrigin(e.target.value as CuisineOrigin)}
                    className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                  >
                    <option value="INDIAN">Indian</option>
                    <option value="INTERNATIONAL">International</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="r-region" className="mb-1 block text-xs font-medium text-stone-700">
                    Region
                  </label>
                  <select
                    id="r-region"
                    value={restRegion}
                    onChange={(e) => setRestRegion(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                  >
                    {REGION_CHOICES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="r-state" className="mb-1 block text-xs font-medium text-stone-700">
                    State / Country
                  </label>
                  <input
                    id="r-state"
                    type="text"
                    value={restCountryOrState}
                    onChange={(e) => setRestCountryOrState(e.target.value)}
                    placeholder="Punjab, Telangana, Japan"
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label htmlFor="r-desc" className="mb-1 block text-xs font-medium text-stone-700">
                  Description
                </label>
                <textarea
                  id="r-desc"
                  rows={3}
                  value={restDesc}
                  onChange={(e) => setRestDesc(e.target.value)}
                  className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <label htmlFor="r-addr" className="mb-1 block text-xs font-medium text-stone-700">
                    Pickup Address
                  </label>
                  <input
                    id="r-addr"
                    type="text"
                    required
                    value={restAddress}
                    onChange={(e) => setRestAddress(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#EA580C] focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="r-eta" className="mb-1 block text-xs font-medium text-stone-700">
                    Avg. Delivery (mins)
                  </label>
                  <input
                    id="r-eta"
                    type="number"
                    min="5"
                    max="180"
                    value={restEta}
                    onChange={(e) => setRestEta(e.target.value)}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 font-mono text-sm focus:border-[#EA580C] focus:outline-none"
                  />
                </div>
              </div>

              <div className="space-y-3 rounded-lg border border-stone-200 bg-stone-50/70 p-4">
                <p className="text-xs font-semibold text-[#1C1917]">Operating Schedule</p>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div>
                    <label htmlFor="r-tz" className="mb-1 block text-xs font-medium text-stone-700">
                      Timezone
                    </label>
                    <select
                      id="r-tz"
                      value={restTimezone}
                      onChange={(e) => setRestTimezone(e.target.value)}
                      className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-xs focus:border-[#C2410C] focus:outline-none"
                    >
                      {TIMEZONE_OPTIONS.map((tz) => (
                        <option key={tz} value={tz}>
                          {tz}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="r-open-time" className="mb-1 block text-xs font-medium text-stone-700">
                      Open Time
                    </label>
                    <input
                      id="r-open-time"
                      type="time"
                      required
                      value={restOpenTime}
                      onChange={(e) => setRestOpenTime(e.target.value)}
                      className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 font-mono text-xs focus:border-[#C2410C] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label htmlFor="r-close-time" className="mb-1 block text-xs font-medium text-stone-700">
                      Close Time
                    </label>
                    <input
                      id="r-close-time"
                      type="time"
                      required
                      value={restCloseTime}
                      onChange={(e) => setRestCloseTime(e.target.value)}
                      className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 font-mono text-xs focus:border-[#C2410C] focus:outline-none"
                    />
                  </div>
                </div>
                <div>
                  <span className="mb-1.5 block text-xs font-medium text-stone-700">
                    Operating Days
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {DAY_CODES.map((day) => {
                      const active = restOperatingDays.includes(day);
                      return (
                        <button
                          key={day}
                          type="button"
                          onClick={() => handleToggleOperatingDay(day)}
                          className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
                            active
                              ? 'bg-[#1C1917] text-white'
                              : 'border border-stone-200 bg-white text-stone-500 hover:bg-stone-100'
                          }`}
                        >
                          {DAY_LABELS[day]}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
                <label className="inline-flex items-center gap-2 text-sm text-stone-700">
                  <input
                    type="checkbox"
                    checked={restOpen}
                    onChange={(e) => setRestOpen(e.target.checked)}
                  />
                  Currently open for incoming orders
                </label>
                <button
                  type="submit"
                  disabled={savingProfile}
                  className="rounded-lg bg-[#EA580C] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#C2410C] disabled:opacity-60"
                >
                  {savingProfile ? 'Saving...' : 'Save Profile'}
                </button>
              </div>
            </form>
          )}
        </main>
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={`Delete ${deleteTarget?.name || 'item'}?`}
        description="This removes the dish from your menu permanently. Past orders containing this dish retain their order snapshot."
        confirmLabel="Delete Item"
        destructive
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => void handleConfirmDelete()}
      />
    </div>
  );
}
