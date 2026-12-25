import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Clock, Search, Star } from 'lucide-react';
import { apiClient, extractErrorMessage } from '../api/client';
import {
  fetchMenuItemsCached,
  fetchRestaurantDetailCached,
  fetchRestaurantsCached,
  getCachedMenuItems,
  getCachedRestaurantDetail,
  getCachedRestaurants,
  isMenuItemsCacheFresh,
  isRestaurantsCacheFresh,
} from '../api/catalogCache';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { useToast } from '../context/ToastContext';
import { resolveFoodImage } from '../imageAssets';
import { formatINR } from '../utils/currency';
import { formatTime12h } from '../utils/availability';
import { Navbar } from '../components/ui/Navbar';
import { Footer } from '../components/ui/Footer';
import { CartDrawer } from '../components/CartDrawer';
import { FoodCard } from '../components/FoodCard';
import { OrderTimeline } from '../components/OrderTimeline';
import { StatusText } from '../components/ui/StatusText';
import type { EntityId, MenuItem, OrderRecord, Restaurant } from '../types';

type CustomerTab = 'browse' | 'orders' | 'profile';
type BrowseMode = 'restaurants' | 'dishes';

const ORIGIN_FILTERS = [
  { value: 'ALL', label: 'All Cuisines' },
  { value: 'INDIAN', label: 'Indian' },
  { value: 'INTERNATIONAL', label: 'International' },
];

