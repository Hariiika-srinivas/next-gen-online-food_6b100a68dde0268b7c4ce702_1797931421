const inrStandardFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 2,
});

const inrDecimalsFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatCurrency(amount: number): string {
  const num = Number.isFinite(Number(amount)) ? Number(amount) : 0;
  return inrStandardFormatter.format(num);
}

export function formatINR(amount: number, showDecimals = false): string {
  const num = Number.isFinite(Number(amount)) ? Number(amount) : 0;
  if (showDecimals) return inrDecimalsFormatter.format(num);
  return formatCurrency(num);
}

export const DELIVERY_FEE_INR = 39;
export const FREE_DELIVERY_THRESHOLD_INR = 399;
export const TAX_RATE = 0.05;
export const DELIVERY_PAYOUT_INR = 45;
