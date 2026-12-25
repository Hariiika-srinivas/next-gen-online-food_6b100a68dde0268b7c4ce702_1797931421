import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import type { EntityId, MenuItem } from '../types';
import { DELIVERY_FEE_INR, FREE_DELIVERY_THRESHOLD_INR, TAX_RATE } from '../utils/currency';

export interface CartItem {
  item: MenuItem;
  quantity: number;
}

interface CartState {
  restaurantId: EntityId | null;
  restaurantName: string | null;
  items: CartItem[];
}

interface CartContextValue {
  restaurantId: EntityId | null;
  restaurantName: string | null;
  items: CartItem[];
  totalCount: number;
  subtotal: number;
  deliveryFee: number;
  tax: number;
  total: number;
  addItem: (
    item: MenuItem,
    restaurantName: string
  ) => { switchedRestaurant: boolean; blocked: boolean; reason?: string };
  updateQuantity: (menuItemId: EntityId, delta: number) => void;
  removeItem: (menuItemId: EntityId) => void;
  clearCart: () => void;
}

const STORAGE_KEY = 'nextgen_food_cart_v1';
const DELIVERY_FEE = DELIVERY_FEE_INR;
const FREE_THRESHOLD = FREE_DELIVERY_THRESHOLD_INR;

const EMPTY_CART: CartState = {
  restaurantId: null,
  restaurantName: null,
  items: [],
};

const CartContext = createContext<CartContextValue | null>(null);

function loadCart(): CartState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return EMPTY_CART;
    const parsed = JSON.parse(raw) as CartState;
    if (!Array.isArray(parsed.items)) return EMPTY_CART;
    return parsed;
  } catch {
    return EMPTY_CART;
  }
}

export function CartProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<CartState>(() => loadCart());

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Ignore storage quota errors
    }
  }, [state]);

  const addItem = useCallback((item: MenuItem, restaurantName: string) => {
    if (!item.isAvailable) {
      return {
        switchedRestaurant: false,
        blocked: true,
        reason: `${item.name} is currently sold out.`,
      };
    }
    if (item.availability && !item.availability.isAvailableNow) {
      return {
        switchedRestaurant: false,
        blocked: true,
        reason: `${item.name}: ${item.availability.label}${
          item.availability.reason ? ` (${item.availability.reason})` : ''
        }`,
      };
    }

    let switchedRestaurant = false;
    setState((prev) => {
      if (prev.restaurantId !== null && prev.restaurantId !== item.restaurantId && prev.items.length > 0) {
        switchedRestaurant = true;
        return {
          restaurantId: item.restaurantId,
          restaurantName,
          items: [{ item, quantity: 1 }],
        };
      }
      const existing = prev.items.find((entry) => entry.item.id === item.id);
      const nextItems = existing
        ? prev.items.map((entry) =>
            entry.item.id === item.id
              ? { ...entry, quantity: Math.min(25, entry.quantity + 1) }
              : entry
          )
        : [...prev.items, { item, quantity: 1 }];

      return {
        restaurantId: item.restaurantId,
        restaurantName,
        items: nextItems,
      };
    });
    return { switchedRestaurant, blocked: false };
  }, []);

  const updateQuantity = useCallback((menuItemId: EntityId, delta: number) => {
    setState((prev) => {
      const nextItems = prev.items
        .map((entry) =>
          entry.item.id === menuItemId
            ? { ...entry, quantity: Math.min(25, entry.quantity + delta) }
            : entry
        )
        .filter((entry) => entry.quantity > 0);
      if (nextItems.length === 0) return EMPTY_CART;
      return { ...prev, items: nextItems };
    });
  }, []);

  const removeItem = useCallback((menuItemId: EntityId) => {
    setState((prev) => {
      const nextItems = prev.items.filter((entry) => entry.item.id !== menuItemId);
      if (nextItems.length === 0) return EMPTY_CART;
      return { ...prev, items: nextItems };
    });
  }, []);

  const clearCart = useCallback(() => setState(EMPTY_CART), []);

  const totals = useMemo(() => {
    const subtotal = Number(
      state.items.reduce((sum, entry) => sum + Number(entry.item.price) * entry.quantity, 0).toFixed(2)
    );
    const totalCount = state.items.reduce((sum, entry) => sum + entry.quantity, 0);
    const deliveryFee = state.items.length === 0 ? 0 : subtotal >= FREE_THRESHOLD ? 0 : DELIVERY_FEE;
    const tax = Number((subtotal * TAX_RATE).toFixed(2));
    const total = Number((subtotal + deliveryFee + tax).toFixed(2));
    return { subtotal, totalCount, deliveryFee, tax, total };
  }, [state.items]);

  return (
    <CartContext.Provider
      value={{
        restaurantId: state.restaurantId,
        restaurantName: state.restaurantName,
        items: state.items,
        ...totals,
        addItem,
        updateQuantity,
        removeItem,
        clearCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error('useCart must be used within CartProvider');
  return ctx;
}
