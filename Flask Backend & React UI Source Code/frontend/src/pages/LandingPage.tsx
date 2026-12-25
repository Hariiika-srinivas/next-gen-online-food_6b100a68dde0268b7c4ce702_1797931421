import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bike,
  Clock,
  MapPin,
  Search,
  ShieldCheck,
  Star,
  Store,
  Tag,
} from 'lucide-react';
import {
  fetchMenuItemsCached,
  fetchRestaurantsCached,
  getCachedMenuItems,
  getCachedRestaurants,
  isMenuItemsCacheFresh,
  isRestaurantsCacheFresh,
} from '../api/catalogCache';
import { useCart } from '../context/CartContext';
import { useToast } from '../context/ToastContext';
import { HERO_IMAGE, IMAGE_BY_KEY, resolveFoodImage } from '../imageAssets';
import { Navbar, getSavedLocation, saveLocation } from '../components/ui/Navbar';
import { Footer } from '../components/ui/Footer';
import { CartDrawer } from '../components/CartDrawer';
import { FoodCard } from '../components/FoodCard';
import type { MenuItem, Restaurant } from '../types';

const LOCATIONS = [
  'Hyderabad · Jubilee Hills',
  'Bengaluru · Indiranagar',
  'Mumbai · Bandra West',
  'Delhi · Connaught Place',
  'Kolkata · Park Street',
  'Chennai · T. Nagar',
];

const REGIONAL_COLLECTIONS = [
  {
    region: 'North Indian',
    subtitle: 'Tandoor curries, butter naan, dal makhani & thalis',
    states: 'Punjab · Delhi',
    image: IMAGE_BY_KEY.dish_punjabi_thali,
    accent: 'text-[#9A3412]',
  },
  {
    region: 'South Indian',
    subtitle: 'Crispy dosas, idli sambar, appam & dum biryani',
    states: 'Karnataka · Telangana · Kerala',
    image: IMAGE_BY_KEY.dish_masala_dosa,
    accent: 'text-[#166534]',
  },
  {
    region: 'East Indian',
    subtitle: 'Mustard fish curry, Kolkata biryani & mishti doi',
    states: 'West Bengal · Odisha',
    image: IMAGE_BY_KEY.dish_bengali_fish_curry,
    accent: 'text-[#92400E]',
  },
  {
    region: 'West Indian',
    subtitle: 'Pav bhaji, vada pav, Gujarati thali & Goan curry',
    states: 'Maharashtra · Gujarat · Goa',
    image: IMAGE_BY_KEY.dish_pav_bhaji,
    accent: 'text-[#B45309]',
  },
];

const SAMPLE_TESTIMONIALS = [
  {
    name: 'Neha Kulkarni',
    role: 'Customer · Sample review',
    quote:
      'Finally a menu where Masala Dosa, Punjabi Thali, and Kolkata Biryani are front and centre, with accurate spice levels and clear INR pricing.',
  },
  {
    name: 'Meera Reddy',
    role: 'Restaurant Partner · Sample review',
    quote:
      'Updating dish regions, portion notes, and kitchen tickets inside one calm workspace keeps weekend dinner rushes smooth.',
  },
  {
    name: 'Rohan Verma',
    role: 'Delivery Partner · Sample review',
    quote:
      'Pickup and drop-off addresses show up clearly as soon as kitchens mark meals ready, with transparent trip payouts.',
  },
];

function sliceLandingData(allRestaurants: Restaurant[], allItems: MenuItem[]) {
  return {
    indianRestaurants: allRestaurants.filter((r) => r.cuisineOrigin === 'INDIAN').slice(0, 6),
    popularIndian: allItems.filter((i) => i.cuisineOrigin === 'INDIAN' && i.isTrending).slice(0, 8),
    streetFood: allItems
      .filter(
        (i) =>
          i.cuisineOrigin === 'INDIAN' &&
          (i.category.toLowerCase().includes('street food') ||
            (i.tags || []).some((t) => t.toLowerCase().includes('street food')))
      )
      .slice(0, 8),
    internationalDishes: allItems.filter((i) => i.cuisineOrigin === 'INTERNATIONAL').slice(0, 4),
    internationalRestaurants: allRestaurants
      .filter((r) => r.cuisineOrigin === 'INTERNATIONAL')
      .slice(0, 5),
  };
}

