export type EntityId = string | number;

export type UserRole = 'CUSTOMER' | 'RESTAURANT' | 'DELIVERY_PARTNER';

export type CuisineOrigin = 'INDIAN' | 'INTERNATIONAL';

export type OrderStatus =
  | 'PLACED'
  | 'ACCEPTED'
  | 'PREPARING'
  | 'READY_FOR_PICKUP'
  | 'PICKED_UP'
  | 'DELIVERED'
  | 'REJECTED'
  | 'CANCELLED';

export interface User {
  id: EntityId;
  fullName: string;
  email: string;
  phone: string;
  address: string;
  role: UserRole;
  isDemo: boolean;
  createdAt: string | null;
}

import type {
  AvailabilityState,
  AvailabilityWindow,
  ComputedAvailability,
  DayCode,
} from './utils/availability';

export type { AvailabilityState, AvailabilityWindow, ComputedAvailability, DayCode };

export interface MenuItem {
  id: EntityId;
  restaurantId: EntityId;
  restaurantName: string | null;
  restaurantRating?: number | null;
  name: string;
  category: string;
  cuisine: string;
  cuisineOrigin: CuisineOrigin;
  region: string;
  spiceLevel: string;
  portionInfo: string;
  tags: string[];
  isTrending: boolean;
  description: string;
  ingredients?: string;
  price: number;
  imageUrl: string;
  isVeg: boolean;
  isAvailable: boolean;
  prepMinutes: number;
  availabilitySchedule?: AvailabilityWindow[];
  availability?: ComputedAvailability;
}

export interface Restaurant {
  id: EntityId;
  ownerId: EntityId;
  name: string;
  cuisine: string;
  cuisineOrigin: CuisineOrigin;
  region: string;
  countryOrState: string;
  description: string;
  address: string;
  phone: string;
  imageUrl: string;
  rating: number;
  deliveryTimeMins: number;
  isOpen: boolean;
  timezone?: string;
  openTime?: string;
  closeTime?: string;
  operatingDays?: DayCode[];
  createdAt: string | null;
  menuCount?: number;
  menuItems?: MenuItem[];
}

export interface CatalogStats {
  totalDishes: number;
  indianDishes: number;
  internationalDishes: number;
  indianPercentage: number;
  internationalPercentage: number;
  totalRestaurants: number;
  indianRestaurants: number;
  internationalRestaurants: number;
  regions: Array<{ region: string; count: number; origin: CuisineOrigin }>;
}

export interface OrderItem {
  id: EntityId;
  menuItemId: EntityId | null;
  name: string;
  imageUrl?: string | null;
  unitPrice: number;
  quantity: number;
  lineTotal: number;
}

export interface DeliveryInfo {
  id: EntityId;
  orderId: EntityId;
  partnerId: EntityId | null;
  partnerName: string | null;
  partnerPhone: string | null;
  status: 'ASSIGNED' | 'PICKED_UP' | 'DELIVERED';
  pickupAddress: string;
  dropoffAddress: string;
  assignedAt: string;
  pickedUpAt: string | null;
  deliveredAt: string | null;
}

export interface OrderRecord {
  id: EntityId;
  orderNumber: string;
  customerId: EntityId;
  customerName: string | null;
  restaurantId: EntityId;
  restaurantName: string | null;
  restaurantAddress: string | null;
  status: OrderStatus;
  paymentMethod: 'COD' | 'DEMO_CARD';
  deliveryAddress: string;
  contactPhone: string;
  notes: string;
  subtotal: number;
  deliveryFee: number;
  tax: number;
  total: number;
  items: OrderItem[];
  delivery: DeliveryInfo | null;
  createdAt: string;
  updatedAt: string;
}

export interface RestaurantStats {
  totalOrders: number;
  pendingOrders: number;
  acceptedOrders: number;
  completedOrders: number;
  rejectedOrders: number;
  totalRevenue: number;
  menuItemCount: number;
  statusBreakdown: Array<{ status: string; count: number }>;
}

export interface DeliveryStats {
  availableCount: number;
  activeDeliveries: number;
  completedDeliveries: number;
  estimatedEarnings: number;
  breakdown: Array<{ status: string; count: number }>;
}

export interface DeliveryAssignment extends DeliveryInfo {
  order: OrderRecord;
}

export interface CatalogValidationReport {
  isClean: boolean;
  totalDishes: number;
  indianDishes: number;
  internationalDishes: number;
  indianPercentage: number;
  internationalPercentage: number;
  uniqueImageReferences: number;
  uniqueImageHashes: number;
  photoBackedDishes: number;
  illustratedDishes: number;
  uniqueDescriptions: number;
  duplicateImageReferences: Array<{ imageUrl: string; items: string[] }>;
  duplicateImageHashes: Array<{ sha256: string; items: string[] }>;
  missingImages: string[];
  placeholderImages: Array<{ name: string; imageUrl: string }>;
  suspectedMismatches: Array<{ name: string; region: string; imageUrl: string; reason: string }>;
  repeatedDescriptions: Array<{ description: string; items: string[] }>;
  duplicateNames: Array<{ name: string; count: number }>;
}

export interface NotificationRecord {
  id: EntityId;
  notificationId: string;
  orderId: EntityId;
  orderNumber: string;
  eventType: string;
  recipientRole: UserRole;
  recipientId: EntityId | null;
  subject: string;
  message: string;
  channel: 'AWS_SNS' | 'LOCAL_MOCK' | string;
  simulated: boolean;
  deliveryStatus: string;
  messageId: string;
  createdAt: string;
}
