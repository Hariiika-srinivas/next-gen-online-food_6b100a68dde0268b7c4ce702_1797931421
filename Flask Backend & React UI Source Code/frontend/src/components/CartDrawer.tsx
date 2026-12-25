import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { X, Plus, Minus, Trash2, CheckCircle2, AlertCircle, UtensilsCrossed } from 'lucide-react';
import { apiClient, extractErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { useToast } from '../context/ToastContext';
import { resolveOptionalFoodImage } from '../imageAssets';
import { FREE_DELIVERY_THRESHOLD_INR, formatINR } from '../utils/currency';
import type { ComputedAvailability, EntityId, OrderRecord } from '../types';

interface UnavailableCartEntry {
  menuItemId: EntityId;
  name: string;
  label?: string;
  reason?: string;
  availability?: ComputedAvailability;
}

interface CartDrawerProps {
  open: boolean;
  onClose: () => void;
  onOrderCreated?: (order: OrderRecord) => void;
}

function CartItemThumb({ imageUrl, name }: { imageUrl?: string | null; name: string }) {
  const thumb = resolveOptionalFoodImage(imageUrl);
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setImgError(false);
  }, [thumb]);

  if (!thumb || imgError) {
    return (
      <div className="flex h-16 w-20 shrink-0 items-center justify-center rounded-lg border border-[#F3D9A4] bg-[#FEF6E7] text-[#9A3412]">
        <UtensilsCrossed className="h-5 w-5 opacity-75" />
      </div>
    );
  }

  return (
    <img
      src={thumb}
      alt={name}
      referrerPolicy="no-referrer"
      onError={() => setImgError(true)}
      className="h-16 w-20 shrink-0 rounded-lg bg-[#F4EFE6] object-cover"
    />
  );
}

