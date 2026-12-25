import { useEffect, useState } from 'react';
import { Clock, Coffee, Flame, Plus, Sparkles, Star, UtensilsCrossed } from 'lucide-react';
import { resolveOptionalFoodImage } from '../imageAssets';
import { formatINR } from '../utils/currency';
import type { MenuItem } from '../types';

interface FoodCardProps {
  item: MenuItem;
  onAdd: (item: MenuItem) => void;
  disabled?: boolean;
  showRestaurant?: boolean;
  compact?: boolean;
}

const REGION_CARD_STYLES: Record<string, { bg: string; ink: string; border: string; note: string }> = {
  'North Indian': {
    bg: 'bg-[#FFF5E6]',
    ink: 'text-[#9A3412]',
    border: 'border-[#F5D0A9]',
    note: 'Tandoor & Handi',
  },
  'South Indian': {
    bg: 'bg-[#F0F7F1]',
    ink: 'text-[#166534]',
    border: 'border-[#C5DEC9]',
    note: 'Udupi & Coastal',
  },
  'East Indian': {
    bg: 'bg-[#FEF6E7]',
    ink: 'text-[#92400E]',
    border: 'border-[#F3D9A4]',
    note: 'Bengal & Odisha',
  },
  'West Indian': {
    bg: 'bg-[#FDF1EB]',
    ink: 'text-[#B45309]',
    border: 'border-[#F1CBB8]',
    note: 'Mumbai & Gujarat',
  },
  Korean: {
    bg: 'bg-[#FAF0F0]',
    ink: 'text-[#991B1B]',
    border: 'border-[#EBCACA]',
    note: 'Seoul Street Kitchen',
  },
  Japanese: {
    bg: 'bg-[#F4F5F7]',
    ink: 'text-[#334155]',
    border: 'border-[#D8DDE6]',
    note: 'Tokyo Craft',
  },
  Chinese: {
    bg: 'bg-[#FEF2F2]',
    ink: 'text-[#9A3412]',
    border: 'border-[#F5C6C6]',
    note: 'Wok Classics',
  },
  Italian: {
    bg: 'bg-[#F6F5F0]',
    ink: 'text-[#3F6212]',
    border: 'border-[#DDD9C7]',
    note: 'Trattoria Style',
  },
  Mexican: {
    bg: 'bg-[#FDF4EC]',
    ink: 'text-[#9A3412]',
    border: 'border-[#F2D1B3]',
    note: 'Fiesta Grill',
  },
};

const DEFAULT_REGION_STYLE = {
  bg: 'bg-[#F7F1E5]',
  ink: 'text-[#9A3412]',
  border: 'border-[#E7D8BF]',
  note: 'Regional Kitchen',
};

function DietMarker({ isVeg }: { isVeg: boolean }) {
  return (
    <span
      className={`inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-[3px] border ${
        isVeg ? 'border-[#166534]' : 'border-[#991B1B]'
      }`}
      title={isVeg ? 'Vegetarian' : 'Non-Vegetarian'}
      aria-label={isVeg ? 'Vegetarian' : 'Non-Vegetarian'}
    >
      <span
        className={`h-2 w-2 rounded-full ${isVeg ? 'bg-[#166534]' : 'bg-[#991B1B]'}`}
      />
    </span>
  );
}

function getSpiceLabel(spiceLevel?: string) {
  const normalized = (spiceLevel || '').trim().toLowerCase();
  if (normalized === 'spicy' || normalized === 'hot') {
    return { label: 'Spicy', color: 'text-[#B91C1C]' };
  }
  if (normalized === 'medium') {
    return { label: 'Medium', color: 'text-[#B45309]' };
  }
  return { label: 'Mild', color: 'text-stone-500' };
}

