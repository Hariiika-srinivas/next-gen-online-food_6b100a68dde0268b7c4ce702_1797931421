import { apiClient } from './client';
import type { EntityId, MenuItem, Restaurant } from '../types';

export interface CatalogParams {
  search?: string;
  cuisineOrigin?: string;
  region?: string;
  category?: string;
  diet?: string;
  trending?: boolean | string;
  maxPrice?: number;
  sort?: string;
}

interface CacheEntry<T> {
  data: T;
  fetchedAt: number;
}

const CACHE_TTL_MS = 60_000;

const restaurantsCache = new Map<string, CacheEntry<Restaurant[]>>();
const menuItemsCache = new Map<string, CacheEntry<MenuItem[]>>();
const restaurantDetailCache = new Map<string, CacheEntry<Restaurant>>();

const inFlightRestaurants = new Map<string, Promise<Restaurant[]>>();
const inFlightMenuItems = new Map<string, Promise<MenuItem[]>>();
const inFlightRestaurantDetail = new Map<string, Promise<Restaurant>>();

export function normalizeCatalogParams(params: CatalogParams = {}): Record<string, string | number> {
  const normalized: Record<string, string | number> = {};

  const search = params.search?.trim();
  if (search) normalized.search = search;

  const origin = params.cuisineOrigin?.trim().toUpperCase();
  if (origin && origin !== 'ALL') normalized.cuisineOrigin = origin;

  const region = params.region?.trim();
  if (region && region.toLowerCase() !== 'all' && region.toLowerCase() !== 'all regions') {
    normalized.region = region;
  }

  const category = params.category?.trim();
  if (category && category.toLowerCase() !== 'all') {
    normalized.category = category;
  }

  const diet = params.diet?.trim().toLowerCase();
  if (diet && diet !== 'all') normalized.diet = diet;

  if (params.trending === true || params.trending === 'true' || params.trending === '1') {
    normalized.trending = 'true';
  }

  if (typeof params.maxPrice === 'number' && Number.isFinite(params.maxPrice) && params.maxPrice > 0) {
    normalized.maxPrice = params.maxPrice;
  }

  normalized.sort = params.sort?.trim() || 'popularity';
  return normalized;
}

function buildCacheKey(params: CatalogParams = {}): string {
  const normalized = normalizeCatalogParams(params);
  // Lowercase string values in the cache key so "Street Food" and "street food" share one entry
  const entries = Object.entries(normalized)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([k, v]) => [k, typeof v === 'string' ? v.toLowerCase() : v]);
  return JSON.stringify(entries);
}

function isFresh<T>(entry: CacheEntry<T> | undefined): entry is CacheEntry<T> {
  return Boolean(entry && Date.now() - entry.fetchedAt < CACHE_TTL_MS);
}

export function getCachedRestaurants(params: CatalogParams = {}): Restaurant[] | null {
  return restaurantsCache.get(buildCacheKey(params))?.data ?? null;
}

export function getCachedMenuItems(params: CatalogParams = {}): MenuItem[] | null {
  return menuItemsCache.get(buildCacheKey(params))?.data ?? null;
}

export function getCachedRestaurantDetail(id: EntityId): Restaurant | null {
  return restaurantDetailCache.get(String(id))?.data ?? null;
}

export function isRestaurantsCacheFresh(params: CatalogParams = {}): boolean {
  return isFresh(restaurantsCache.get(buildCacheKey(params)));
}

export function isMenuItemsCacheFresh(params: CatalogParams = {}): boolean {
  return isFresh(menuItemsCache.get(buildCacheKey(params)));
}

function deriveAndPrimeSubCaches(restaurants: Restaurant[], items: MenuItem[], fetchedAt: number) {
  // Exact match with backend filtering rules for Indian Kitchens and Street Food
  const indianRestaurants = restaurants.filter((r) => r.cuisineOrigin === 'INDIAN');
  const indianItems = items.filter((i) => i.cuisineOrigin === 'INDIAN');
  restaurantsCache.set(buildCacheKey({ cuisineOrigin: 'INDIAN', sort: 'popularity' }), {
    data: indianRestaurants,
    fetchedAt,
  });
  menuItemsCache.set(buildCacheKey({ cuisineOrigin: 'INDIAN', sort: 'popularity' }), {
    data: indianItems,
    fetchedAt,
  });

  const streetItems = items.filter(
    (i) =>
      i.category.toLowerCase().includes('street food') ||
      (i.tags || []).some((t) => t.toLowerCase().includes('street food'))
  );
  const streetRestIds = new Set(streetItems.map((i) => i.restaurantId));
  const streetRestaurants = restaurants.filter(
    (r) => streetRestIds.has(r.id) || r.cuisine.toLowerCase().includes('street food')
  );
  restaurantsCache.set(buildCacheKey({ category: 'Street Food', sort: 'popularity' }), {
    data: streetRestaurants,
    fetchedAt,
  });
  menuItemsCache.set(buildCacheKey({ category: 'Street Food', sort: 'popularity' }), {
    data: streetItems,
    fetchedAt,
  });
}