export function CartDrawer({ open, onClose, onOrderCreated }: CartDrawerProps) {
  const { user, isAuthenticated } = useAuth();
  const {
    restaurantId,
    restaurantName,
    items,
    subtotal,
    deliveryFee,
    tax,
    total,
    updateQuantity,
    removeItem,
    clearCart,
  } = useCart();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [deliveryAddress, setDeliveryAddress] = useState(user?.address || '');
  const [contactPhone, setContactPhone] = useState(user?.phone || '');
  const [notes, setNotes] = useState('');
  const [paymentMethod, setPaymentMethod] = useState<'COD' | 'DEMO_CARD'>('COD');
  const [submitting, setSubmitting] = useState(false);
  const [validating, setValidating] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [unavailableMap, setUnavailableMap] = useState<Record<string, UnavailableCartEntry>>({});
  const [error, setError] = useState<string | null>(null);
  const [confirmedOrder, setConfirmedOrder] = useState<OrderRecord | null>(null);

  const itemsKey = items.map((entry) => `${entry.item.id}:${entry.quantity}`).join(',');

  useEffect(() => {
    if (!open || !restaurantId || items.length === 0 || confirmedOrder) {
      setUnavailableMap({});
      setValidationError(null);
      return;
    }

    let cancelled = false;
    async function validate() {
      setValidating(true);
      setValidationError(null);
      try {
        const { data } = await apiClient.post<{
          valid: boolean;
          reason?: string;
          issues?: UnavailableCartEntry[];
        }>('/orders/validate-cart', {
          restaurantId,
          items: items.map(({ item, quantity }) => ({
            menuItemId: item.id,
            quantity,
          })),
        });
        if (cancelled) return;
        const flagged = data.issues || [];
        const map: Record<string, UnavailableCartEntry> = {};
        for (const entry of flagged) {
          map[String(entry.menuItemId)] = entry;
        }
        setUnavailableMap(map);
        if (!data.valid) {
          setValidationError(
            data.reason ||
              (flagged.length > 0
                ? 'One or more items in your bag are not available right now. Remove them to place your order.'
                : 'Your cart could not be validated for checkout.')
          );
        }
      } catch {
        // Keep soft client state; backend will still strictly enforce on POST /api/orders
      } finally {
        if (!cancelled) setValidating(false);
      }
    }

    void validate();
    return () => {
      cancelled = true;
    };
  }, [open, restaurantId, itemsKey, confirmedOrder]);

  if (!open) return null;

  const hasUnavailable = Object.keys(unavailableMap).length > 0 || Boolean(validationError);

  async function handleCheckout(event: FormEvent) {
    event.preventDefault();
    if (!isAuthenticated || !user) {
      onClose();
      navigate('/login', { state: { from: '/customer' } });
      return;
    }
    if (user.role !== 'CUSTOMER') {
      setError('Please sign in with a Customer account to place orders.');
      return;
    }
    if (!restaurantId || items.length === 0) return;
    if (hasUnavailable) {
      setError(validationError || 'Remove unavailable items from your bag before checking out.');
      return;
    }

    setError(null);
    setSubmitting(true);
    try {
      const { data } = await apiClient.post<{ order: OrderRecord }>('/orders', {
        restaurantId,
        deliveryAddress: (deliveryAddress || user.address).trim(),
        contactPhone: (contactPhone || user.phone).trim(),
        notes: notes.trim(),
        paymentMethod,
        items: items.map(({ item, quantity }) => ({
          menuItemId: item.id,
          quantity,
        })),
      });
      setConfirmedOrder(data.order);
      clearCart();
      setNotes('');
      showToast(`Order ${data.order.orderNumber} placed successfully`, 'success');
      if (onOrderCreated) onOrderCreated(data.order);
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not place your order.'));
    } finally {
      setSubmitting(false);
    }
  }

  function handleClose() {
    setConfirmedOrder(null);
    setError(null);
    onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/40 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label="Shopping bag and checkout"
      onClick={handleClose}
    >
      <div
        className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-stone-200 px-6 py-4">
          <div>
            <h2 className="font-display text-xl font-semibold text-[#1C1917]">
              {confirmedOrder ? 'Order Confirmed' : 'Your Bag'}
            </h2>
            {!confirmedOrder && restaurantName && (
              <p className="text-xs text-stone-500">From {restaurantName}</p>
            )}
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="flex h-9 w-9 items-center justify-center rounded-lg text-stone-500 transition-colors hover:bg-stone-100 hover:text-[#1C1917]"
            aria-label="Close bag"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5">
          {confirmedOrder ? (
            <div className="space-y-6">
              <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#166534]" />
                <div>
                  <p className="text-sm font-semibold text-[#1C1917]">
                    Order <span className="font-mono">{confirmedOrder.orderNumber}</span> placed
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-stone-600">
                    Your order is saved and routed to {confirmedOrder.restaurantName}. Track live progress from My Orders.
                  </p>
                </div>
              </div>

              <div className="space-y-2.5 border-t border-stone-200 pt-4 text-sm">
                <div className="flex justify-between text-stone-600">
                  <span>Status</span>
                  <span className="font-medium text-amber-800">{confirmedOrder.status}</span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>Payment</span>
                  <span className="font-medium text-[#1C1917]">
                    {confirmedOrder.paymentMethod === 'COD' ? 'Cash on Delivery' : 'Demo Checkout'}
                  </span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>Total</span>
                  <span className="font-mono font-semibold tabular-nums text-[#1C1917]">
                    {formatINR(confirmedOrder.total, true)}
                  </span>
                </div>
              </div>

              <div className="flex flex-col gap-2.5">
                <button
                  type="button"
                  onClick={() => {
                    const id = confirmedOrder.id;
                    handleClose();
                    navigate(`/orders/${id}`);
                  }}
                  className="w-full rounded-lg bg-[#C2410C] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#9A3412]"
                >
                  Track Order
                </button>
                <button
                  type="button"
                  onClick={handleClose}
                  className="w-full rounded-lg border border-stone-300 px-4 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-50"
                >
                  Continue Browsing
                </button>
              </div>
            </div>
          ) : items.length === 0 ? (
            <div className="flex h-64 flex-col items-center justify-center text-center">
              <p className="text-base font-medium text-[#1C1917]">Your bag is empty</p>
              <p className="mt-1.5 max-w-xs text-sm text-stone-500">
                Explore regional Indian kitchens and global favourites to start an order.
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              <p className="text-xs font-medium text-[#166534]">
                {subtotal >= FREE_DELIVERY_THRESHOLD_INR
                  ? 'Free delivery unlocked on this order.'
                  : `Add ${formatINR(FREE_DELIVERY_THRESHOLD_INR - subtotal)} more for free delivery (orders ${formatINR(FREE_DELIVERY_THRESHOLD_INR)}+).`}
              </p>

              {validationError && (
                <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-900">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309]" />
                  <span>{validationError}</span>
                </div>
              )}

              <ul className="divide-y divide-stone-200 border-y border-stone-200">
                {items.map(({ item, quantity }) => {
                  const issue = unavailableMap[String(item.id)];
                  return (
                    <li key={item.id} className="flex gap-3 py-4">
                      <CartItemThumb imageUrl={item.imageUrl} name={item.name} />
                      <div className="flex min-w-0 flex-1 flex-col justify-between">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-semibold text-[#1C1917]">{item.name}</p>
                            <p className="text-xs text-stone-500">
                              {item.region || item.category}
                            </p>
                            {issue && (
                              <p className="mt-1 text-[11px] font-medium text-red-700">
                                {issue.availability?.label || issue.label || 'Currently unavailable'}
                                {issue.availability?.reason || issue.reason
                                  ? ` · ${issue.availability?.reason || issue.reason}`
                                  : ''}
                              </p>
                            )}
                          </div>
                          <span className="shrink-0 font-mono text-sm font-medium tabular-nums text-[#1C1917]">
                            {formatINR(item.price * quantity)}
                          </span>
                        </div>
                        <div className="mt-2 flex items-center justify-between">
                          <div className="inline-flex items-center rounded-md border border-stone-200">
                            <button
                              type="button"
                              onClick={() => updateQuantity(item.id, -1)}
                              className="flex h-7 w-7 items-center justify-center text-stone-600 hover:bg-stone-100"
                              aria-label={`Decrease quantity of ${item.name}`}
                            >
                              <Minus className="h-3.5 w-3.5" />
                            </button>
                            <span className="w-7 text-center font-mono text-xs font-medium tabular-nums">
                              {quantity}
                            </span>
                            <button
                              type="button"
                              onClick={() => updateQuantity(item.id, 1)}
                              className="flex h-7 w-7 items-center justify-center text-stone-600 hover:bg-stone-100"
                              aria-label={`Increase quantity of ${item.name}`}
                            >
                              <Plus className="h-3.5 w-3.5" />
                            </button>
                          </div>
                          <button
                            type="button"
                            onClick={() => removeItem(item.id)}
                            className="flex h-7 w-7 items-center justify-center rounded-md text-stone-400 hover:bg-stone-100 hover:text-red-700"
                            aria-label={`Remove ${item.name}`}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ul>

              <div className="space-y-1.5 text-sm">
                <div className="flex justify-between text-stone-600">
                  <span>Subtotal</span>
                  <span className="font-mono tabular-nums">{formatINR(subtotal, true)}</span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>Delivery fee</span>
                  <span className="font-mono tabular-nums">
                    {deliveryFee === 0 ? 'Free' : formatINR(deliveryFee, true)}
                  </span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>GST / Tax (5%)</span>
                  <span className="font-mono tabular-nums">{formatINR(tax, true)}</span>
                </div>
                <div className="flex justify-between border-t border-stone-200 pt-2.5 text-base font-semibold text-[#1C1917]">
                  <span>Total</span>
                  <span className="font-mono tabular-nums">{formatINR(total, true)}</span>
                </div>
              </div>

              <form
                id="drawer-checkout-form"
                onSubmit={handleCheckout}
                className="space-y-3.5 border-t border-stone-200 pt-5"
              >
                <h3 className="text-sm font-semibold text-[#1C1917]">Delivery &amp; Demo Checkout</h3>

                {!isAuthenticated && (
                  <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                    Sign in as a Customer to submit your order. Your bag will be preserved.
                  </p>
                )}

                <div>
                  <label htmlFor="checkout-address" className="mb-1 block text-xs font-medium text-stone-700">
                    Delivery Address
                  </label>
                  <input
                    id="checkout-address"
                    type="text"
                    required={isAuthenticated}
                    value={deliveryAddress}
                    onChange={(e) => setDeliveryAddress(e.target.value)}
                    placeholder={user?.address || 'Flat, street, locality, city'}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm text-[#1C1917] placeholder:text-stone-400 focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
                  />
                </div>

                <div>
                  <label htmlFor="checkout-phone" className="mb-1 block text-xs font-medium text-stone-700">
                    Contact Phone
                  </label>
                  <input
                    id="checkout-phone"
                    type="tel"
                    required={isAuthenticated}
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    placeholder={user?.phone || '+91 98765 00000'}
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm text-[#1C1917] placeholder:text-stone-400 focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
                  />
                </div>

                <div>
                  <label htmlFor="checkout-notes" className="mb-1 block text-xs font-medium text-stone-700">
                    Delivery Notes (Optional)
                  </label>
                  <input
                    id="checkout-notes"
                    type="text"
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Extra chutney, less spicy, gate code"
                    className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm text-[#1C1917] placeholder:text-stone-400 focus:border-[#C2410C] focus:outline-none focus:ring-1 focus:ring-[#C2410C]"
                  />
                </div>

                <div>
                  <span className="mb-1.5 block text-xs font-medium text-stone-700">
                    Payment (No real payment collected)
                  </span>
                  <div className="grid grid-cols-2 gap-1 rounded-lg bg-stone-100 p-1">
                    {[
                      { value: 'COD' as const, label: 'Cash on Delivery' },
                      { value: 'DEMO_CARD' as const, label: 'Demo Checkout' },
                    ].map((opt) => (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => setPaymentMethod(opt.value)}
                        className={`rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors whitespace-nowrap ${
                          paymentMethod === opt.value
                            ? 'bg-white text-[#1C1917] shadow-xs'
                            : 'text-stone-600 hover:text-[#1C1917]'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                {error && (
                  <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
                    {error}
                  </p>
                )}
              </form>
            </div>
          )}
        </div>

        {!confirmedOrder && items.length > 0 && (
          <div className="border-t border-stone-200 bg-white px-6 py-4">
            <button
              type="submit"
              form="drawer-checkout-form"
              disabled={submitting || validating || (isAuthenticated && hasUnavailable)}
              className="w-full rounded-lg bg-[#C2410C] px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-[#9A3412] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {!isAuthenticated
                ? `Sign In to Checkout · ${formatINR(total, true)}`
                : validating
                ? 'Checking availability...'
                : hasUnavailable
                ? 'Remove Unavailable Items to Continue'
                : submitting
                ? 'Placing Order...'
                : `Place Order · ${formatINR(total, true)}`}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