const REGION_OPTIONS = [
  'All Regions',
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

const CATEGORY_OPTIONS = [
  'All',
  'Biryani',
  'Tiffin & Dosas',
  'Curries',
  'Thalis',
  'Street Food',
  'Snacks',
  'Breads',
  'Rice & Bowls',
  'Desserts',
  'Beverages',
  'Noodles',
  'Pizza',
];

const SORT_OPTIONS = [
  { value: 'popularity', label: 'Popularity (Indian first)' },
  { value: 'rating', label: 'Rating: High to Low' },
  { value: 'price_asc', label: 'Price: Low to High' },
  { value: 'price_desc', label: 'Price: High to Low' },
];

export function CustomerDashboard() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user, isAuthenticated, updateProfile } = useAuth();
  const { addItem } = useCart();
  const { showToast } = useToast();

  const urlSearch = searchParams.get('search') || '';
  const urlCategory = searchParams.get('category') || 'All';
  const urlRegion = searchParams.get('region') || 'All Regions';
  const urlOrigin = (searchParams.get('cuisineOrigin') || 'ALL').toUpperCase();
  const urlDiet = searchParams.get('diet') || 'all';
  const urlViewParam = searchParams.get('view');
  const urlRestaurantParam = searchParams.get('restaurant');
  const urlRestaurantId =
    urlRestaurantParam && urlRestaurantParam.trim() ? urlRestaurantParam.trim() : null;
  const derivedView: BrowseMode =
    urlViewParam === 'dishes' || urlDiet !== 'all' || (urlCategory !== 'All' && urlCategory.length > 0)
      ? 'dishes'
      : 'restaurants';
  const searchParamsKey = searchParams.toString();

  const [tab, setTab] = useState<CustomerTab>('browse');
  const [browseMode, setBrowseMode] = useState<BrowseMode>(derivedView);
  const [search, setSearch] = useState(urlSearch);
  const [debouncedSearch, setDebouncedSearch] = useState(urlSearch);
  const [cuisineOrigin, setCuisineOrigin] = useState(urlOrigin);
  const [region, setRegion] = useState(urlRegion);
  const [category, setCategory] = useState(urlCategory);
  const [diet, setDiet] = useState(urlDiet);
  const [maxPrice, setMaxPrice] = useState('');
  const [sort, setSort] = useState('popularity');

  const initialQueryParams = {
    search: urlSearch.trim() || undefined,
    cuisineOrigin: urlOrigin !== 'ALL' ? urlOrigin : undefined,
    region: urlRegion !== 'All Regions' ? urlRegion : undefined,
    category: urlCategory !== 'All' ? urlCategory : undefined,
    diet: urlDiet !== 'all' ? urlDiet : undefined,
    sort: 'popularity',
  };
  const [restaurants, setRestaurants] = useState<Restaurant[]>(
    () => getCachedRestaurants(initialQueryParams) ?? []
  );
  const [dishes, setDishes] = useState<MenuItem[]>(
    () => getCachedMenuItems(initialQueryParams) ?? []
  );
  const [selectedRestaurant, setSelectedRestaurant] = useState<Restaurant | null>(() =>
    urlRestaurantId ? getCachedRestaurantDetail(urlRestaurantId) : null
  );
  const [loadingRestaurant, setLoadingRestaurant] = useState(false);
  const [orders, setOrders] = useState<OrderRecord[]>([]);
  const [loading, setLoading] = useState(
    () => !(getCachedRestaurants(initialQueryParams) && getCachedMenuItems(initialQueryParams))
  );
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [cartOpen, setCartOpen] = useState(false);

  const [profileName, setProfileName] = useState(user?.fullName || '');
  const [profilePhone, setProfilePhone] = useState(user?.phone || '');
  const [profileAddress, setProfileAddress] = useState(user?.address || '');
  const [savingProfile, setSavingProfile] = useState(false);

  const catalogReqIdRef = useRef(0);
  const detailReqIdRef = useRef(0);
  const lastSyncedSearchRef = useRef<string>(searchParamsKey);

  useEffect(() => {
    setProfileName(user?.fullName || '');
    setProfilePhone(user?.phone || '');
    setProfileAddress(user?.address || '');
  }, [user]);

  // Debounce search typing so keystrokes do not trigger duplicate API calls
  useEffect(() => {
    if (search === debouncedSearch) return;
    const timer = window.setTimeout(() => setDebouncedSearch(search), 250);
    return () => window.clearTimeout(timer);
  }, [search, debouncedSearch]);

  // Critical fix: sync URL query changes (e.g. clicking Street Food while on Indian Kitchens)
  useEffect(() => {
    if (lastSyncedSearchRef.current === searchParamsKey) return;
    lastSyncedSearchRef.current = searchParamsKey;

    setTab('browse');
    setSearch(urlSearch);
    setDebouncedSearch(urlSearch);
    setCuisineOrigin(urlOrigin);
    setRegion(urlRegion);
    setCategory(urlCategory);
    setDiet(urlDiet);
    setMaxPrice('');
    setSort('popularity');
    setBrowseMode(derivedView);
    setCatalogError(null);

    if (!urlRestaurantId) {
      detailReqIdRef.current += 1;
      setSelectedRestaurant(null);
      setLoadingRestaurant(false);
    }
  }, [
    searchParamsKey,
    urlSearch,
    urlOrigin,
    urlRegion,
    urlCategory,
    urlDiet,
    derivedView,
    urlRestaurantId,
  ]);

  const queryParams = useMemo(
    () => ({
      search: debouncedSearch.trim() || undefined,
      cuisineOrigin: cuisineOrigin !== 'ALL' ? cuisineOrigin : undefined,
      region: region !== 'All Regions' ? region : undefined,
      category: category !== 'All' ? category : undefined,
      diet: diet !== 'all' ? diet : undefined,
      maxPrice: maxPrice ? Number(maxPrice) : undefined,
      sort,
    }),
    [debouncedSearch, cuisineOrigin, region, category, diet, maxPrice, sort]
  );

  const loadCatalog = useCallback(
    async (force = false) => {
      const reqId = ++catalogReqIdRef.current;
      const cachedRests = getCachedRestaurants(queryParams);
      const cachedItems = getCachedMenuItems(queryParams);
      const hasBothCached = Boolean(cachedRests && cachedItems);

      // Show cached data immediately on repeat/prefetched navigation (0 ms)
      if (hasBothCached && !force) {
        setRestaurants(cachedRests!);
        setDishes(cachedItems!);
        setCatalogError(null);
        setLoading(false);
        if (isRestaurantsCacheFresh(queryParams) && isMenuItemsCacheFresh(queryParams)) {
          return;
        }
      } else {
        setCatalogError(null);
        setLoading(true);
      }

      try {
        const [nextRests, nextItems] = await Promise.all([
          fetchRestaurantsCached(queryParams, { force }),
          fetchMenuItemsCached(queryParams, { force }),
        ]);
        // Guard against stale responses overwriting newly selected categories
        if (reqId !== catalogReqIdRef.current) return;
        setRestaurants(nextRests);
        setDishes(nextItems);
        setCatalogError(null);
      } catch (err) {
        if (reqId !== catalogReqIdRef.current) return;
        const message = extractErrorMessage(err, 'Unable to load menu catalog');
        if (!hasBothCached) {
          setRestaurants([]);
          setDishes([]);
          setCatalogError(message);
        }
        showToast(message, 'error');
      } finally {
        if (reqId === catalogReqIdRef.current) {
          setLoading(false);
        }
      }
    },
    [queryParams, showToast]
  );

  const loadRestaurantDetail = useCallback(
    async (id: EntityId) => {
      const reqId = ++detailReqIdRef.current;
      const cached = getCachedRestaurantDetail(id);
      if (cached) {
        setSelectedRestaurant(cached);
        setLoadingRestaurant(false);
      } else {
        setSelectedRestaurant((prev) =>
          prev && String(prev.id) === String(id) ? prev : null
        );
        setLoadingRestaurant(true);
      }
      try {
        const detail = await fetchRestaurantDetailCached(id);
        if (reqId !== detailReqIdRef.current) return;
        setSelectedRestaurant(detail);
      } catch (err) {
        if (reqId !== detailReqIdRef.current) return;
        showToast(extractErrorMessage(err, 'Unable to load restaurant menu'), 'error');
      } finally {
        if (reqId === detailReqIdRef.current) {
          setLoadingRestaurant(false);
        }
      }
    },
    [showToast]
  );

  const loadOrders = useCallback(async () => {
    if (!isAuthenticated || user?.role !== 'CUSTOMER') return;
    try {
      const { data } = await apiClient.get<{ orders: OrderRecord[] }>('/customer/orders');
      setOrders(data.orders);
    } catch (err) {
      showToast(extractErrorMessage(err, 'Unable to load your orders'), 'error');
    }
  }, [isAuthenticated, user?.role, showToast]);

  useEffect(() => {
    if (tab !== 'browse' || urlRestaurantId) return;
    void loadCatalog();
  }, [tab, urlRestaurantId, loadCatalog]);

  useEffect(() => {
    if (urlRestaurantId) {
      setTab('browse');
      void loadRestaurantDetail(urlRestaurantId);
    }
  }, [urlRestaurantId, loadRestaurantDetail]);

  useEffect(() => {
    if (tab === 'orders') {
      void loadOrders();
    }
  }, [tab, loadOrders]);

  function handleAdd(item: MenuItem, restName: string) {
    const res = addItem(item, restName);
    if (res.blocked) {
      showToast(res.reason || `${item.name} is currently unavailable`, 'error');
      return;
    }
    if (res.switchedRestaurant) {
      showToast(`Started a new bag from ${restName}`, 'info');
    } else {
      showToast(`Added ${item.name} to bag`, 'success');
    }
  }

  function resetFilters() {
    setSearch('');
    setDebouncedSearch('');
    setCuisineOrigin('ALL');
    setRegion('All Regions');
    setCategory('All');
    setDiet('all');
    setMaxPrice('');
    setSort('popularity');
    setBrowseMode('restaurants');
    setCatalogError(null);
    lastSyncedSearchRef.current = '';
    setSearchParams({});
  }

  async function handleSaveProfile(event: FormEvent) {
    event.preventDefault();
    setSavingProfile(true);
    try {
      await updateProfile({
        fullName: profileName.trim(),
        phone: profilePhone.trim(),
        address: profileAddress.trim(),
      });
      showToast('Profile updated', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Failed to update profile'), 'error');
    } finally {
      setSavingProfile(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F4]">
      <Navbar onOpenCart={() => setCartOpen(true)} />

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-10">
        <div className="mb-8 flex flex-col gap-4 border-b border-stone-200 pb-6 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="font-display text-3xl font-bold tracking-tight text-[#1C1917]">
              {selectedRestaurant
                ? selectedRestaurant.name
                : category === 'Street Food'
                ? 'Indian Street Food & Snacks'
                : cuisineOrigin === 'INDIAN'
                ? 'Indian Kitchens'
                : 'Order Regional & Global Food'}
            </h1>
            <p className="mt-1 text-sm text-stone-600">
              {selectedRestaurant
                ? `${selectedRestaurant.region} · ${selectedRestaurant.countryOrState} · ${selectedRestaurant.address}`
                : category === 'Street Food'
                ? 'Chaat, rolls, vada pav, pav bhaji, bajji, and evening favourites, priced in INR (₹).'
                : cuisineOrigin === 'INDIAN'
                ? 'North, South, East, and West Indian kitchens serving freshly prepared classics in INR (₹).'
                : 'Discover regional Indian classics and curated international kitchens, priced in INR (₹).'}
            </p>
          </div>

          <div className="inline-flex items-center gap-1 rounded-lg bg-stone-200/70 p-1">
            {[
              { id: 'browse' as const, label: 'Browse' },
              { id: 'orders' as const, label: 'My Orders' },
              { id: 'profile' as const, label: 'Profile' },
            ].map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setTab(item.id);
                  if (item.id !== 'browse') {
                    setSelectedRestaurant(null);
                  }
                }}
                className={`rounded-md px-3.5 py-1.5 text-xs font-medium transition-colors whitespace-nowrap ${
                  tab === item.id
                    ? 'bg-white text-[#1C1917] shadow-xs'
                    : 'text-stone-600 hover:text-[#1C1917]'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        {tab === 'browse' && selectedRestaurant ? (
          <div className="space-y-8">
            <button
              type="button"
              onClick={() => {
                detailReqIdRef.current += 1;
                setSelectedRestaurant(null);
                setLoadingRestaurant(false);
                if (searchParams.get('restaurant')) {
                  const next = new URLSearchParams(searchParams);
                  next.delete('restaurant');
                  lastSyncedSearchRef.current = next.toString();
                  setSearchParams(next);
                }
              }}
              className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-600 hover:text-[#1C1917]"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to all kitchens</span>
            </button>

            <div className="grid grid-cols-1 gap-6 overflow-hidden rounded-2xl border border-stone-200 bg-white lg:grid-cols-12">
              <img
                src={resolveFoodImage(selectedRestaurant.imageUrl)}
                alt={selectedRestaurant.name}
                referrerPolicy="no-referrer"
                className="h-64 w-full object-cover lg:col-span-5 lg:h-full"
              />
              <div className="flex flex-col justify-center p-6 lg:col-span-7 lg:p-8">
                <p className="text-xs font-semibold uppercase tracking-wide text-[#C2410C]">
                  {selectedRestaurant.region} · {selectedRestaurant.countryOrState}
                </p>
                <h2 className="mt-1 font-display text-3xl font-bold text-[#1C1917]">
                  {selectedRestaurant.name}
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-stone-600">
                  {selectedRestaurant.description}
                </p>
                <div className="mt-5 flex flex-wrap items-center gap-5 text-xs text-stone-600">
                  <span className="inline-flex items-center gap-1 font-semibold text-[#1C1917] tabular-nums">
                    <Star className="h-3.5 w-3.5 fill-[#D97706] text-[#D97706]" />
                    {selectedRestaurant.rating.toFixed(1)}
                  </span>
                  <span className="inline-flex items-center gap-1 tabular-nums">
                    <Clock className="h-3.5 w-3.5" />
                    {selectedRestaurant.deliveryTimeMins} mins
                  </span>
                  <span>{selectedRestaurant.phone}</span>
                  {selectedRestaurant.openTime && selectedRestaurant.closeTime && (
                    <span className="tabular-nums">
                      Hours: {formatTime12h(selectedRestaurant.openTime)}–{formatTime12h(selectedRestaurant.closeTime)}
                      {selectedRestaurant.timezone ? ` (${selectedRestaurant.timezone})` : ''}
                    </span>
                  )}
                  <span
                    className={
                      selectedRestaurant.isOpen ? 'font-medium text-[#166534]' : 'text-red-700'
                    }
                  >
                    {selectedRestaurant.isOpen ? 'Accepting orders' : 'Closed'}
                  </span>
                </div>
              </div>
            </div>

            {(selectedRestaurant.menuItems || []).length === 0 ? (
              <div className="rounded-xl border border-stone-200 bg-white px-6 py-14 text-center">
                <p className="text-base font-medium text-[#1C1917]">No menu items available yet</p>
                <p className="mt-1 text-sm text-stone-500">
                  This kitchen has not published dishes to its menu yet.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {(selectedRestaurant.menuItems || []).map((dish) => (
                  <FoodCard
                    key={dish.id}
                    item={dish}
                    showRestaurant={false}
                    disabled={!selectedRestaurant.isOpen}
                    onAdd={(d) => handleAdd(d, selectedRestaurant.name)}
                  />
                ))}
              </div>
            )}
          </div>
        ) : tab === 'browse' ? (
          <div className="space-y-6">
            {/* Search & Filter Panel */}
            <div className="space-y-3 rounded-xl border border-stone-200 bg-white p-4">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-stone-400" />
                  <input
                    type="search"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search biryani, dosa, ingredients, or kitchen name"
                    className="w-full rounded-lg border border-stone-300 py-2 pr-3 pl-9 text-sm text-[#1C1917] placeholder:text-stone-400 focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
                  />
                </div>

                <div className="inline-flex rounded-lg bg-stone-100 p-1 shrink-0">
                  {[
                    { id: 'restaurants' as const, label: `Kitchens (${restaurants.length})` },
                    { id: 'dishes' as const, label: `Dishes (${dishes.length})` },
                  ].map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => setBrowseMode(m.id)}
                      className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap tabular-nums ${
                        browseMode === m.id
                          ? 'bg-white text-[#1C1917] shadow-xs'
                          : 'text-stone-600 hover:text-[#1C1917]'
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
                <select
                  value={cuisineOrigin}
                  onChange={(e) => setCuisineOrigin(e.target.value)}
                  aria-label="Filter by cuisine origin"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  {ORIGIN_FILTERS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>

                <select
                  value={region}
                  onChange={(e) => setRegion(e.target.value)}
                  aria-label="Filter by region or cuisine"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  {REGION_OPTIONS.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>

                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  aria-label="Filter by food category"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  {CATEGORY_OPTIONS.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat === 'All' ? 'All Categories' : cat}
                    </option>
                  ))}
                </select>

                <select
                  value={diet}
                  onChange={(e) => setDiet(e.target.value)}
                  aria-label="Filter by diet"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  <option value="all">Veg &amp; Non-Veg</option>
                  <option value="veg">Pure Veg Only</option>
                  <option value="non_veg">Non-Veg Only</option>
                </select>

                <select
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  aria-label="Filter by max price"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  <option value="">Any Price (₹)</option>
                  <option value="150">Under ₹150</option>
                  <option value="250">Under ₹250</option>
                  <option value="350">Under ₹350</option>
                  <option value="500">Under ₹500</option>
                </select>

                <select
                  value={sort}
                  onChange={(e) => setSort(e.target.value)}
                  aria-label="Sort results"
                  className="rounded-lg border border-stone-300 bg-white px-2.5 py-2 text-xs font-medium text-[#1C1917] focus:border-[#C2410C] focus:outline-none"
                >
                  {SORT_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              {(search ||
                cuisineOrigin !== 'ALL' ||
                region !== 'All Regions' ||
                category !== 'All' ||
                diet !== 'all' ||
                maxPrice) && (
                <div className="flex items-center justify-between pt-1 text-xs text-stone-500">
                  <span>
                    Showing filtered results ({restaurants.length} kitchens · {dishes.length} dishes)
                  </span>
                  <button
                    type="button"
                    onClick={resetFilters}
                    className="font-semibold text-[#C2410C] hover:underline"
                  >
                    Clear filters
                  </button>
                </div>
              )}
            </div>

            {loadingRestaurant ? (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
                {[1, 2, 3].map((n) => (
                  <div key={n} className="h-72 animate-pulse rounded-xl bg-stone-200/70" />
                ))}
              </div>
            ) : catalogError ? (
              <div className="rounded-xl border border-red-200 bg-red-50 px-6 py-12 text-center">
                <p className="text-base font-medium text-red-900">Unable to load menu</p>
                <p className="mt-1 text-sm text-red-700">{catalogError}</p>
                <button
                  type="button"
                  onClick={() => void loadCatalog(true)}
                  className="mt-4 rounded-lg bg-[#C2410C] px-4 py-2 text-xs font-semibold text-white hover:bg-[#9A3412]"
                >
                  Retry
                </button>
              </div>
            ) : loading ? (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
                {[1, 2, 3, 4, 5, 6].map((n) => (
                  <div key={n} className="h-72 animate-pulse rounded-xl bg-stone-200/70" />
                ))}
              </div>
            ) : browseMode === 'dishes' ? (
              dishes.length === 0 ? (
                <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center">
                  {search ||
                  cuisineOrigin !== 'ALL' ||
                  region !== 'All Regions' ||
                  category !== 'All' ||
                  diet !== 'all' ||
                  maxPrice ? (
                    <>
                      <p className="text-base font-medium text-[#1C1917]">No matching dishes</p>
                      <p className="mt-1 text-sm text-stone-500">
                        Try adjusting your cuisine, diet, or INR price filter.
                      </p>
                      <button
                        type="button"
                        onClick={resetFilters}
                        className="mt-4 rounded-lg border border-stone-300 px-4 py-2 text-xs font-medium text-stone-700 hover:bg-stone-50"
                      >
                        Reset Filters
                      </button>
                    </>
                  ) : (
                    <>
                      <p className="text-base font-medium text-[#1C1917]">No dishes available right now</p>
                      <p className="mt-1 text-sm text-stone-500">
                        The catalogue returned zero dishes from the database.
                      </p>
                      <button
                        type="button"
                        onClick={() => void loadCatalog(true)}
                        className="mt-4 rounded-lg border border-stone-300 px-4 py-2 text-xs font-medium text-stone-700 hover:bg-stone-50"
                      >
                        Retry
                      </button>
                    </>
                  )}
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                  {dishes.map((dish) => (
                    <FoodCard
                      key={dish.id}
                      item={dish}
                      onAdd={(d) => handleAdd(d, d.restaurantName || 'Kitchen')}
                      compact
                    />
                  ))}
                </div>
              )
            ) : restaurants.length === 0 ? (
              <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center">
                {search ||
                cuisineOrigin !== 'ALL' ||
                region !== 'All Regions' ||
                category !== 'All' ||
                diet !== 'all' ||
                maxPrice ? (
                  <>
                    <p className="text-base font-medium text-[#1C1917]">No matching kitchens</p>
                    <p className="mt-1 text-sm text-stone-500">
                      Try clearing your search or region filters.
                    </p>
                    <button
                      type="button"
                      onClick={resetFilters}
                      className="mt-4 rounded-lg border border-stone-300 px-4 py-2 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      Reset Filters
                    </button>
                  </>
                ) : (
                  <>
                    <p className="text-base font-medium text-[#1C1917]">No kitchens available right now</p>
                    <p className="mt-1 text-sm text-stone-500">
                      The catalogue returned zero restaurants from the database.
                    </p>
                    <button
                      type="button"
                      onClick={() => void loadCatalog(true)}
                      className="mt-4 rounded-lg border border-stone-300 px-4 py-2 text-xs font-medium text-stone-700 hover:bg-stone-50"
                    >
                      Retry
                    </button>
                  </>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
                {restaurants.map((rest) => (
                  <button
                    key={rest.id}
                    type="button"
                    onClick={() => void loadRestaurantDetail(rest.id)}
                    className="group flex flex-col overflow-hidden rounded-xl border border-stone-200 bg-white text-left transition-all duration-150 hover:-translate-y-0.5 hover:shadow-md"
                  >
                    <div className="aspect-[16/10] w-full overflow-hidden bg-[#F4EFE6]">
                      <img
                        src={resolveFoodImage(rest.imageUrl)}
                        alt={rest.name}
                        referrerPolicy="no-referrer"
                        className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
                      />
                    </div>
                    <div className="flex flex-1 flex-col p-5">
                      <div className="flex items-center justify-between gap-2 text-xs text-stone-500">
                        <span
                          className={`font-medium ${
                            rest.cuisineOrigin === 'INDIAN' ? 'text-[#C2410C]' : 'text-stone-600'
                          }`}
                        >
                          {rest.region} · {rest.countryOrState}
                        </span>
                        <span className="inline-flex items-center gap-1 font-semibold text-[#1C1917] tabular-nums">
                          <Star className="h-3.5 w-3.5 fill-[#D97706] text-[#D97706]" />
                          {rest.rating.toFixed(1)}
                        </span>
                      </div>
                      <h2 className="mt-1.5 font-display text-xl font-semibold text-[#1C1917]">
                        {rest.name}
                      </h2>
                      <p className="mt-1.5 flex-1 text-xs leading-relaxed text-stone-600 line-clamp-2">
                        {rest.description}
                      </p>
                      <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3 text-xs text-stone-500">
                        <span className="tabular-nums">
                          {rest.deliveryTimeMins} mins
                          {rest.menuCount ? ` · ${rest.menuCount} dishes` : ''}
                        </span>
                        <span className="font-semibold text-[#C2410C]">View Menu</span>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : tab === 'orders' ? (
          !isAuthenticated || user?.role !== 'CUSTOMER' ? (
            <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center">
              <p className="text-base font-medium text-[#1C1917]">Sign in to view your orders</p>
              <p className="mt-1 text-sm text-stone-500">
                Customer order history is protected on the backend with JWT authentication.
              </p>
              <Link
                to="/login"
                className="mt-5 inline-block rounded-lg bg-[#C2410C] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#9A3412]"
              >
                Sign In
              </Link>
            </div>
          ) : orders.length === 0 ? (
            <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center">
              <p className="text-base font-medium text-[#1C1917]">No orders yet</p>
              <p className="mt-1 text-sm text-stone-500">
                Add items from any kitchen to place your first order.
              </p>
              <button
                type="button"
                onClick={() => setTab('browse')}
                className="mt-5 rounded-lg bg-[#C2410C] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#9A3412]"
              >
                Browse Kitchens
              </button>
            </div>
          ) : (
            <div className="space-y-6">
              {orders.map((order) => (
                <article
                  key={order.id}
                  className="rounded-xl border border-stone-200 bg-white p-6"
                >
                  <div className="flex flex-col gap-3 border-b border-stone-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className="text-xs text-stone-500">
                        <span className="font-mono font-medium text-[#1C1917]">
                          {order.orderNumber}
                        </span>
                        {' · '}
                        {order.restaurantName}
                        {' · '}
                        {new Date(order.createdAt).toLocaleString()}
                      </p>
                      <p className="mt-1 text-lg font-semibold">
                        <StatusText status={order.status} />
                      </p>
                    </div>
                    <div className="flex items-center gap-4">
                      <span className="font-mono text-base font-semibold tabular-nums text-[#1C1917]">
                        {formatINR(order.total, true)}
                      </span>
                      <Link
                        to={`/orders/${order.id}`}
                        className="rounded-lg border border-stone-300 px-3.5 py-2 text-xs font-medium text-[#1C1917] hover:border-[#C2410C] hover:text-[#C2410C]"
                      >
                        Details
                      </Link>
                    </div>
                  </div>
                  <div className="pt-5">
                    <OrderTimeline status={order.status} />
                  </div>
                </article>
              ))}
            </div>
          )
        ) : !isAuthenticated ? (
          <div className="rounded-xl border border-stone-200 bg-white px-6 py-16 text-center">
            <p className="text-base font-medium text-[#1C1917]">Sign in to manage your profile</p>
            <Link
              to="/login"
              className="mt-4 inline-block rounded-lg bg-[#C2410C] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#9A3412]"
            >
              Sign In
            </Link>
          </div>
        ) : (
          <form
            onSubmit={handleSaveProfile}
            className="max-w-xl space-y-4 rounded-xl border border-stone-200 bg-white p-6"
          >
            <h2 className="font-display text-xl font-semibold text-[#1C1917]">Account Profile</h2>
            <p className="text-xs text-stone-500">Signed in as {user?.email}</p>
            <div>
              <label htmlFor="prof-name" className="mb-1 block text-xs font-medium text-stone-700">
                Full Name
              </label>
              <input
                id="prof-name"
                type="text"
                required
                value={profileName}
                onChange={(e) => setProfileName(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
              />
            </div>
            <div>
              <label htmlFor="prof-phone" className="mb-1 block text-xs font-medium text-stone-700">
                Phone
              </label>
              <input
                id="prof-phone"
                type="tel"
                value={profilePhone}
                onChange={(e) => setProfilePhone(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
              />
            </div>
            <div>
              <label htmlFor="prof-addr" className="mb-1 block text-xs font-medium text-stone-700">
                Default Delivery Address
              </label>
              <input
                id="prof-addr"
                type="text"
                value={profileAddress}
                onChange={(e) => setProfileAddress(e.target.value)}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
              />
            </div>
            <button
              type="submit"
              disabled={savingProfile}
              className="rounded-lg bg-[#C2410C] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#9A3412] disabled:opacity-60"
            >
              {savingProfile ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        )}
      </main>

      <Footer />
      <CartDrawer
        open={cartOpen}
        onClose={() => setCartOpen(false)}
        onOrderCreated={() => void loadOrders()}
      />
    </div>
  );
}