function maybePrimeFromFullCatalog() {
  const fullRest = restaurantsCache.get(buildCacheKey({ sort: 'popularity' }));
  const fullItems = menuItemsCache.get(buildCacheKey({ sort: 'popularity' }));
  if (fullRest && fullItems && fullRest.data.length > 0 && fullItems.data.length > 0) {
    deriveAndPrimeSubCaches(fullRest.data, fullItems.data, Math.min(fullRest.fetchedAt, fullItems.fetchedAt));
  }
}

export async function fetchRestaurantsCached(
  params: CatalogParams = {},
  options: { force?: boolean } = {}
): Promise<Restaurant[]> {
  const key = buildCacheKey(params);
  const existing = restaurantsCache.get(key);
  if (!options.force && isFresh(existing)) {
    return existing.data;
  }

  const pending = inFlightRestaurants.get(key);
  if (pending) return pending;

  const requestParams = normalizeCatalogParams(params);
  const promise = apiClient
    .get<{ restaurants: Restaurant[] }>('/customer/restaurants', { params: requestParams })
    .then(({ data }) => {
      if (!data || !Array.isArray(data.restaurants)) {
        throw new Error('Unexpected catalog response from /api/customer/restaurants.');
      }
      if (data.restaurants.length > 0) {
        const entry: CacheEntry<Restaurant[]> = { data: data.restaurants, fetchedAt: Date.now() };
        restaurantsCache.set(key, entry);
        if (Object.keys(requestParams).length === 1 && requestParams.sort === 'popularity') {
          maybePrimeFromFullCatalog();
        }
      } else {
        restaurantsCache.delete(key);
      }
      return data.restaurants;
    })
    .finally(() => {
      inFlightRestaurants.delete(key);
    });

  inFlightRestaurants.set(key, promise);
  return promise;
}

export async function fetchMenuItemsCached(
  params: CatalogParams = {},
  options: { force?: boolean } = {}
): Promise<MenuItem[]> {
  const key = buildCacheKey(params);
  const existing = menuItemsCache.get(key);
  if (!options.force && isFresh(existing)) {
    return existing.data;
  }

  const pending = inFlightMenuItems.get(key);
  if (pending) return pending;

  const requestParams = normalizeCatalogParams(params);
  const promise = apiClient
    .get<{ items: MenuItem[] }>('/customer/menu-items', { params: requestParams })
    .then(({ data }) => {
      if (!data || !Array.isArray(data.items)) {
        throw new Error('Unexpected menu response from /api/customer/menu-items.');
      }
      if (data.items.length > 0) {
        const entry: CacheEntry<MenuItem[]> = { data: data.items, fetchedAt: Date.now() };
        menuItemsCache.set(key, entry);
        if (Object.keys(requestParams).length === 1 && requestParams.sort === 'popularity') {
          maybePrimeFromFullCatalog();
        }
      } else {
        menuItemsCache.delete(key);
      }
      return data.items;
    })
    .finally(() => {
      inFlightMenuItems.delete(key);
    });

  inFlightMenuItems.set(key, promise);
  return promise;
}

export async function fetchRestaurantDetailCached(
  id: EntityId,
  options: { force?: boolean } = {}
): Promise<Restaurant> {
  const key = String(id);
  const existing = restaurantDetailCache.get(key);
  if (!options.force && isFresh(existing)) {
    return existing.data;
  }

  const pending = inFlightRestaurantDetail.get(key);
  if (pending) return pending;

  const promise = apiClient
    .get<{ restaurant: Restaurant }>(`/customer/restaurants/${encodeURIComponent(key)}`)
    .then(({ data }) => {
      if (!data || typeof data.restaurant !== 'object' || !data.restaurant) {
        throw new Error('Unexpected restaurant response from /api/customer/restaurants.');
      }
      restaurantDetailCache.set(key, { data: data.restaurant, fetchedAt: Date.now() });
      return data.restaurant;
    })
    .finally(() => {
      inFlightRestaurantDetail.delete(key);
    });

  inFlightRestaurantDetail.set(key, promise);
  return promise;
}

export function prefetchFullCatalog() {
  void fetchRestaurantsCached({ sort: 'popularity' }).catch(() => {});
  void fetchMenuItemsCached({ sort: 'popularity' }).catch(() => {});
}

export function prefetchCatalogView(params: CatalogParams) {
  void fetchRestaurantsCached(params).catch(() => {});
  void fetchMenuItemsCached(params).catch(() => {});
}

export function invalidateCatalogCache() {
  restaurantsCache.clear();
  menuItemsCache.clear();
  restaurantDetailCache.clear();
}