export function FoodCard({
  item,
  onAdd,
  disabled = false,
  showRestaurant = true,
  compact = false,
}: FoodCardProps) {
  const photo = resolveOptionalFoodImage(item.imageUrl);
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setImgError(false);
  }, [photo]);

  const regionStyle = REGION_CARD_STYLES[item.region] || DEFAULT_REGION_STYLE;
  const spice = getSpiceLabel(item.spiceLevel);
  const isBeverage = item.category.toLowerCase().includes('beverage');
  const isDessert = item.category.toLowerCase().includes('dessert');
  const FallbackIcon = isBeverage ? Coffee : isDessert ? Sparkles : UtensilsCrossed;
  const isAvailableNow = item.availability ? item.availability.isAvailableNow : item.isAvailable;
  const canAdd = !disabled && item.isAvailable && isAvailableNow;
  const availabilityLabel = item.availability
    ? item.availability.label
    : item.isAvailable
    ? 'Available now'
    : 'Currently unavailable';
  const availabilityTone = !item.isAvailable || !isAvailableNow
    ? item.availability?.state === 'AVAILABLE_FROM'
      ? 'text-[#B45309]'
      : 'text-stone-500'
    : item.availability?.state === 'AVAILABLE_UNTIL'
    ? 'text-[#B45309]'
    : 'text-[#166534]';

  return (
    <article className="group flex flex-col overflow-hidden rounded-xl border border-stone-200/90 bg-white transition-all duration-150 hover:-translate-y-0.5 hover:border-stone-300 hover:shadow-md">
      {photo && !imgError ? (
        <div className="aspect-[4/3] w-full overflow-hidden bg-[#F4EFE6]">
          <img
            src={photo}
            alt={`${item.name} — ${item.region}`}
            referrerPolicy="no-referrer"
            loading="lazy"
            decoding="async"
            onError={() => setImgError(true)}
            className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
          />
        </div>
      ) : (
        <div
          className={`flex aspect-[4/3] w-full flex-col items-center justify-center border-b px-6 text-center ${regionStyle.bg} ${regionStyle.border}`}
        >
          <FallbackIcon className={`h-8 w-8 ${regionStyle.ink} opacity-80`} strokeWidth={1.6} />
          <p className={`mt-3 font-display text-lg font-semibold leading-snug ${regionStyle.ink}`}>
            {item.name}
          </p>
          <p className="mt-1 text-xs font-medium text-stone-600">
            {item.region} · {isBeverage ? 'Freshly brewed' : isDessert ? 'Artisan sweet' : regionStyle.note}
          </p>
        </div>
      )}

      <div className={`flex flex-1 flex-col ${compact ? 'p-4' : 'p-5'}`}>
        <div className="flex items-center justify-between gap-2 text-xs text-stone-500">
          <div className="flex min-w-0 items-center gap-2">
            <DietMarker isVeg={item.isVeg} />
            <span className="truncate font-medium text-stone-600">
              {item.region}
              {item.isTrending ? ' · Trending' : ''}
            </span>
          </div>
          {item.restaurantRating ? (
            <span className="inline-flex shrink-0 items-center gap-1 font-medium text-[#1C1917] tabular-nums">
              <Star className="h-3.5 w-3.5 fill-[#D97706] text-[#D97706]" />
              {item.restaurantRating.toFixed(1)}
            </span>
          ) : null}
        </div>

        <div className="mt-2 flex items-start justify-between gap-3">
          <h3 className="text-base font-semibold leading-snug text-[#1C1917]">{item.name}</h3>
          <span className="shrink-0 font-mono text-sm font-semibold tabular-nums text-[#1C1917]">
            {formatINR(item.price)}
          </span>
        </div>

        {showRestaurant && item.restaurantName && (
          <p className="mt-0.5 text-xs font-medium text-[#C2410C]">{item.restaurantName}</p>
        )}

        <p className="mt-2 flex-1 text-xs leading-relaxed text-stone-600 line-clamp-2">
          {item.description}
        </p>

        {item.ingredients && (
          <p className="mt-1.5 text-[11px] text-stone-400 truncate" title={item.ingredients}>
            {item.ingredients}
          </p>
        )}

        <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-stone-500">
          {item.portionInfo && <span>{item.portionInfo}</span>}
          {!isBeverage && !isDessert && item.spiceLevel && (
            <>
              <span aria-hidden="true">·</span>
              <span className={`inline-flex items-center gap-0.5 font-medium ${spice.color}`}>
                <Flame className="h-3 w-3" />
                {spice.label}
              </span>
            </>
          )}
          <span aria-hidden="true">·</span>
          <span className="inline-flex items-center gap-0.5 tabular-nums">
            <Clock className="h-3 w-3" />
            {item.prepMinutes} min
          </span>
        </div>

        <div className="mt-4 flex flex-col gap-2 border-t border-stone-100 pt-3">
          {item.availability?.scheduleLabel && (
            <p className="truncate text-[11px] text-stone-400" title={item.availability.scheduleLabel}>
              {item.availability.scheduleLabel}
            </p>
          )}
          <div className="flex items-center justify-between gap-2">
            <span className={`text-xs font-medium leading-tight ${availabilityTone}`}>
              {availabilityLabel}
            </span>
            <button
              type="button"
              disabled={!canAdd}
              title={!canAdd ? item.availability?.reason || availabilityLabel : `Add ${item.name} to bag`}
              onClick={() => onAdd(item)}
              className="inline-flex items-center gap-1 rounded-lg bg-[#1C1917] px-3.5 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#C2410C] disabled:cursor-not-allowed disabled:bg-stone-200 disabled:text-stone-500 whitespace-nowrap shrink-0"
            >
              {canAdd ? (
                <>
                  <Plus className="h-3.5 w-3.5" />
                  <span>Add</span>
                </>
              ) : (
                <span>Unavailable</span>
              )}
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