export function LandingPage() {
  const cachedRest = getCachedRestaurants({ sort: 'popularity' });
  const cachedItems = getCachedMenuItems({ sort: 'popularity' });
  const initialSliced = cachedRest && cachedItems ? sliceLandingData(cachedRest, cachedItems) : null;

  const [indianRestaurants, setIndianRestaurants] = useState<Restaurant[]>(
    initialSliced?.indianRestaurants ?? []
  );
  const [popularIndian, setPopularIndian] = useState<MenuItem[]>(
    initialSliced?.popularIndian ?? []
  );
  const [streetFood, setStreetFood] = useState<MenuItem[]>(initialSliced?.streetFood ?? []);
  const [internationalDishes, setInternationalDishes] = useState<MenuItem[]>(
    initialSliced?.internationalDishes ?? []
  );
  const [internationalRestaurants, setInternationalRestaurants] = useState<Restaurant[]>(
    initialSliced?.internationalRestaurants ?? []
  );
  const [searchText, setSearchText] = useState('');
  const [location, setLocation] = useState(() => getSavedLocation());
  const [loading, setLoading] = useState(!initialSliced);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [cartOpen, setCartOpen] = useState(false);

  const { addItem } = useCart();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const loadLanding = useCallback(async (force = false) => {
    const hasCache = Boolean(
      getCachedRestaurants({ sort: 'popularity' }) && getCachedMenuItems({ sort: 'popularity' })
    );
    if (!force && hasCache && isRestaurantsCacheFresh({ sort: 'popularity' }) && isMenuItemsCacheFresh({ sort: 'popularity' })) {
      return;
    }
    if (!hasCache) setLoading(true);
    setLoadError(null);
    try {
      const [allRestaurants, allItems] = await Promise.all([
        fetchRestaurantsCached({ sort: 'popularity' }, { force }),
        fetchMenuItemsCached({ sort: 'popularity' }, { force }),
      ]);
      const sliced = sliceLandingData(allRestaurants, allItems);
      setIndianRestaurants(sliced.indianRestaurants);
      setPopularIndian(sliced.popularIndian);
      setStreetFood(sliced.streetFood);
      setInternationalDishes(sliced.internationalDishes);
      setInternationalRestaurants(sliced.internationalRestaurants);
    } catch {
      if (!hasCache) {
        setLoadError('Unable to load menus right now. Please check the server and retry.');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLanding();
  }, [loadLanding]);

  function handleSearchSubmit(event: FormEvent) {
    event.preventDefault();
    const params = new URLSearchParams();
    if (searchText.trim()) params.set('search', searchText.trim());
    navigate(`/customer${params.toString() ? `?${params.toString()}` : ''}`);
  }

  function handleQuickAdd(item: MenuItem) {
    const res = addItem(item, item.restaurantName || 'Kitchen');
    if (res.blocked) {
      showToast(res.reason || `${item.name} is currently unavailable`, 'error');
      return;
    }
    if (res.switchedRestaurant) {
      showToast(`Started a new bag from ${item.restaurantName || 'this kitchen'}`, 'info');
    } else {
      showToast(`Added ${item.name} to bag`, 'success');
    }
  }

  function handleLocationUpdate(next: string) {
    setLocation(next);
    saveLocation(next);
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F4] text-[#1C1917]">
      <Navbar
        onOpenCart={() => setCartOpen(true)}
        location={location}
        onLocationChange={handleLocationUpdate}
      />

      <main className="flex-1">
        {/* Hero Split */}
        <section className="border-b border-stone-200/80 bg-[#FBF8F1]">
          <div className="mx-auto grid max-w-7xl grid-cols-1 items-stretch gap-10 px-6 py-12 lg:grid-cols-12 lg:py-16">
            <div className="flex flex-col justify-center lg:col-span-6">
              <p className="text-xs font-semibold tracking-wide text-[#C2410C] uppercase">
                Regional Indian Kitchens · Plus Global Favourites
              </p>
              <h1 className="mt-3 font-display text-balance text-4xl font-bold leading-[1.06] tracking-tight text-[#1C1917] sm:text-5xl lg:text-[3.5rem]">
                Discover the Flavours of India
              </h1>
              <p className="mt-5 max-w-lg text-base leading-relaxed text-stone-600">
                From slow-cooked Hyderabadi biryani and crispy Bangalore dosas to Kolkata fish curry and Mumbai pav bhaji — with curated Korean, Japanese, Chinese, Italian, and Mexican favourites when cravings wander.
              </p>

              <form
                onSubmit={handleSearchSubmit}
                className="mt-7 flex max-w-xl flex-col gap-2 rounded-xl border border-stone-300 bg-white p-2 shadow-xs sm:flex-row sm:items-center"
              >
                <div className="flex items-center gap-1.5 border-b border-stone-200 px-2 pb-2 sm:border-r sm:border-b-0 sm:pr-3 sm:pb-0">
                  <MapPin className="h-4 w-4 shrink-0 text-[#C2410C]" />
                  <select
                    value={location}
                    onChange={(e) => handleLocationUpdate(e.target.value)}
                    aria-label="Delivery city"
                    className="w-full cursor-pointer bg-transparent text-xs font-medium text-[#1C1917] focus:outline-none sm:w-36"
                  >
                    {LOCATIONS.map((loc) => (
                      <option key={loc} value={loc}>
                        {loc.split(' · ')[0]}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute top-1/2 left-2.5 h-4 w-4 -translate-y-1/2 text-stone-400" />
                  <input
                    type="search"
                    value={searchText}
                    onChange={(e) => setSearchText(e.target.value)}
                    placeholder="Search dosa, biryani, thali, pav bhaji..."
                    aria-label="Search dishes and restaurants"
                    className="w-full rounded-lg bg-transparent py-2 pr-2 pl-9 text-sm text-[#1C1917] placeholder:text-stone-400 focus:outline-none"
                  />
                </div>

                <button
                  type="submit"
                  className="rounded-lg bg-[#C2410C] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#9A3412] whitespace-nowrap shrink-0"
                >
                  Explore Menu
                </button>
              </form>

              <div className="mt-5 flex flex-wrap items-center gap-4 text-xs text-stone-600">
                <Link
                  to="/customer?region=North%20Indian"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  North Indian
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?region=South%20Indian"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  South Indian
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?region=East%20Indian"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  East Indian
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?region=West%20Indian"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  West Indian
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?view=dishes&category=Thalis"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  Thalis
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?view=dishes&category=Street%20Food"
                  className="font-medium underline-offset-4 hover:text-[#C2410C] hover:underline"
                >
                  Street Food
                </Link>
                <span aria-hidden="true" className="text-stone-300">·</span>
                <Link
                  to="/customer?diet=veg"
                  className="font-medium text-[#166534] underline-offset-4 hover:underline"
                >
                  Pure Veg Dishes
                </Link>
              </div>
            </div>

            <div className="overflow-hidden rounded-2xl border border-stone-200 bg-[#F4EFE6] lg:col-span-6">
              <img
                src={HERO_IMAGE}
                alt="Traditional Indian dining spread featuring saffron biryani, butter chicken, paneer butter masala, garlic naan, masala dosa, and chutneys"
                referrerPolicy="no-referrer"
                className="h-80 w-full object-cover lg:h-full lg:min-h-[430px]"
              />
            </div>
          </div>
        </section>

        {/* Regional Food Collections */}
        <section className="mx-auto max-w-7xl px-6 py-14">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="font-display text-3xl font-semibold tracking-tight text-[#1C1917]">
                Regional Collections Across India
              </h2>
              <p className="mt-1.5 text-sm text-stone-600">
                Explore distinct spice traditions, breads, curries, tiffin, and sweets from every corner of the country.
              </p>
            </div>
            <Link
              to="/customer?cuisineOrigin=INDIAN"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C2410C] hover:text-[#9A3412]"
            >
              <span>All Indian dishes</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {REGIONAL_COLLECTIONS.map((col) => (
              <Link
                key={col.region}
                to={`/customer?region=${encodeURIComponent(col.region)}`}
                className="group flex flex-col overflow-hidden rounded-xl border border-stone-200 bg-white transition-all duration-150 hover:-translate-y-0.5 hover:border-stone-300 hover:shadow-md"
              >
                <div className="aspect-[4/3] w-full overflow-hidden bg-[#F4EFE6]">
                  <img
                    src={col.image}
                    alt={`${col.region} dishes`}
                    referrerPolicy="no-referrer"
                    className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]"
                  />
                </div>
                <div className="flex flex-1 flex-col p-5">
                  <p className={`text-[11px] font-semibold uppercase tracking-wide ${col.accent}`}>
                    {col.states}
                  </p>
                  <h3 className="mt-1 font-display text-xl font-semibold text-[#1C1917]">
                    {col.region}
                  </h3>
                  <p className="mt-1.5 flex-1 text-xs leading-relaxed text-stone-600">
                    {col.subtitle}
                  </p>
                  <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-[#1C1917] group-hover:text-[#C2410C]">
                    <span>Browse region</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Popular Indian Dishes */}
        <section className="border-y border-stone-200/80 bg-white py-14">
          <div className="mx-auto max-w-7xl px-6">
            <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <h2 className="font-display text-3xl font-semibold tracking-tight text-[#1C1917]">
                  Popular Indian Dishes
                </h2>
                <p className="mt-1.5 text-sm text-stone-600">
                  Freshly prepared curries, dum biryanis, crisp dosas, thalis, and regional favourites.
                </p>
              </div>
              <Link
                to="/customer?view=dishes&cuisineOrigin=INDIAN"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C2410C] hover:text-[#9A3412]"
              >
                <span>View all Indian dishes</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            {loadError ? (
              <div className="rounded-xl border border-red-200 bg-red-50 px-6 py-8 text-center">
                <p className="text-sm font-medium text-red-900">{loadError}</p>
                <button
                  type="button"
                  onClick={() => void loadLanding(true)}
                  className="mt-3 rounded-lg bg-[#C2410C] px-4 py-2 text-xs font-semibold text-white hover:bg-[#9A3412]"
                >
                  Retry
                </button>
              </div>
            ) : loading ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {[1, 2, 3, 4].map((n) => (
                  <div key={n} className="h-80 animate-pulse rounded-xl bg-stone-200/70" />
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {popularIndian.map((item) => (
                  <FoodCard
                    key={item.id}
                    item={item}
                    onAdd={handleQuickAdd}
                    compact
                  />
                ))}
              </div>
            )}
          </div>
        </section>

        {/* Best Indian Restaurants */}
        <section className="mx-auto max-w-7xl px-6 py-14">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="font-display text-3xl font-semibold tracking-tight text-[#1C1917]">
                Best Indian Kitchens
              </h2>
              <p className="mt-1.5 text-sm text-stone-600">
                Top-rated kitchens spanning Punjab, Delhi, Karnataka, Telangana, Kerala, West Bengal, Maharashtra, and Gujarat.
              </p>
            </div>
            <Link
              to="/customer?cuisineOrigin=INDIAN"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C2410C] hover:text-[#9A3412]"
            >
              <span>All kitchens</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {loading ? (
            <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-3">
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-72 animate-pulse rounded-xl bg-stone-200/70" />
              ))}
            </div>
          ) : (
            <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-3">
              {indianRestaurants.map((rest) => (
                <Link
                  key={rest.id}
                  to={`/customer?restaurant=${rest.id}`}
                  className="group flex flex-col overflow-hidden rounded-xl border border-stone-200 bg-white transition-all duration-150 hover:-translate-y-0.5 hover:shadow-md"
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
                      <span className="font-medium text-[#C2410C]">
                        {rest.region} · {rest.countryOrState}
                      </span>
                      <span className="inline-flex items-center gap-1 font-semibold text-[#1C1917] tabular-nums">
                        <Star className="h-3.5 w-3.5 fill-[#D97706] text-[#D97706]" />
                        {rest.rating.toFixed(1)}
                      </span>
                    </div>
                    <h3 className="mt-1.5 font-display text-xl font-semibold text-[#1C1917]">
                      {rest.name}
                    </h3>
                    <p className="mt-1.5 flex-1 text-xs leading-relaxed text-stone-600 line-clamp-2">
                      {rest.description}
                    </p>
                    <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3 text-xs text-stone-500">
                      <span className="inline-flex items-center gap-1 tabular-nums">
                        <Clock className="h-3.5 w-3.5" />
                        {rest.deliveryTimeMins} mins
                      </span>
                      <span className="font-medium text-[#166534]">
                        {rest.menuCount ? `${rest.menuCount} dishes` : 'Open now'}
                      </span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Indian Street Food + Offer Strip */}
        <section className="border-y border-stone-200/80 bg-[#FBF4E7] py-14">
          <div className="mx-auto max-w-7xl px-6">
            <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
              <div>
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[#B45309]">
                  <Tag className="h-3.5 w-3.5" />
                  Free delivery on orders ₹399 and above
                </p>
                <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight text-[#1C1917]">
                  Indian Street Food &amp; Evening Snacks
                </h2>
                <p className="mt-1.5 text-sm text-stone-600">
                  Regional favourites across India — pani puri, Kolkata puchka, kathi rolls, aloo tikki, vada pav, pav bhaji, mirchi bajji, and punugulu.
                </p>
              </div>
              <Link
                to="/customer?view=dishes&category=Street%20Food"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#9A3412] hover:underline whitespace-nowrap shrink-0"
              >
                <span>See all street food</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            {loading ? (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {[1, 2, 3, 4].map((n) => (
                  <div key={n} className="h-80 animate-pulse rounded-xl bg-stone-200/70" />
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {streetFood.map((item) => (
                  <FoodCard
                    key={item.id}
                    item={item}
                    onAdd={handleQuickAdd}
                    compact
                  />
                ))}
              </div>
            )}
          </div>
        </section>

        {/* International Favourites (Secondary Section Below Indian Content) */}
        <section className="mx-auto max-w-7xl px-6 py-14">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="font-display text-2xl font-semibold tracking-tight text-[#1C1917]">
                International Favourites
              </h2>
              <p className="mt-1 text-sm text-stone-600">
                A smaller curated selection of Korean, Japanese, Chinese, Italian, and Mexican kitchens.
              </p>
            </div>
            <Link
              to="/customer?cuisineOrigin=INTERNATIONAL"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-stone-700 hover:text-[#C2410C]"
            >
              <span>Browse global menu</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-4 border-b border-stone-200 pb-4 text-xs font-medium text-stone-600">
            {internationalRestaurants.map((r) => (
              <Link
                key={r.id}
                to={`/customer?restaurant=${r.id}`}
                className="hover:text-[#C2410C]"
              >
                {r.region} · {r.name}
              </Link>
            ))}
          </div>

          {loading ? (
            <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="h-80 animate-pulse rounded-xl bg-stone-200/70" />
              ))}
            </div>
          ) : (
            <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {internationalDishes.map((item) => (
                <FoodCard
                  key={item.id}
                  item={item}
                  onAdd={handleQuickAdd}
                  compact
                />
              ))}
            </div>
          )}
        </section>

        {/* Three Dedicated Workspaces */}
        <section id="how-it-works" className="border-t border-stone-200 bg-white py-16">
          <div className="mx-auto max-w-7xl px-6">
            <div className="max-w-2xl">
              <h2 className="font-display text-3xl font-semibold tracking-tight text-[#1C1917]">
                Three dedicated workspaces, one connected order flow
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-stone-600">
                Every action persists to Amazon DynamoDB and is protected on the server with JWT authentication and role-based access control.
              </p>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
              <div className="rounded-xl border border-stone-200 bg-[#FAF8F4] p-6">
                <ShieldCheck className="h-6 w-6 text-[#C2410C]" />
                <h3 className="mt-4 font-display text-xl font-semibold text-[#1C1917]">
                  01. Customer Ordering
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">
                  Filter by Indian region, global cuisine, diet, or INR budget. Manage a persistent bag and track every stage from order placed to delivered.
                </p>
                <Link
                  to="/register?role=CUSTOMER"
                  className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-[#C2410C] hover:text-[#9A3412]"
                >
                  <span>Order as Customer</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="rounded-xl border border-stone-200 bg-[#FAF8F4] p-6">
                <Store className="h-6 w-6 text-[#166534]" />
                <h3 className="mt-4 font-display text-xl font-semibold text-[#1C1917]">
                  02. Kitchen Management
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">
                  Accept or decline tickets, update prep stages, manage regional menus with spice levels and portions, and review INR sales analytics.
                </p>
                <Link
                  to="/register?role=RESTAURANT"
                  className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-[#166534] hover:underline"
                >
                  <span>Open Restaurant Portal</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="rounded-xl border border-stone-200 bg-[#FAF8F4] p-6">
                <Bike className="h-6 w-6 text-[#B45309]" />
                <h3 className="mt-4 font-display text-xl font-semibold text-[#1C1917]">
                  03. Partner Dispatch
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">
                  Pick up ready orders, follow clear pickup and drop-off addresses, mark deliveries complete, and track trip payouts in INR.
                </p>
                <Link
                  to="/register?role=DELIVERY_PARTNER"
                  className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-[#B45309] hover:underline"
                >
                  <span>Join as Delivery Partner</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>

            <div className="mt-14 border-t border-stone-200 pt-10">
              <div className="mb-6">
                <h2 className="font-display text-2xl font-semibold text-[#1C1917]">
                  Sample Feedback
                </h2>
                <p className="text-xs text-stone-500">
                  Illustrative sample testimonials included for Milestone 1 UI demonstration.
                </p>
              </div>
              <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
                {SAMPLE_TESTIMONIALS.map((item) => (
                  <blockquote
                    key={item.name}
                    className="rounded-xl border border-stone-200 bg-[#FAF8F4] p-6"
                  >
                    <p className="text-sm leading-relaxed text-stone-700">“{item.quote}”</p>
                    <footer className="mt-4 border-t border-stone-200/70 pt-3">
                      <p className="text-sm font-semibold text-[#1C1917]">{item.name}</p>
                      <p className="text-xs text-stone-500">{item.role}</p>
                    </footer>
                  </blockquote>
                ))}
              </div>
            </div>
          </div>
        </section>
      </main>

      <Footer />
      <CartDrawer open={cartOpen} onClose={() => setCartOpen(false)} />
    </div>
  );
}
