import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, MapPin, ShoppingBag } from 'lucide-react';
import { prefetchCatalogView, prefetchFullCatalog } from '../../api/catalogCache';
import { useAuth } from '../../context/AuthContext';
import { useCart } from '../../context/CartContext';

interface NavbarProps {
  onOpenCart?: () => void;
  location?: string;
  onLocationChange?: (location: string) => void;
}

const LOCATIONS = [
  'Hyderabad · Jubilee Hills',
  'Bengaluru · Indiranagar',
  'Mumbai · Bandra West',
  'Delhi · Connaught Place',
  'Kolkata · Park Street',
  'Chennai · T. Nagar',
];

const LOCATION_KEY = 'nextgen_food_location_v1';

export function getSavedLocation(): string {
  try {
    return window.localStorage.getItem(LOCATION_KEY) || LOCATIONS[0];
  } catch {
    return LOCATIONS[0];
  }
}

export function saveLocation(value: string) {
  try {
    window.localStorage.setItem(LOCATION_KEY, value);
  } catch {
    // ignore storage errors
  }
}

export function Navbar({ onOpenCart, location, onLocationChange }: NavbarProps) {
  const { isAuthenticated, user, logout, homePathForRole } = useAuth();
  const { totalCount } = useCart();
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  const [localLoc, setLocalLoc] = useState<string>(() => getSavedLocation());

  const params = new URLSearchParams(search);
  const isDiscoverActive = pathname === '/';
  const isStreetFoodActive =
    pathname === '/customer' && (params.get('category') || '').toLowerCase() === 'street food';
  const isIndianActive =
    pathname === '/customer' &&
    !isStreetFoodActive &&
    (params.get('cuisineOrigin') || '').toUpperCase() === 'INDIAN';

  const activeLocation = location ?? localLoc;

  function handleLocationSelect(nextLoc: string) {
    setLocalLoc(nextLoc);
    saveLocation(nextLoc);
    onLocationChange?.(nextLoc);
  }

  async function handleLogout() {
    await logout();
    navigate('/');
  }

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200/90 bg-[#FAF8F4]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-6">
        <div className="flex min-w-0 items-center gap-5">
          <Link
            to="/"
            className="font-display text-xl font-bold tracking-tight text-[#1C1917] whitespace-nowrap shrink-0"
          >
            SpiceRoute
          </Link>

          <label className="hidden items-center gap-1.5 border-l border-stone-300 pl-4 text-xs text-stone-600 lg:inline-flex">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-[#C2410C]" />
            <select
              value={activeLocation}
              onChange={(e) => handleLocationSelect(e.target.value)}
              aria-label="Select delivery location"
              className="max-w-[185px] cursor-pointer truncate bg-transparent text-xs font-medium text-[#1C1917] focus:outline-none"
            >
              {LOCATIONS.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </label>
        </div>

        <nav
          className="hidden items-center gap-7 text-sm font-medium text-stone-600 md:flex"
          aria-label="Main"
        >
          <Link
            to="/"
            onMouseEnter={() => prefetchFullCatalog()}
            onFocus={() => prefetchFullCatalog()}
            className={`transition-colors whitespace-nowrap shrink-0 ${
              isDiscoverActive ? 'font-semibold text-[#C2410C]' : 'hover:text-[#1C1917]'
            }`}
          >
            Discover
          </Link>
          <Link
            to="/customer?cuisineOrigin=INDIAN"
            onMouseEnter={() => prefetchCatalogView({ cuisineOrigin: 'INDIAN', sort: 'popularity' })}
            onFocus={() => prefetchCatalogView({ cuisineOrigin: 'INDIAN', sort: 'popularity' })}
            className={`transition-colors whitespace-nowrap shrink-0 ${
              isIndianActive ? 'font-semibold text-[#C2410C]' : 'hover:text-[#1C1917]'
            }`}
          >
            Indian Kitchens
          </Link>
          <Link
            to="/customer?category=Street%20Food"
            onMouseEnter={() => prefetchCatalogView({ category: 'Street Food', sort: 'popularity' })}
            onFocus={() => prefetchCatalogView({ category: 'Street Food', sort: 'popularity' })}
            className={`transition-colors whitespace-nowrap shrink-0 ${
              isStreetFoodActive ? 'font-semibold text-[#C2410C]' : 'hover:text-[#1C1917]'
            }`}
          >
            Street Food
          </Link>
          {isAuthenticated && user && (
            <Link
              to={homePathForRole(user.role)}
              className="transition-colors hover:text-[#1C1917] whitespace-nowrap shrink-0"
            >
              Dashboard
            </Link>
          )}
        </nav>

        <div className="flex items-center gap-3 shrink-0">
          {onOpenCart && (!user || user.role === 'CUSTOMER') && (
            <button
              type="button"
              onClick={onOpenCart}
              className="inline-flex items-center gap-2 rounded-lg border border-stone-300 bg-white px-3.5 py-2 text-xs font-semibold text-[#1C1917] transition-colors hover:border-[#C2410C] hover:text-[#C2410C] whitespace-nowrap shrink-0"
            >
              <ShoppingBag className="h-3.5 w-3.5" />
              <span className="tabular-nums">Bag ({totalCount})</span>
            </button>
          )}

          {isAuthenticated && user ? (
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#1C1917] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#C2410C] whitespace-nowrap shrink-0"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign Out</span>
            </button>
          ) : (
            <Link
              to="/login"
              className="rounded-lg bg-[#C2410C] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#9A3412] whitespace-nowrap shrink-0"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
