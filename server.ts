import express from 'express';
import type { Request, Response, NextFunction } from 'express';
import fs from 'node:fs/promises';
import fsSync from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash, createHmac, randomBytes, randomUUID, scryptSync, timingSafeEqual } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { z } from 'zod';
import { createServer as createViteServer } from 'vite';
import { MENU_SEED_DATA, OWNER_DIRECTORY, RESTAURANT_SEED_DATA, defaultScheduleForItem } from './seedCatalog.ts';
import {
  evaluateDishAvailability,
  isValidTimeHHMM,
  parseAvailabilitySchedule,
  parseDays,
} from './Flask Backend & React UI Source Code/frontend/src/utils/availability.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

type UserRole = 'CUSTOMER' | 'RESTAURANT' | 'DELIVERY_PARTNER';
type OrderStatus =
  | 'PLACED'
  | 'ACCEPTED'
  | 'PREPARING'
  | 'READY_FOR_PICKUP'
  | 'PICKED_UP'
  | 'DELIVERED'
  | 'REJECTED'
  | 'CANCELLED';

const DELIVERY_FEE = 39;
const FREE_DELIVERY_THRESHOLD = 399;
const TAX_RATE = 0.05;
const DELIVERY_PAYOUT = 45;

const RESTAURANT_TRANSITIONS: Record<string, string[]> = {
  PLACED: ['ACCEPTED', 'REJECTED'],
  ACCEPTED: ['PREPARING', 'READY_FOR_PICKUP'],
  PREPARING: ['READY_FOR_PICKUP'],
};

const JWT_SECRET = (process.env.JWT_SECRET_KEY || '').trim() || randomBytes(32).toString('hex');
const SEED_DEMO = ['true', '1', 'yes'].includes(
  (process.env.SEED_DEMO_DATA || 'true').trim().toLowerCase()
);
const DEMO_PASSWORD = (process.env.DEMO_USER_PASSWORD || '').trim() || 'DemoPass@2026';

const SOURCE_ROOT = path.resolve(__dirname, 'Flask Backend & React UI Source Code');
const BACKEND_ROOT = path.join(SOURCE_ROOT, 'backend');
const FRONTEND_ROOT = path.join(SOURCE_ROOT, 'frontend');
const DB_DIR = path.join(BACKEND_ROOT, 'instance');
fsSync.mkdirSync(DB_DIR, { recursive: true });
const DB_PATH = path.join(DB_DIR, 'preview_nextgen_food.db');
const db = new DatabaseSync(DB_PATH);
db.exec('PRAGMA foreign_keys = ON;');

db.exec(`
  CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS revoked_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jti TEXT UNIQUE NOT NULL,
    revoked_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS restaurants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT UNIQUE NOT NULL,
    cuisine TEXT NOT NULL,
    cuisine_origin TEXT NOT NULL DEFAULT 'INDIAN',
    region TEXT NOT NULL DEFAULT 'North Indian',
    country_or_state TEXT NOT NULL DEFAULT 'India',
    description TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    image_url TEXT NOT NULL DEFAULT '',
    rating REAL NOT NULL DEFAULT 4.6,
    delivery_time_mins INTEGER NOT NULL DEFAULT 30,
    is_open INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS menu_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    cuisine TEXT NOT NULL DEFAULT 'Indian',
    cuisine_origin TEXT NOT NULL DEFAULT 'INDIAN',
    region TEXT NOT NULL DEFAULT 'North Indian',
    spice_level TEXT NOT NULL DEFAULT 'Medium',
    portion_info TEXT NOT NULL DEFAULT 'Serves 1',
    tags TEXT NOT NULL DEFAULT '',
    is_trending INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL DEFAULT '',
    ingredients TEXT NOT NULL DEFAULT '',
    price REAL NOT NULL,
    image_url TEXT NOT NULL DEFAULT '',
    is_veg INTEGER NOT NULL DEFAULT 0,
    is_available INTEGER NOT NULL DEFAULT 1,
    prep_minutes INTEGER NOT NULL DEFAULT 20,
    created_at TEXT NOT NULL,
    UNIQUE(restaurant_id, name)
  );

  CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT UNIQUE NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES users(id),
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
    status TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    delivery_address TEXT NOT NULL,
    contact_phone TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    subtotal REAL NOT NULL,
    delivery_fee REAL NOT NULL,
    tax REAL NOT NULL,
    total REAL NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    menu_item_id INTEGER REFERENCES menu_items(id) ON DELETE SET NULL,
    item_name TEXT NOT NULL,
    unit_price REAL NOT NULL,
    quantity INTEGER NOT NULL,
    line_total REAL NOT NULL
  );

  CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER UNIQUE NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    partner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status TEXT NOT NULL,
    pickup_address TEXT NOT NULL,
    dropoff_address TEXT NOT NULL,
    assigned_at TEXT NOT NULL,
    picked_up_at TEXT,
    delivered_at TEXT
  );

  CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    notification_id TEXT UNIQUE NOT NULL,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    order_number TEXT NOT NULL,
    event_type TEXT NOT NULL,
    recipient_role TEXT NOT NULL,
    recipient_id INTEGER,
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    channel TEXT NOT NULL DEFAULT 'LOCAL_MOCK',
    simulated INTEGER NOT NULL DEFAULT 1,
    delivery_status TEXT NOT NULL DEFAULT 'RECORDED_LOCALLY',
    message_id TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
  );
`);

function ensureColumn(table: string, column: string, definition: string) {
  const cols = db.prepare(`PRAGMA table_info(${table})`).all() as Array<{ name: string }>;
  if (!cols.some((c) => c.name === column)) {
    db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${definition}`);
  }
}

ensureColumn('restaurants', 'cuisine_origin', "TEXT NOT NULL DEFAULT 'INDIAN'");
ensureColumn('restaurants', 'region', "TEXT NOT NULL DEFAULT 'North Indian'");
ensureColumn('restaurants', 'country_or_state', "TEXT NOT NULL DEFAULT 'India'");
ensureColumn('restaurants', 'timezone', "TEXT NOT NULL DEFAULT 'Asia/Kolkata'");
ensureColumn('restaurants', 'open_time', "TEXT NOT NULL DEFAULT '07:00'");
ensureColumn('restaurants', 'close_time', "TEXT NOT NULL DEFAULT '23:00'");
ensureColumn('restaurants', 'operating_days', "TEXT NOT NULL DEFAULT 'mon,tue,wed,thu,fri,sat,sun'");
ensureColumn('menu_items', 'cuisine', "TEXT NOT NULL DEFAULT 'Indian'");
ensureColumn('menu_items', 'cuisine_origin', "TEXT NOT NULL DEFAULT 'INDIAN'");
ensureColumn('menu_items', 'region', "TEXT NOT NULL DEFAULT 'North Indian'");
ensureColumn('menu_items', 'spice_level', "TEXT NOT NULL DEFAULT 'Medium'");
ensureColumn('menu_items', 'portion_info', "TEXT NOT NULL DEFAULT 'Serves 1'");
ensureColumn('menu_items', 'tags', "TEXT NOT NULL DEFAULT ''");
ensureColumn('menu_items', 'is_trending', 'INTEGER NOT NULL DEFAULT 0');
ensureColumn('menu_items', 'ingredients', "TEXT NOT NULL DEFAULT ''");
ensureColumn('menu_items', 'availability_schedule', "TEXT NOT NULL DEFAULT ''");

function hashPassword(password: string): string {
  const salt = randomBytes(16).toString('hex');
  const hash = scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${hash}`;
}

function verifyPassword(password: string, stored: string): boolean {
  const [salt, keyHex] = stored.split(':');
  if (!salt || !keyHex) return false;
  const derived = scryptSync(password, salt, 64);
  const key = Buffer.from(keyHex, 'hex');
  if (derived.length !== key.length) return false;
  return timingSafeEqual(derived, key);
}

function base64Url(input: Buffer | string): string {
  return Buffer.from(input)
    .toString('base64')
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replaceAll('=', '');
}

function signJwt(payload: { sub: number; role: UserRole; email: string }): string {
  const header = base64Url(JSON.stringify({ alg: 'HS256', typ: 'JWT' }));
  const now = Math.floor(Date.now() / 1000);
  const body = base64Url(
    JSON.stringify({
      sub: String(payload.sub),
      role: payload.role,
      email: payload.email,
      jti: randomUUID(),
      iat: now,
      exp: now + 60 * 60 * 12,
    })
  );
  const sig = createHmac('sha256', JWT_SECRET).update(`${header}.${body}`).digest();
  return `${header}.${body}.${base64Url(sig)}`;
}

function verifyJwt(token: string): { sub: string; role: UserRole; email: string; jti: string } | null {
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  const [header, body, sig] = parts;
  const expected = base64Url(
    createHmac('sha256', JWT_SECRET).update(`${header}.${body}`).digest()
  );
  const a = Buffer.from(sig);
  const b = Buffer.from(expected);
  if (a.length !== b.length || !timingSafeEqual(a, b)) return null;

  try {
    const parsed = JSON.parse(Buffer.from(body, 'base64url').toString('utf-8')) as {
      sub: string;
      role: UserRole;
      email: string;
      jti: string;
      exp: number;
    };
    if (!parsed.exp || parsed.exp < Math.floor(Date.now() / 1000)) return null;
    const revoked = db.prepare('SELECT id FROM revoked_tokens WHERE jti = ?').get(parsed.jti);
    if (revoked) return null;
    return parsed;
  } catch {
    return null;
  }
}

interface SqlRow {
  [key: string]: unknown;
}

function mapUser(row: SqlRow) {
  return {
    id: Number(row.id),
    fullName: String(row.full_name),
    email: String(row.email),
    phone: String(row.phone || ''),
    address: String(row.address || ''),
    role: String(row.role) as UserRole,
    isDemo: Boolean(row.is_demo),
    createdAt: String(row.created_at),
  };
}

function mapMenuItem(row: SqlRow) {
  const rawTags = String(row.tags || '');
  const scheduleWindows = parseAvailabilitySchedule(
    row.availability_schedule ? String(row.availability_schedule) : ''
  );
  let restIsOpen = row.restaurant_is_open !== undefined ? Boolean(row.restaurant_is_open) : undefined;
  let restTimezone = row.restaurant_timezone !== undefined ? String(row.restaurant_timezone || 'Asia/Kolkata') : undefined;
  let restOpenTime = row.restaurant_open_time !== undefined ? String(row.restaurant_open_time || '07:00') : undefined;
  let restCloseTime = row.restaurant_close_time !== undefined ? String(row.restaurant_close_time || '23:00') : undefined;
  let restOperatingDays = row.restaurant_operating_days !== undefined ? String(row.restaurant_operating_days || '') : undefined;

  if (restIsOpen === undefined || restTimezone === undefined) {
    const restRow = db
      .prepare('SELECT is_open, timezone, open_time, close_time, operating_days FROM restaurants WHERE id = ?')
      .get(Number(row.restaurant_id)) as SqlRow | undefined;
    if (restRow) {
      restIsOpen = Boolean(restRow.is_open);
      restTimezone = String(restRow.timezone || 'Asia/Kolkata');
      restOpenTime = String(restRow.open_time || '07:00');
      restCloseTime = String(restRow.close_time || '23:00');
      restOperatingDays = String(restRow.operating_days || 'mon,tue,wed,thu,fri,sat,sun');
    } else {
      restIsOpen = true;
      restTimezone = 'Asia/Kolkata';
      restOpenTime = '07:00';
      restCloseTime = '23:00';
      restOperatingDays = 'mon,tue,wed,thu,fri,sat,sun';
    }
  }

  const availability = evaluateDishAvailability(
    {
      isAvailable: Boolean(row.is_available),
      availabilitySchedule: scheduleWindows,
    },
    {
      isOpen: restIsOpen,
      timezone: restTimezone,
      openTime: restOpenTime,
      closeTime: restCloseTime,
      operatingDays: restOperatingDays,
    }
  );

  return {
    id: Number(row.id),
    restaurantId: Number(row.restaurant_id),
    restaurantName: row.restaurant_name ? String(row.restaurant_name) : null,
    restaurantRating: row.restaurant_rating !== undefined && row.restaurant_rating !== null
      ? Number(Number(row.restaurant_rating).toFixed(1))
      : null,
    name: String(row.name),
    category: String(row.category),
    cuisine: String(row.cuisine || 'Indian'),
    cuisineOrigin: String(row.cuisine_origin || 'INDIAN').toUpperCase() === 'INTERNATIONAL'
      ? 'INTERNATIONAL'
      : 'INDIAN',
    region: String(row.region || 'North Indian'),
    spiceLevel: String(row.spice_level || 'Medium'),
    portionInfo: String(row.portion_info || 'Serves 1'),
    tags: rawTags
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean),
    isTrending: Boolean(row.is_trending),
    description: String(row.description || ''),
    ingredients: String(row.ingredients || ''),
    price: Number(Number(row.price).toFixed(2)),
    imageUrl: String(row.image_url || ''),
    isVeg: Boolean(row.is_veg),
    isAvailable: Boolean(row.is_available),
    availabilitySchedule: scheduleWindows,
    availability,
    prepMinutes: Number(row.prep_minutes),
  };
}

function mapRestaurant(row: SqlRow, includeMenu = false) {
  const countRow = db
    .prepare('SELECT COUNT(*) AS cnt FROM menu_items WHERE restaurant_id = ?')
    .get(Number(row.id)) as { cnt: number };
  const result: Record<string, unknown> = {
    id: Number(row.id),
    ownerId: Number(row.owner_id),
    name: String(row.name),
    cuisine: String(row.cuisine),
    cuisineOrigin: String(row.cuisine_origin || 'INDIAN').toUpperCase() === 'INTERNATIONAL'
      ? 'INTERNATIONAL'
      : 'INDIAN',
    region: String(row.region || row.cuisine || 'North Indian'),
    countryOrState: String(row.country_or_state || 'India'),
    description: String(row.description || ''),
    address: String(row.address),
    phone: String(row.phone || ''),
    imageUrl: String(row.image_url || ''),
    rating: Number(Number(row.rating).toFixed(1)),
    deliveryTimeMins: Number(row.delivery_time_mins),
    isOpen: Boolean(row.is_open),
    timezone: String(row.timezone || 'Asia/Kolkata'),
    openTime: String(row.open_time || '07:00'),
    closeTime: String(row.close_time || '23:00'),
    operatingDays: parseDays(String(row.operating_days || 'mon,tue,wed,thu,fri,sat,sun')),
    createdAt: String(row.created_at),
    menuCount: Number(countRow?.cnt || 0),
  };
  if (includeMenu) {
    const items = db
      .prepare(
        `SELECT m.*, r.name AS restaurant_name, r.rating AS restaurant_rating,
                r.is_open AS restaurant_is_open, r.timezone AS restaurant_timezone,
                r.open_time AS restaurant_open_time, r.close_time AS restaurant_close_time,
                r.operating_days AS restaurant_operating_days
         FROM menu_items m
         JOIN restaurants r ON r.id = m.restaurant_id
         WHERE m.restaurant_id = ?
         ORDER BY m.is_trending DESC, m.category ASC, m.name ASC`
      )
      .all(Number(row.id)) as SqlRow[];
    result.menuItems = items.map(mapMenuItem);
  }
  return result;
}

function mapDelivery(row: SqlRow) {
  return {
    id: Number(row.id),
    orderId: Number(row.order_id),
    partnerId: row.partner_id ? Number(row.partner_id) : null,
    partnerName: row.partner_name ? String(row.partner_name) : null,
    partnerPhone: row.partner_phone ? String(row.partner_phone) : null,
    status: String(row.status),
    pickupAddress: String(row.pickup_address),
    dropoffAddress: String(row.dropoff_address),
    assignedAt: String(row.assigned_at),
    pickedUpAt: row.picked_up_at ? String(row.picked_up_at) : null,
    deliveredAt: row.delivered_at ? String(row.delivered_at) : null,
  };
}

function mapOrder(row: SqlRow) {
  const id = Number(row.id);
  const items = db
    .prepare(
      `SELECT oi.*, m.image_url AS menu_image_url
       FROM order_items oi
       LEFT JOIN menu_items m ON m.id = oi.menu_item_id
       WHERE oi.order_id = ?
       ORDER BY oi.id ASC`
    )
    .all(id) as SqlRow[];
  const deliveryRow = db
    .prepare(
      `SELECT d.*, u.full_name AS partner_name, u.phone AS partner_phone
       FROM deliveries d LEFT JOIN users u ON u.id = d.partner_id
       WHERE d.order_id = ?`
    )
    .get(id) as SqlRow | undefined;

  return {
    id,
    orderNumber: String(row.order_number),
    customerId: Number(row.customer_id),
    customerName: row.customer_name ? String(row.customer_name) : null,
    restaurantId: Number(row.restaurant_id),
    restaurantName: row.restaurant_name ? String(row.restaurant_name) : null,
    restaurantAddress: row.restaurant_address ? String(row.restaurant_address) : null,
    status: String(row.status) as OrderStatus,
    paymentMethod: String(row.payment_method),
    deliveryAddress: String(row.delivery_address),
    contactPhone: String(row.contact_phone),
    notes: String(row.notes || ''),
    subtotal: Number(Number(row.subtotal).toFixed(2)),
    deliveryFee: Number(Number(row.delivery_fee).toFixed(2)),
    tax: Number(Number(row.tax).toFixed(2)),
    total: Number(Number(row.total).toFixed(2)),
    items: items.map((item) => ({
      id: Number(item.id),
      menuItemId: item.menu_item_id ? Number(item.menu_item_id) : null,
      name: String(item.item_name),
      unitPrice: Number(Number(item.unit_price).toFixed(2)),
      quantity: Number(item.quantity),
      lineTotal: Number(Number(item.line_total).toFixed(2)),
      imageUrl: item.menu_image_url ? String(item.menu_image_url) : null,
    })),
    delivery: deliveryRow ? mapDelivery(deliveryRow) : null,
    createdAt: String(row.created_at),
    updatedAt: String(row.updated_at),
  };
}

function getOrderWithJoins(orderId: number) {
  return db
    .prepare(
      `SELECT o.*, u.full_name AS customer_name, r.name AS restaurant_name, r.address AS restaurant_address
       FROM orders o
       JOIN users u ON u.id = o.customer_id
       JOIN restaurants r ON r.id = o.restaurant_id
       WHERE o.id = ?`
    )
    .get(orderId) as SqlRow | undefined;
}

function mapNotification(row: SqlRow) {
  return {
    id: Number(row.id),
    notificationId: String(row.notification_id),
    orderId: Number(row.order_id),
    orderNumber: String(row.order_number),
    eventType: String(row.event_type),
    recipientRole: String(row.recipient_role),
    recipientId: row.recipient_id !== null && row.recipient_id !== undefined ? Number(row.recipient_id) : null,
    subject: String(row.subject),
    message: String(row.message),
    channel: String(row.channel || 'LOCAL_MOCK'),
    simulated: Boolean(row.simulated),
    deliveryStatus: String(row.delivery_status || 'RECORDED_LOCALLY'),
    messageId: String(row.message_id || ''),
    createdAt: String(row.created_at),
  };
}

function recordLifecycleNotifications(event: string, order: ReturnType<typeof mapOrder>) {
  const evt = event.toUpperCase();
  const orderNum = order.orderNumber;
  const restName = order.restaurantName || 'the restaurant';
  const restAddr = order.restaurantAddress || '';
  const dropAddr = order.deliveryAddress || '';
  const total = order.total.toFixed(2);
  const partnerName = order.delivery?.partnerName || 'A delivery partner';
  const partnerId = order.delivery?.partnerId ?? null;

  const entries: Array<{
    eventType: string;
    recipientRole: UserRole;
    recipientId: number | null;
    subject: string;
    message: string;
  }> = [];

  if (evt === 'PLACED') {
    entries.push(
      {
        eventType: 'ORDER_PLACED',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Confirmed`,
        message: `Your order ${orderNum} (Rs. ${total}) has been placed with ${restName} and is awaiting confirmation.`,
      },
      {
        eventType: 'RESTAURANT_NEW_ORDER',
        recipientRole: 'RESTAURANT',
        recipientId: order.restaurantId,
        subject: `New Order ${orderNum} Action Required`,
        message: `Incoming order ${orderNum} totaling Rs. ${total}. Please accept or reject in your kitchen dashboard.`,
      }
    );
  } else if (evt === 'ACCEPTED') {
    entries.push(
      {
        eventType: 'ORDER_ACCEPTED',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Accepted`,
        message: `${restName} accepted your order ${orderNum}. Kitchen preparation will begin shortly.`,
      },
      {
        eventType: 'RESTAURANT_PREPARATION_UPDATE',
        recipientRole: 'RESTAURANT',
        recipientId: order.restaurantId,
        subject: `Order ${orderNum} Accepted`,
        message: `Order ${orderNum} moved to ACCEPTED. Mark PREPARING when cooking starts.`,
      }
    );
  } else if (evt === 'REJECTED') {
    entries.push({
      eventType: 'ORDER_REJECTED',
      recipientRole: 'CUSTOMER',
      recipientId: order.customerId,
      subject: `Order ${orderNum} Rejected`,
      message: `${restName} was unable to accept order ${orderNum}. No charge has been processed.`,
    });
  } else if (evt === 'CANCELLED') {
    entries.push(
      {
        eventType: 'ORDER_CANCELLED',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Cancelled`,
        message: `Your order ${orderNum} with ${restName} has been cancelled.`,
      },
      {
        eventType: 'RESTAURANT_ORDER_CANCELLED',
        recipientRole: 'RESTAURANT',
        recipientId: order.restaurantId,
        subject: `Customer Cancelled ${orderNum}`,
        message: `Order ${orderNum} was cancelled by the customer before kitchen dispatch.`,
      }
    );
  } else if (evt === 'PREPARING') {
    entries.push(
      {
        eventType: 'ORDER_PREPARING',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Preparing Order ${orderNum}`,
        message: `${restName} has started freshly preparing your order ${orderNum}.`,
      },
      {
        eventType: 'RESTAURANT_PREPARATION_UPDATE',
        recipientRole: 'RESTAURANT',
        recipientId: order.restaurantId,
        subject: `Order ${orderNum} Preparing`,
        message: `Order ${orderNum} is now PREPARING. Mark READY_FOR_PICKUP once packed.`,
      }
    );
  } else if (evt === 'READY_FOR_PICKUP') {
    entries.push(
      {
        eventType: 'ORDER_READY_FOR_PICKUP',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Ready for Pickup`,
        message: `Your order ${orderNum} from ${restName} is packed and waiting for a delivery partner.`,
      },
      {
        eventType: 'PARTNER_NEW_ASSIGNMENT',
        recipientRole: 'DELIVERY_PARTNER',
        recipientId: null,
        subject: `Pickup Available: ${orderNum}`,
        message: `Order ${orderNum} is ready at ${restName} (${restAddr}) for delivery to ${dropAddr}.`,
      }
    );
  } else if (evt === 'ASSIGNED') {
    entries.push(
      {
        eventType: 'DELIVERY_ASSIGNED',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Partner Assigned for ${orderNum}`,
        message: `${partnerName} has accepted your delivery for order ${orderNum}.`,
      },
      {
        eventType: 'PARTNER_PICKUP_INFO',
        recipientRole: 'DELIVERY_PARTNER',
        recipientId: partnerId,
        subject: `Assigned Delivery ${orderNum}`,
        message: `Pickup at ${restName}: ${restAddr}. Dropoff: ${dropAddr}.`,
      }
    );
  } else if (evt === 'PICKED_UP') {
    entries.push(
      {
        eventType: 'ORDER_OUT_FOR_DELIVERY',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Out for Delivery`,
        message: `${partnerName} picked up your order ${orderNum} from ${restName} and is on the way to ${dropAddr}.`,
      },
      {
        eventType: 'PARTNER_DELIVERY_STATUS',
        recipientRole: 'DELIVERY_PARTNER',
        recipientId: partnerId,
        subject: `Picked Up ${orderNum}`,
        message: `Proceed to dropoff destination: ${dropAddr}.`,
      }
    );
  } else if (evt === 'DELIVERED') {
    entries.push(
      {
        eventType: 'ORDER_DELIVERED',
        recipientRole: 'CUSTOMER',
        recipientId: order.customerId,
        subject: `Order ${orderNum} Delivered`,
        message: `Your order ${orderNum} from ${restName} has been delivered. Enjoy your meal!`,
      },
      {
        eventType: 'PARTNER_DELIVERY_STATUS',
        recipientRole: 'DELIVERY_PARTNER',
        recipientId: partnerId,
        subject: `Completed Delivery ${orderNum}`,
        message: `Delivery ${orderNum} marked DELIVERED. Estimated payout: Rs. ${DELIVERY_PAYOUT.toFixed(2)}.`,
      }
    );
  }

  const now = new Date().toISOString();
  const stmt = db.prepare(
    `INSERT INTO notifications (notification_id, order_id, order_number, event_type, recipient_role, recipient_id, subject, message, channel, simulated, delivery_status, message_id, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'LOCAL_MOCK', 1, 'RECORDED_LOCALLY', ?, ?)`
  );
  for (const entry of entries) {
    stmt.run(
      `ntf_${randomBytes(6).toString('hex')}`,
      order.id,
      orderNum,
      entry.eventType,
      entry.recipientRole,
      entry.recipientId,
      entry.subject.slice(0, 100),
      entry.message.slice(0, 2000),
      `mock-sns-${randomBytes(6).toString('hex')}`,
      now
    );
  }
}

function seedDemoData() {
  const now = new Date().toISOString();
  const ensureUser = (fullName: string, email: string, role: UserRole, phone: string, address: string) => {
    const existing = db.prepare('SELECT id FROM users WHERE email = ?').get(email) as { id: number } | undefined;
    if (existing) return existing.id;
    const res = db
      .prepare(
        `INSERT INTO users (full_name, email, phone, address, password_hash, role, is_demo, created_at)
         VALUES (?, ?, ?, ?, ?, ?, 1, ?)`
      )
      .run(fullName, email, phone, address, hashPassword(DEMO_PASSWORD), role, now);
    return Number(res.lastInsertRowid);
  };

  const customerId = ensureUser(
    'Aarav Sharma (Demo)',
    'customer@demo.local',
    'CUSTOMER',
    '+91 98765 01001',
    '42 Jubilee Hills, Road No. 36, Hyderabad'
  );
  const partnerId = ensureUser(
    'Rohan Verma (Demo)',
    'delivery@demo.local',
    'DELIVERY_PARTNER',
    '+91 98765 03003',
    'Kondapur Hub, Hyderabad'
  );

  const restByKey: Record<string, { id: number; address: string }> = {};
  for (const entry of RESTAURANT_SEED_DATA) {
    const ownerInfo = OWNER_DIRECTORY[entry.ownerEmail];
    const ownerId = ensureUser(
      ownerInfo.fullName,
      entry.ownerEmail,
      'RESTAURANT',
      ownerInfo.phone,
      entry.address
    );
    const existing = db
      .prepare('SELECT id, image_url FROM restaurants WHERE name = ?')
      .get(entry.name) as { id: number; image_url: string } | undefined;
    let restId: number;
    if (existing) {
      restId = existing.id;
      if (existing.image_url !== entry.imageUrl) {
        db.prepare('UPDATE restaurants SET image_url = ? WHERE id = ?').run(entry.imageUrl, restId);
      }
    } else {
      const res = db
        .prepare(
          `INSERT INTO restaurants (owner_id, name, cuisine, cuisine_origin, region, country_or_state, description, address, phone, image_url, rating, delivery_time_mins, is_open, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)`
        )
        .run(
          ownerId,
          entry.name,
          entry.cuisine,
          entry.cuisineOrigin,
          entry.region,
          entry.countryOrState,
          entry.description,
          entry.address,
          entry.phone,
          entry.imageUrl,
          entry.rating,
          entry.deliveryTimeMins,
          now
        );
      restId = Number(res.lastInsertRowid);
    }
    restByKey[entry.key] = { id: restId, address: entry.address };
  }

  const itemsByName: Record<string, { id: number; price: number }> = {};
  for (const item of MENU_SEED_DATA) {
    const rest = restByKey[item.restKey];
    const defaultSched = defaultScheduleForItem(item);
    const existing = db
      .prepare(
        'SELECT id, image_url, ingredients, description, cuisine_origin, region, availability_schedule FROM menu_items WHERE restaurant_id = ? AND name = ?'
      )
      .get(rest.id, item.name) as
      | {
          id: number;
          image_url: string;
          ingredients: string;
          description: string;
          cuisine_origin: string;
          region: string;
          availability_schedule: string;
        }
      | undefined;
    let itemId: number;
    if (existing) {
      itemId = existing.id;
      const nextSched =
        (existing.availability_schedule || '').trim() || defaultSched;
      if (
        existing.image_url !== item.imageUrl ||
        existing.ingredients !== item.ingredients ||
        existing.description !== item.description ||
        existing.cuisine_origin !== item.cuisineOrigin ||
        existing.region !== item.region ||
        (existing.availability_schedule || '') !== nextSched
      ) {
        db.prepare(
          `UPDATE menu_items
           SET image_url = ?, ingredients = ?, description = ?, cuisine_origin = ?, region = ?, availability_schedule = ?
           WHERE id = ?`
        ).run(
          item.imageUrl,
          item.ingredients,
          item.description,
          item.cuisineOrigin,
          item.region,
          nextSched,
          itemId
        );
      }
    } else {
      const res = db
        .prepare(
          `INSERT INTO menu_items (restaurant_id, name, category, cuisine, cuisine_origin, region, spice_level, portion_info, tags, is_trending, description, ingredients, price, image_url, is_veg, is_available, availability_schedule, prep_minutes, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)`
        )
        .run(
          rest.id,
          item.name,
          item.category,
          item.cuisine,
          item.cuisineOrigin,
          item.region,
          item.spiceLevel,
          item.portionInfo,
          item.tags,
          item.isTrending ? 1 : 0,
          item.description,
          item.ingredients,
          item.price,
          item.imageUrl,
          item.isVeg ? 1 : 0,
          defaultSched,
          item.prepMinutes,
          now
        );
      itemId = Number(res.lastInsertRowid);
    }
    itemsByName[item.name] = { id: itemId, price: item.price };
  }

  const ensureOrder = (
    orderNumber: string,
    restKey: string,
    itemName: string,
    qty: number,
    status: OrderStatus,
    assignPartner = false
  ) => {
    const existing = db.prepare('SELECT id FROM orders WHERE order_number = ?').get(orderNumber);
    if (existing) return;
    const rest = restByKey[restKey];
    const item = itemsByName[itemName];
    if (!rest || !item) return;

    const subtotal = Number((item.price * qty).toFixed(2));
    const fee = subtotal >= FREE_DELIVERY_THRESHOLD ? 0 : DELIVERY_FEE;
    const tax = Number((subtotal * TAX_RATE).toFixed(2));
    const total = Number((subtotal + fee + tax).toFixed(2));

    const res = db
      .prepare(
        `INSERT INTO orders (order_number, customer_id, restaurant_id, status, payment_method, delivery_address, contact_phone, notes, subtotal, delivery_fee, tax, total, created_at, updated_at)
         VALUES (?, ?, ?, ?, 'COD', ?, ?, ?, ?, ?, ?, ?, ?, ?)`
      )
      .run(
        orderNumber,
        customerId,
        rest.id,
        status,
        '42 Jubilee Hills, Road No. 36, Hyderabad',
        '+91 98765 01001',
        'Sample demo order for Milestone 1 evaluation.',
        subtotal,
        fee,
        tax,
        total,
        now,
        now
      );
    const orderId = Number(res.lastInsertRowid);
    db.prepare(
      `INSERT INTO order_items (order_id, menu_item_id, item_name, unit_price, quantity, line_total)
       VALUES (?, ?, ?, ?, ?, ?)`
    ).run(orderId, item.id, itemName, item.price, qty, subtotal);

    if (assignPartner) {
      db.prepare(
        `INSERT INTO deliveries (order_id, partner_id, status, pickup_address, dropoff_address, assigned_at, picked_up_at, delivered_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
      ).run(
        orderId,
        partnerId,
        status === 'DELIVERED' ? 'DELIVERED' : 'ASSIGNED',
        rest.address,
        '42 Jubilee Hills, Road No. 36, Hyderabad',
        now,
        status === 'DELIVERED' ? now : null,
        status === 'DELIVERED' ? now : null
      );
    }
  };

  ensureOrder('ORD-DEMO01', 'punjab_dhaba', 'Butter Chicken', 1, 'PLACED');
  ensureOrder('ORD-DEMO02', 'punjab_dhaba', 'Punjabi Thali', 1, 'READY_FOR_PICKUP');
  ensureOrder('ORD-DEMO03', 'punjab_dhaba', 'Dal Makhani', 2, 'DELIVERED', true);
  ensureOrder('ORD-DEMO04', 'bangalore_darshini', 'Masala Dosa', 2, 'ACCEPTED');
  ensureOrder('ORD-DEMO05', 'hyderabad_biryani', 'Hyderabadi Biryani', 1, 'READY_FOR_PICKUP');
}

if (SEED_DEMO && process.env.NODE_ENV !== 'production') {
  seedDemoData();
}

interface AuthedRequest extends Request {
  authUser?: ReturnType<typeof mapUser>;
  authJti?: string;
}

function requireAuth(allowedRoles?: UserRole[]) {
  return (req: AuthedRequest, res: Response, next: NextFunction) => {
    const header = req.headers.authorization || '';
    if (!header.startsWith('Bearer ')) {
      res.status(401).json({ error: 'Authentication token is required' });
      return;
    }
    const token = header.slice(7).trim();
    const claims = verifyJwt(token);
    if (!claims) {
      res.status(401).json({ error: 'Invalid, expired, or revoked authentication token' });
      return;
    }
    const row = db.prepare('SELECT * FROM users WHERE id = ?').get(Number(claims.sub)) as SqlRow | undefined;
    if (!row) {
      res.status(401).json({ error: 'User account not found' });
      return;
    }
    const user = mapUser(row);
    if (allowedRoles && !allowedRoles.includes(user.role)) {
      res.status(403).json({ error: 'You do not have permission to access this resource' });
      return;
    }
    req.authUser = user;
    req.authJti = claims.jti;
    next();
  };
}

const registerSchema = z.object({
  fullName: z.string().trim().min(2, 'Full name is required').max(120),
  email: z.string().trim().email('Please provide a valid email address').max(160),
  password: z.string().min(8, 'Password must be at least 8 characters long').max(128),
  role: z.enum(['CUSTOMER', 'RESTAURANT', 'DELIVERY_PARTNER']),
  phone: z.string().trim().max(40).optional(),
  address: z.string().trim().max(300).optional(),
  restaurantName: z.string().trim().max(140).optional(),
  cuisine: z.string().trim().max(80).optional(),
});

const loginSchema = z.object({
  email: z.string().trim().email('Valid email required'),
  password: z.string().min(1, 'Password required'),
});

const menuItemSchema = z.object({
  name: z.string().trim().min(2).max(140),
  category: z.string().trim().min(2).max(64),
  cuisine: z.string().trim().max(64).optional(),
  cuisineOrigin: z.enum(['INDIAN', 'INTERNATIONAL']).optional(),
  region: z.string().trim().max(64).optional(),
  spiceLevel: z.string().trim().max(24).optional(),
  portionInfo: z.string().trim().max(80).optional(),
  tags: z.union([z.string(), z.array(z.string())]).optional(),
  isTrending: z.boolean().optional(),
  description: z.string().trim().max(600).optional(),
  ingredients: z.string().trim().max(600).optional(),
  price: z.coerce.number().positive('Price must be greater than zero').max(50000),
  isVeg: z.boolean().optional(),
  isAvailable: z.boolean().optional(),
  prepMinutes: z.coerce.number().int().min(1).max(180).optional(),
  imageUrl: z.string().trim().max(400).optional(),
  availabilitySchedule: z.unknown().optional(),
});

const createOrderSchema = z.object({
  restaurantId: z.coerce.number().int().positive(),
  deliveryAddress: z.string().trim().min(6, 'Delivery address is required').max(300),
  contactPhone: z.string().trim().min(7, 'Contact phone is required').max(40),
  notes: z.string().trim().max(300).optional(),
  paymentMethod: z.enum(['COD', 'DEMO_CARD']).default('COD'),
  items: z
    .array(
      z.object({
        menuItemId: z.coerce.number().int().positive(),
        quantity: z.coerce.number().int().min(1).max(25),
      })
    )
    .min(1, 'Order must include at least one menu item'),
});

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '2mb' }));

  app.get('/api/health', (_req: Request, res: Response) => {
    res.json({
      status: 'ok',
      service: 'next-gen-online-food-api',
      milestone: '1-6',
      environment: process.env.NODE_ENV || 'development',
      database: 'sqlite',
      dataBackend: 'sqlite',
      notificationBackend: 'mock',
      awsLive: false,
      runtime: 'node-sqlite-preview (mirrors backend/ Flask API)',
    });
  });

  // --- /api/auth ---
  app.post('/api/auth/register', (req: Request, res: Response) => {
    const parsed = registerSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: parsed.error.issues[0]?.message || 'Invalid registration data' });
      return;
    }
    const email = parsed.data.email.toLowerCase();
    const exists = db.prepare('SELECT id FROM users WHERE email = ?').get(email);
    if (exists) {
      res.status(409).json({ error: 'An account with this email already exists' });
      return;
    }
    const now = new Date().toISOString();
    const insert = db
      .prepare(
        `INSERT INTO users (full_name, email, phone, address, password_hash, role, is_demo, created_at)
         VALUES (?, ?, ?, ?, ?, ?, 0, ?)`
      )
      .run(
        parsed.data.fullName,
        email,
        parsed.data.phone || '',
        parsed.data.address || '',
        hashPassword(parsed.data.password),
        parsed.data.role,
        now
      );
    const userId = Number(insert.lastInsertRowid);

    if (parsed.data.role === 'RESTAURANT') {
      const restName = parsed.data.restaurantName || `${parsed.data.fullName}'s Kitchen`;
      const restCuisine = parsed.data.cuisine || 'North Indian';
      const isIntl = ['korean', 'japanese', 'chinese', 'italian', 'mexican'].includes(
        restCuisine.toLowerCase()
      );
      db.prepare(
        `INSERT INTO restaurants (owner_id, name, cuisine, cuisine_origin, region, country_or_state, description, address, phone, image_url, rating, delivery_time_mins, is_open, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 4.6, 30, 1, ?)`
      ).run(
        userId,
        restName,
        restCuisine,
        isIntl ? 'INTERNATIONAL' : 'INDIAN',
        restCuisine,
        isIntl ? restCuisine : 'India',
        'Freshly prepared dishes delivered straight to your door.',
        parsed.data.address || 'Banjara Hills, Hyderabad',
        parsed.data.phone || '',
        isIntl ? 'dish_margherita_pizza' : 'dish_punjabi_thali',
        now
      );
    }

    const row = db.prepare('SELECT * FROM users WHERE id = ?').get(userId) as SqlRow;
    const user = mapUser(row);
    const token = signJwt({ sub: user.id, role: user.role, email: user.email });
    res.status(201).json({ token, user });
  });

  app.post('/api/auth/login', (req: Request, res: Response) => {
    const parsed = loginSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: 'Please provide a valid email and password' });
      return;
    }
    const row = db
      .prepare('SELECT * FROM users WHERE email = ?')
      .get(parsed.data.email.toLowerCase()) as SqlRow | undefined;
    if (!row || !verifyPassword(parsed.data.password, String(row.password_hash))) {
      res.status(401).json({ error: 'Invalid email or password' });
      return;
    }
    const user = mapUser(row);
    const token = signJwt({ sub: user.id, role: user.role, email: user.email });
    res.json({ token, user });
  });

  app.post('/api/auth/logout', requireAuth(), (req: AuthedRequest, res: Response) => {
    if (req.authJti) {
      db.prepare('INSERT OR IGNORE INTO revoked_tokens (jti, revoked_at) VALUES (?, ?)').run(
        req.authJti,
        new Date().toISOString()
      );
    }
    res.json({ message: 'Logged out successfully' });
  });

  app.get('/api/auth/me', requireAuth(), (req: AuthedRequest, res: Response) => {
    res.json({ user: req.authUser });
  });

  app.put('/api/auth/me', requireAuth(), (req: AuthedRequest, res: Response) => {
    const user = req.authUser!;
    const fullName = typeof req.body?.fullName === 'string' && req.body.fullName.trim()
      ? req.body.fullName.trim().slice(0, 120)
      : user.fullName;
    const phone = typeof req.body?.phone === 'string' ? req.body.phone.trim().slice(0, 40) : user.phone;
    const address = typeof req.body?.address === 'string' ? req.body.address.trim().slice(0, 300) : user.address;
    db.prepare('UPDATE users SET full_name = ?, phone = ?, address = ? WHERE id = ?').run(
      fullName,
      phone,
      address,
      user.id
    );
    const updated = db.prepare('SELECT * FROM users WHERE id = ?').get(user.id) as SqlRow;
    res.json({ user: mapUser(updated) });
  });

  // --- /api/customer ---
  app.get('/api/customer/catalog-stats', (_req: Request, res: Response) => {
    const itemRows = db
      .prepare('SELECT cuisine_origin, region FROM menu_items WHERE is_available = 1')
      .all() as Array<{ cuisine_origin: string; region: string }>;
    const restRows = db
      .prepare('SELECT cuisine_origin FROM restaurants')
      .all() as Array<{ cuisine_origin: string }>;

    const totalDishes = itemRows.length;
    const indianDishes = itemRows.filter(
      (i) => String(i.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN'
    ).length;
    const internationalDishes = totalDishes - indianDishes;
    const indianPercentage = totalDishes ? Number(((indianDishes / totalDishes) * 100).toFixed(1)) : 0;
    const internationalPercentage = totalDishes
      ? Number(((internationalDishes / totalDishes) * 100).toFixed(1))
      : 0;

    const indianRestaurants = restRows.filter(
      (r) => String(r.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN'
    ).length;
    const internationalRestaurants = restRows.length - indianRestaurants;

    const regionMap = new Map<string, { region: string; count: number; origin: 'INDIAN' | 'INTERNATIONAL' }>();
    for (const row of itemRows) {
      const origin =
        String(row.cuisine_origin || 'INDIAN').toUpperCase() === 'INTERNATIONAL'
          ? 'INTERNATIONAL'
          : 'INDIAN';
      const region = String(row.region || 'Other');
      const existing = regionMap.get(region);
      if (existing) {
        existing.count += 1;
      } else {
        regionMap.set(region, { region, count: 1, origin });
      }
    }

    const regions = Array.from(regionMap.values()).sort((a, b) => {
      if (a.origin !== b.origin) return a.origin === 'INDIAN' ? -1 : 1;
      return b.count - a.count;
    });

    res.json({
      totalDishes,
      indianDishes,
      internationalDishes,
      indianPercentage,
      internationalPercentage,
      totalRestaurants: restRows.length,
      indianRestaurants,
      internationalRestaurants,
      regions,
    });
  });

  app.get('/api/customer/catalog-validation', (_req: Request, res: Response) => {
    const rows = db.prepare('SELECT * FROM menu_items ORDER BY id ASC').all() as SqlRow[];
    const assetsDir = path.join(FRONTEND_ROOT, 'src', 'assets', 'images');
    const publicDir = path.join(FRONTEND_ROOT, 'public');
    const placeholderPatterns = [
      'placeholder',
      'via.placeholder',
      'picsum.photos',
      'images.unsplash.com',
      'hero_indian_spread',
      'hero_artisan_table',
    ];
    const mismatchRules: Array<[string, Set<string>]> = [
      ['margherita_pizza', new Set(['indian', 'north indian', 'south indian', 'east indian', 'west indian', 'korean', 'japanese', 'chinese', 'mexican'])],
      ['mezze_platter', new Set(['indian', 'north indian', 'south indian', 'east indian', 'west indian', 'mexican', 'italian', 'japanese', 'korean', 'chinese'])],
      ['salmon_bowl', new Set(['indian', 'north indian', 'south indian', 'east indian', 'west indian', 'italian', 'mexican'])],
      ['punjabi_thali', new Set(['korean', 'japanese', 'chinese', 'italian', 'mexican', 'south indian', 'east indian', 'west indian'])],
      ['masala_dosa', new Set(['korean', 'japanese', 'chinese', 'italian', 'mexican', 'north indian', 'east indian', 'west indian'])],
      ['pav_bhaji', new Set(['korean', 'japanese', 'chinese', 'italian', 'mexican', 'south indian', 'east indian'])],
      ['bengali_fish_curry', new Set(['korean', 'japanese', 'chinese', 'italian', 'mexican', 'north indian'])],
      ['korean_fried_chicken', new Set(['indian', 'north indian', 'south indian', 'east indian', 'west indian', 'italian', 'mexican'])],
      ['hyderabadi_biryani', new Set(['korean', 'japanese', 'chinese', 'italian', 'mexican', 'west indian'])],
    ];

    const studioDir = path.join(publicDir, 'images', 'studio');

    const resolveLocalAsset = (ref: string): string | null => {
      if (ref.includes('/@fs/') || /^[a-zA-Z]:[\\/]/.test(ref)) return null;
      if (ref.startsWith('/images/')) {
        const candidate = path.join(publicDir, ref.slice(1));
        return fsSync.existsSync(candidate) ? candidate : null;
      }
      if (/^https?:\/\//i.test(ref)) return null;
      if (fsSync.existsSync(studioDir)) {
        const studioFiles = fsSync.readdirSync(studioDir).sort();
        const hit = studioFiles.find((f) => f === `${ref}.jpg` || (f.startsWith(`${ref}_`) && f.endsWith('.jpg')));
        if (hit) return path.join(studioDir, hit);
      }
      if (!fsSync.existsSync(assetsDir)) return null;
      const files = fsSync.readdirSync(assetsDir).sort();
      const hit = files.find((f) => f === `${ref}.jpg` || (f.startsWith(`${ref}_`) && f.endsWith('.jpg')));
      return hit ? path.join(assetsDir, hit) : null;
    };

    const refMap = new Map<string, Array<{ id: number; name: string; imageUrl: string }>>();
    const hashMap = new Map<string, Array<{ id: number; name: string; imageUrl: string; file: string }>>();
    const descMap = new Map<string, Array<{ id: number; name: string; description: string }>>();
    const nameMap = new Map<string, Array<{ id: number; name: string; region: string }>>();
    const missingImages: Array<Record<string, unknown>> = [];
    const placeholderImages: Array<Record<string, unknown>> = [];
    const suspectedMismatches: Array<Record<string, unknown>> = [];
    let indianDishes = 0;
    let internationalDishes = 0;
    let photoBackedDishes = 0;
    let illustratedDishes = 0;

    for (const row of rows) {
      const id = Number(row.id);
      const name = String(row.name || '').trim();
      const cuisine = String(row.cuisine || '').trim();
      const region = String(row.region || '').trim();
      const origin = String(row.cuisine_origin || 'INDIAN').toUpperCase();
      const rawImg = String(row.image_url || '').trim();
      const desc = String(row.description || '').trim();

      if (origin === 'INTERNATIONAL') internationalDishes += 1;
      else indianDishes += 1;
      if (rawImg.endsWith('.svg')) illustratedDishes += 1;
      else if (rawImg) photoBackedDishes += 1;

      const normName = name.replace(/\s+/g, ' ').toLowerCase();
      nameMap.set(normName, [...(nameMap.get(normName) || []), { id, name, region }]);
      const normDesc = desc.replace(/\s+/g, ' ').toLowerCase();
      if (normDesc) {
        descMap.set(normDesc, [...(descMap.get(normDesc) || []), { id, name, description: desc }]);
      }

      const normImg = rawImg.replace(/\?.*$/, '').toLowerCase();
      if (!normImg) {
        missingImages.push({ id, name, reason: 'Empty image reference' });
        continue;
      }
      for (const pat of placeholderPatterns) {
        if (normImg.includes(pat)) {
          placeholderImages.push({ id, name, imageUrl: rawImg, pattern: pat });
        }
      }
      if (/^https?:\/\//i.test(normImg)) {
        refMap.set(normImg, [...(refMap.get(normImg) || []), { id, name, imageUrl: rawImg }]);
      } else {
        const localFile = resolveLocalAsset(rawImg);
        if (!localFile) {
          missingImages.push({ id, name, imageUrl: rawImg, reason: 'Referenced local asset file not found' });
        } else {
          refMap.set(normImg, [...(refMap.get(normImg) || []), { id, name, imageUrl: rawImg }]);
          const digest = createHash('sha256').update(fsSync.readFileSync(localFile)).digest('hex');
          hashMap.set(digest, [...(hashMap.get(digest) || []), { id, name, imageUrl: rawImg, file: path.basename(localFile) }]);
        }
      }
      const regLow = region.toLowerCase();
      const cuiLow = cuisine.toLowerCase();
      for (const [token, forbidden] of mismatchRules) {
        if (normImg.includes(token) && (forbidden.has(regLow) || forbidden.has(cuiLow))) {
          suspectedMismatches.push({
            id,
            name,
            region,
            imageUrl: rawImg,
            reason: `Image asset '${token}' does not match region '${region}'`,
          });
        }
      }
      if (normName.includes('sushi') && normImg.includes('salmon_bowl')) {
        suspectedMismatches.push({
          id,
          name,
          region,
          imageUrl: rawImg,
          reason: 'Salmon rice bowl photograph used for Sushi Platter',
        });
      }
    }

    const duplicateImageReferences = Array.from(refMap.entries())
      .filter(([, items]) => items.length > 1)
      .map(([imageUrl, items]) => ({ imageUrl, count: items.length, items }));
    const duplicateImageHashes = Array.from(hashMap.entries())
      .filter(([, items]) => items.length > 1)
      .map(([sha256, items]) => ({ sha256, count: items.length, items }));
    const repeatedDescriptions = Array.from(descMap.values())
      .filter((items) => items.length > 1)
      .map((items) => ({ description: items[0].description, count: items.length, items }));
    const duplicateNames = Array.from(nameMap.entries())
      .filter(([, items]) => items.length > 1)
      .map(([name, items]) => ({ name, count: items.length, items }));

    const totalDishes = rows.length;
    res.json({
      totalDishes,
      indianDishes,
      internationalDishes,
      indianPercentage: totalDishes ? Number(((indianDishes / totalDishes) * 100).toFixed(1)) : 0,
      internationalPercentage: totalDishes ? Number(((internationalDishes / totalDishes) * 100).toFixed(1)) : 0,
      uniqueImageReferences: refMap.size,
      uniqueImageHashes: hashMap.size,
      photoBackedDishes,
      illustratedDishes,
      uniqueDescriptions: descMap.size,
      duplicateImageReferences,
      duplicateImageHashes,
      missingImages,
      placeholderImages,
      suspectedMismatches,
      repeatedDescriptions,
      duplicateNames,
      isClean:
        duplicateImageReferences.length === 0 &&
        duplicateImageHashes.length === 0 &&
        missingImages.length === 0 &&
        placeholderImages.length === 0 &&
        suspectedMismatches.length === 0 &&
        repeatedDescriptions.length === 0 &&
        duplicateNames.length === 0,
    });
  });

  app.get('/api/customer/restaurants', (req: Request, res: Response) => {
    const search = String(req.query.search || '').trim().toLowerCase();
    const category = String(req.query.category || '').trim().toLowerCase();
    const cuisineOrigin = String(req.query.cuisineOrigin || req.query.cuisine_origin || '')
      .trim()
      .toUpperCase();
    const region = String(req.query.region || '').trim().toLowerCase();
    const diet = String(req.query.diet || '').trim().toLowerCase();
    const sort = String(req.query.sort || 'popularity').trim().toLowerCase();
    const maxPriceRaw = req.query.maxPrice ? Number(req.query.maxPrice) : null;
    const maxPrice = maxPriceRaw && Number.isFinite(maxPriceRaw) && maxPriceRaw > 0 ? maxPriceRaw : null;

    const rows = db.prepare('SELECT * FROM restaurants').all() as SqlRow[];
    const restaurants = rows
      .filter((r) => {
        const restOrigin = String(r.cuisine_origin || 'INDIAN').toUpperCase();
        const restRegion = String(r.region || r.cuisine || '').toLowerCase();
        const items = db
          .prepare('SELECT * FROM menu_items WHERE restaurant_id = ? AND is_available = 1')
          .all(Number(r.id)) as SqlRow[];

        if (cuisineOrigin && cuisineOrigin !== 'ALL' && restOrigin !== cuisineOrigin) {
          const hasMatchingDish = items.some(
            (i) => String(i.cuisine_origin || 'INDIAN').toUpperCase() === cuisineOrigin
          );
          if (!hasMatchingDish) return false;
        }
        if (region && region !== 'all') {
          const regionMatch =
            restRegion === region ||
            String(r.cuisine).toLowerCase() === region ||
            items.some(
              (i) =>
                String(i.region || '').toLowerCase() === region ||
                String(i.cuisine || '').toLowerCase() === region
            );
          if (!regionMatch) return false;
        }

        let filtered = items;
        if (diet === 'veg') {
          filtered = filtered.filter((i) => Boolean(i.is_veg));
        } else if (diet === 'non_veg' || diet === 'non-veg' || diet === 'nonveg') {
          filtered = filtered.filter((i) => !Boolean(i.is_veg));
        }
        if (category && category !== 'all') {
          filtered = filtered.filter(
            (i) =>
              String(i.category).toLowerCase().includes(category) ||
              String(i.tags || '').toLowerCase().includes(category) ||
              String(i.region || '').toLowerCase() === category ||
              String(r.cuisine).toLowerCase() === category
          );
        }
        if (maxPrice !== null) {
          filtered = filtered.filter((i) => Number(i.price) <= maxPrice);
        }
        if (search) {
          const restHit =
            String(r.name).toLowerCase().includes(search) ||
            String(r.cuisine).toLowerCase().includes(search) ||
            restRegion.includes(search) ||
            String(r.country_or_state || '').toLowerCase().includes(search) ||
            String(r.description).toLowerCase().includes(search);
          const itemHit = items.some(
            (i) =>
              String(i.name).toLowerCase().includes(search) ||
              String(i.category).toLowerCase().includes(search) ||
              String(i.tags || '').toLowerCase().includes(search)
          );
          if (!restHit && !itemHit) return false;
        }
        if ((category && category !== 'all') || maxPrice !== null || (diet && diet !== 'all')) {
          return filtered.length > 0;
        }
        return true;
      })
      .sort((a, b) => {
        const aOrigin = String(a.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN' ? 0 : 1;
        const bOrigin = String(b.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN' ? 0 : 1;
        if (sort === 'rating') {
          return Number(b.rating) - Number(a.rating) || aOrigin - bOrigin;
        }
        if (aOrigin !== bOrigin) return aOrigin - bOrigin;
        return Number(b.rating) - Number(a.rating) || String(a.name).localeCompare(String(b.name));
      })
      .map((r) => mapRestaurant(r, false));

    res.json({ restaurants });
  });

  app.get('/api/customer/restaurants/:id', (req: Request, res: Response) => {
    const id = Number(req.params.id);
    const row = db.prepare('SELECT * FROM restaurants WHERE id = ?').get(id) as SqlRow | undefined;
    if (!row) {
      res.status(404).json({ error: 'Restaurant not found' });
      return;
    }
    res.json({ restaurant: mapRestaurant(row, true) });
  });

  app.get('/api/customer/menu-items', (req: Request, res: Response) => {
    const search = String(req.query.search || '').trim().toLowerCase();
    const category = String(req.query.category || '').trim().toLowerCase();
    const cuisineOrigin = String(req.query.cuisineOrigin || req.query.cuisine_origin || '')
      .trim()
      .toUpperCase();
    const region = String(req.query.region || '').trim().toLowerCase();
    const diet = String(req.query.diet || '').trim().toLowerCase();
    const trending = ['true', '1', 'yes'].includes(String(req.query.trending || '').toLowerCase());
    const sort = String(req.query.sort || 'popularity').trim().toLowerCase();
    const maxPriceRaw = req.query.maxPrice ? Number(req.query.maxPrice) : null;
    const maxPrice = maxPriceRaw && Number.isFinite(maxPriceRaw) && maxPriceRaw > 0 ? maxPriceRaw : null;

    const rows = db
      .prepare(
        `SELECT m.*, r.name AS restaurant_name, r.rating AS restaurant_rating,
                r.is_open AS restaurant_is_open, r.timezone AS restaurant_timezone,
                r.open_time AS restaurant_open_time, r.close_time AS restaurant_close_time,
                r.operating_days AS restaurant_operating_days
         FROM menu_items m
         JOIN restaurants r ON r.id = m.restaurant_id
         WHERE m.is_available = 1`
      )
      .all() as SqlRow[];

    const items = rows
      .filter((row) => {
        const origin = String(row.cuisine_origin || 'INDIAN').toUpperCase();
        if (cuisineOrigin && cuisineOrigin !== 'ALL' && origin !== cuisineOrigin) return false;
        if (
          region &&
          region !== 'all' &&
          String(row.region || '').toLowerCase() !== region &&
          String(row.cuisine || '').toLowerCase() !== region
        ) {
          return false;
        }
        if (diet === 'veg' && !Boolean(row.is_veg)) return false;
        if ((diet === 'non_veg' || diet === 'non-veg' || diet === 'nonveg') && Boolean(row.is_veg)) {
          return false;
        }
        if (trending && !Boolean(row.is_trending)) return false;
        if (category && category !== 'all') {
          const catHit =
            String(row.category).toLowerCase().includes(category) ||
            String(row.tags || '').toLowerCase().includes(category);
          if (!catHit) return false;
        }
        if (maxPrice !== null && Number(row.price) > maxPrice) return false;
        if (search) {
          return (
            String(row.name).toLowerCase().includes(search) ||
            String(row.description).toLowerCase().includes(search) ||
            String(row.ingredients || '').toLowerCase().includes(search) ||
            String(row.category).toLowerCase().includes(search) ||
            String(row.cuisine || '').toLowerCase().includes(search) ||
            String(row.region || '').toLowerCase().includes(search) ||
            String(row.tags || '').toLowerCase().includes(search) ||
            String(row.restaurant_name).toLowerCase().includes(search)
          );
        }
        return true;
      })
      .sort((a, b) => {
        const aOrigin = String(a.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN' ? 0 : 1;
        const bOrigin = String(b.cuisine_origin || 'INDIAN').toUpperCase() === 'INDIAN' ? 0 : 1;
        if (sort === 'price_asc') return Number(a.price) - Number(b.price) || aOrigin - bOrigin;
        if (sort === 'price_desc') return Number(b.price) - Number(a.price) || aOrigin - bOrigin;
        if (sort === 'rating') {
          return (
            Number(b.restaurant_rating || 0) - Number(a.restaurant_rating || 0) ||
            aOrigin - bOrigin ||
            String(a.name).localeCompare(String(b.name))
          );
        }
        // Default popularity: Indian cuisine first, trending first, highest rating
        if (aOrigin !== bOrigin) return aOrigin - bOrigin;
        const aTrend = Boolean(a.is_trending) ? 0 : 1;
        const bTrend = Boolean(b.is_trending) ? 0 : 1;
        if (aTrend !== bTrend) return aTrend - bTrend;
        return (
          Number(b.restaurant_rating || 0) - Number(a.restaurant_rating || 0) ||
          String(a.name).localeCompare(String(b.name))
        );
      })
      .map(mapMenuItem);

    res.json({ items });
  });

  app.get('/api/customer/orders', requireAuth(['CUSTOMER']), (req: AuthedRequest, res: Response) => {
    const rows = db
      .prepare(
        `SELECT o.*, u.full_name AS customer_name, r.name AS restaurant_name, r.address AS restaurant_address
         FROM orders o
         JOIN users u ON u.id = o.customer_id
         JOIN restaurants r ON r.id = o.restaurant_id
         WHERE o.customer_id = ?
         ORDER BY o.created_at DESC, o.id DESC`
      )
      .all(req.authUser!.id) as SqlRow[];
    res.json({ orders: rows.map(mapOrder) });
  });

  // --- /api/orders ---
  app.post('/api/orders/validate-cart', (req: Request, res: Response) => {
    const restId = Number(req.body?.restaurantId);
    if (!Number.isInteger(restId) || restId <= 0) {
      res.status(400).json({ error: 'Valid restaurantId is required' });
      return;
    }
    const restaurant = db.prepare('SELECT * FROM restaurants WHERE id = ?').get(restId) as SqlRow | undefined;
    if (!restaurant) {
      res.status(404).json({ error: 'Selected restaurant was not found' });
      return;
    }
    const rawItems = Array.isArray(req.body?.items) ? req.body.items : [];
    const issues: Array<Record<string, unknown>> = [];
    const items: Array<Record<string, unknown>> = [];
    for (const entry of rawItems) {
      const menuItemId = Number((entry as Record<string, unknown>)?.menuItemId);
      if (!Number.isInteger(menuItemId) || menuItemId <= 0) continue;
      const item = db
        .prepare('SELECT * FROM menu_items WHERE id = ? AND restaurant_id = ?')
        .get(menuItemId, restId) as SqlRow | undefined;
      if (!item) {
        issues.push({ menuItemId, name: 'Unknown dish', label: 'Currently unavailable', reason: 'Not found in this restaurant' });
        continue;
      }
      const avail = evaluateDishAvailability(
        { isAvailable: Boolean(item.is_available), availabilitySchedule: String(item.availability_schedule || '') },
        {
          isOpen: Boolean(restaurant.is_open),
          timezone: String(restaurant.timezone || 'Asia/Kolkata'),
          openTime: String(restaurant.open_time || '07:00'),
          closeTime: String(restaurant.close_time || '23:00'),
          operatingDays: String(restaurant.operating_days || 'mon,tue,wed,thu,fri,sat,sun'),
        }
      );
      items.push({ menuItemId: Number(item.id), name: String(item.name), availability: avail });
      if (!avail.isAvailableNow) {
        issues.push({ menuItemId: Number(item.id), name: String(item.name), label: avail.label, reason: avail.reason });
      }
    }
    res.json({ valid: issues.length === 0, issues, items });
  });

  app.post('/api/orders', requireAuth(['CUSTOMER']), (req: AuthedRequest, res: Response) => {
    const parsed = createOrderSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: parsed.error.issues[0]?.message || 'Invalid order payload' });
      return;
    }
    const restaurant = db
      .prepare('SELECT * FROM restaurants WHERE id = ?')
      .get(parsed.data.restaurantId) as SqlRow | undefined;
    if (!restaurant) {
      res.status(404).json({ error: 'Selected restaurant was not found' });
      return;
    }
    if (!restaurant.is_open) {
      res.status(400).json({ error: 'This restaurant is currently closed for orders' });
      return;
    }

    let subtotal = 0;
    const preparedItems: Array<{ id: number; name: string; price: number; qty: number; lineTotal: number }> = [];

    for (const entry of parsed.data.items) {
      const item = db
        .prepare('SELECT * FROM menu_items WHERE id = ? AND restaurant_id = ?')
        .get(entry.menuItemId, parsed.data.restaurantId) as SqlRow | undefined;
      if (!item) {
        res.status(400).json({ error: 'One or more items do not belong to the selected restaurant' });
        return;
      }
      const avail = evaluateDishAvailability(
        { isAvailable: Boolean(item.is_available), availabilitySchedule: String(item.availability_schedule || '') },
        {
          isOpen: Boolean(restaurant.is_open),
          timezone: String(restaurant.timezone || 'Asia/Kolkata'),
          openTime: String(restaurant.open_time || '07:00'),
          closeTime: String(restaurant.close_time || '23:00'),
          operatingDays: String(restaurant.operating_days || 'mon,tue,wed,thu,fri,sat,sun'),
        }
      );
      if (!avail.isAvailableNow) {
        res.status(400).json({ error: `'${String(item.name)}' is not available right now (${avail.label})` });
        return;
      }
      const price = Number(item.price);
      const lineTotal = Number((price * entry.quantity).toFixed(2));
      subtotal += lineTotal;
      preparedItems.push({
        id: Number(item.id),
        name: String(item.name),
        price,
        qty: entry.quantity,
        lineTotal,
      });
    }

    subtotal = Number(subtotal.toFixed(2));
    const fee = subtotal >= FREE_DELIVERY_THRESHOLD ? 0 : DELIVERY_FEE;
    const tax = Number((subtotal * TAX_RATE).toFixed(2));
    const total = Number((subtotal + fee + tax).toFixed(2));
    const now = new Date().toISOString();
    const orderNumber = `ORD-${randomBytes(3).toString('hex').toUpperCase()}`;

    const orderInsert = db
      .prepare(
        `INSERT INTO orders (order_number, customer_id, restaurant_id, status, payment_method, delivery_address, contact_phone, notes, subtotal, delivery_fee, tax, total, created_at, updated_at)
         VALUES (?, ?, ?, 'PLACED', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
      )
      .run(
        orderNumber,
        req.authUser!.id,
        parsed.data.restaurantId,
        parsed.data.paymentMethod,
        parsed.data.deliveryAddress,
        parsed.data.contactPhone,
        parsed.data.notes || '',
        subtotal,
        fee,
        tax,
        total,
        now,
        now
      );
    const orderId = Number(orderInsert.lastInsertRowid);

    const insertItem = db.prepare(
      `INSERT INTO order_items (order_id, menu_item_id, item_name, unit_price, quantity, line_total)
       VALUES (?, ?, ?, ?, ?, ?)`
    );
    for (const line of preparedItems) {
      insertItem.run(orderId, line.id, line.name, line.price, line.qty, line.lineTotal);
    }

    const savedOrder = mapOrder(getOrderWithJoins(orderId)!);
    recordLifecycleNotifications('PLACED', savedOrder);
    res.status(201).json({ order: savedOrder });
  });

  app.get('/api/orders/:id', requireAuth(), (req: AuthedRequest, res: Response) => {
    const orderId = Number(req.params.id);
    const row = getOrderWithJoins(orderId);
    if (!row) {
      res.status(404).json({ error: 'Order not found' });
      return;
    }
    const order = mapOrder(row);
    const user = req.authUser!;

    const allowed =
      (user.role === 'CUSTOMER' && order.customerId === user.id) ||
      (user.role === 'RESTAURANT' &&
        Boolean(
          db
            .prepare('SELECT id FROM restaurants WHERE id = ? AND owner_id = ?')
            .get(order.restaurantId, user.id)
        )) ||
      (user.role === 'DELIVERY_PARTNER' &&
        ((order.delivery && order.delivery.partnerId === user.id) ||
          (order.status === 'READY_FOR_PICKUP' && !order.delivery)));

    if (!allowed) {
      res.status(403).json({ error: 'You do not have permission to view this order' });
      return;
    }
    res.json({ order });
  });

  app.post('/api/orders/:id/cancel', requireAuth(['CUSTOMER']), (req: AuthedRequest, res: Response) => {
    const orderId = Number(req.params.id);
    const row = getOrderWithJoins(orderId);
    if (!row) {
      res.status(404).json({ error: 'Order not found' });
      return;
    }
    const order = mapOrder(row);
    if (order.customerId !== req.authUser!.id) {
      res.status(403).json({ error: 'You can only cancel your own orders' });
      return;
    }
    if (order.delivery || !['PLACED', 'ACCEPTED'].includes(order.status)) {
      res.status(400).json({ error: `Orders in status ${order.status} cannot be cancelled` });
      return;
    }
    db.prepare(`UPDATE orders SET status = 'CANCELLED', updated_at = ? WHERE id = ?`).run(
      new Date().toISOString(),
      orderId
    );
    const updatedOrder = mapOrder(getOrderWithJoins(orderId)!);
    recordLifecycleNotifications('CANCELLED', updatedOrder);
    res.json({ order: updatedOrder });
  });

  app.get('/api/orders/:id/notifications', requireAuth(), (req: AuthedRequest, res: Response) => {
    const orderId = Number(req.params.id);
    const row = getOrderWithJoins(orderId);
    if (!row) {
      res.status(404).json({ error: 'Order not found' });
      return;
    }
    const order = mapOrder(row);
    const user = req.authUser!;
    const allowed =
      (user.role === 'CUSTOMER' && order.customerId === user.id) ||
      (user.role === 'RESTAURANT' &&
        Boolean(
          db
            .prepare('SELECT id FROM restaurants WHERE id = ? AND owner_id = ?')
            .get(order.restaurantId, user.id)
        )) ||
      (user.role === 'DELIVERY_PARTNER' &&
        ((order.delivery && order.delivery.partnerId === user.id) ||
          (order.status === 'READY_FOR_PICKUP' && !order.delivery)));

    if (!allowed) {
      res.status(403).json({ error: 'You do not have permission to view notifications for this order' });
      return;
    }
    const notes = db
      .prepare('SELECT * FROM notifications WHERE order_id = ? ORDER BY created_at DESC, id DESC')
      .all(orderId) as SqlRow[];
    res.json({
      notifications: notes.map(mapNotification),
      mode: 'mock',
      simulated: true,
    });
  });

  app.get('/api/notifications', requireAuth(), (req: AuthedRequest, res: Response) => {
    const user = req.authUser!;
    let notes: SqlRow[] = [];
    if (user.role === 'CUSTOMER') {
      notes = db
        .prepare(
          `SELECT * FROM notifications WHERE recipient_role = 'CUSTOMER' AND recipient_id = ? ORDER BY created_at DESC, id DESC LIMIT 50`
        )
        .all(user.id) as SqlRow[];
    } else if (user.role === 'RESTAURANT') {
      const rest = db
        .prepare('SELECT id FROM restaurants WHERE owner_id = ?')
        .get(user.id) as { id: number } | undefined;
      if (rest) {
        notes = db
          .prepare(
            `SELECT * FROM notifications WHERE recipient_role = 'RESTAURANT' AND recipient_id = ? ORDER BY created_at DESC, id DESC LIMIT 50`
          )
          .all(rest.id) as SqlRow[];
      }
    } else if (user.role === 'DELIVERY_PARTNER') {
      notes = db
        .prepare(
          `SELECT * FROM notifications WHERE recipient_role = 'DELIVERY_PARTNER' AND (recipient_id = ? OR recipient_id IS NULL) ORDER BY created_at DESC, id DESC LIMIT 50`
        )
        .all(user.id) as SqlRow[];
    }
    res.json({
      notifications: notes.map(mapNotification),
      mode: 'mock',
      simulated: true,
    });
  });

  // --- /api/restaurant ---
  const getOwnedRestaurant = (ownerId: number) =>
    db.prepare('SELECT * FROM restaurants WHERE owner_id = ?').get(ownerId) as SqlRow | undefined;

  app.get('/api/restaurant/dashboard', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'No restaurant profile found for this account' });
      return;
    }
    const restId = Number(restRow.id);
    const restaurant = mapRestaurant(restRow, true);
    const orderRows = db
      .prepare(
        `SELECT o.*, u.full_name AS customer_name, r.name AS restaurant_name, r.address AS restaurant_address
         FROM orders o
         JOIN users u ON u.id = o.customer_id
         JOIN restaurants r ON r.id = o.restaurant_id
         WHERE o.restaurant_id = ?
         ORDER BY o.created_at DESC, o.id DESC`
      )
      .all(restId) as SqlRow[];
    const orders = orderRows.map(mapOrder);

    const allStatuses: OrderStatus[] = [
      'PLACED',
      'ACCEPTED',
      'PREPARING',
      'READY_FOR_PICKUP',
      'PICKED_UP',
      'DELIVERED',
      'REJECTED',
    ];
    const stats = {
      totalOrders: orders.length,
      pendingOrders: orders.filter((o) => o.status === 'PLACED').length,
      acceptedOrders: orders.filter((o) =>
        ['ACCEPTED', 'PREPARING', 'READY_FOR_PICKUP', 'PICKED_UP'].includes(o.status)
      ).length,
      completedOrders: orders.filter((o) => o.status === 'DELIVERED').length,
      rejectedOrders: orders.filter((o) => o.status === 'REJECTED').length,
      totalRevenue: Number(
        orders
          .filter((o) => !['REJECTED', 'CANCELLED'].includes(o.status))
          .reduce((sum, o) => sum + o.subtotal, 0)
          .toFixed(2)
      ),
      menuItemCount: (restaurant.menuItems as unknown[]).length,
      statusBreakdown: allStatuses.map((status) => ({
        status,
        count: orders.filter((o) => o.status === status).length,
      })),
    };

    res.json({ restaurant, stats, orders });
  });

  app.put('/api/restaurant/profile', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const id = Number(restRow.id);
    const name = typeof req.body?.name === 'string' && req.body.name.trim() ? req.body.name.trim() : String(restRow.name);
    const conflict = db.prepare('SELECT id FROM restaurants WHERE name = ? AND id != ?').get(name, id);
    if (conflict) {
      res.status(409).json({ error: 'Another restaurant already uses this name' });
      return;
    }
    const cuisine = typeof req.body?.cuisine === 'string' && req.body.cuisine.trim() ? req.body.cuisine.trim() : String(restRow.cuisine);
    const cuisineOrigin =
      typeof req.body?.cuisineOrigin === 'string' && ['INDIAN', 'INTERNATIONAL'].includes(req.body.cuisineOrigin.toUpperCase())
        ? req.body.cuisineOrigin.toUpperCase()
        : String(restRow.cuisine_origin || 'INDIAN');
    const region = typeof req.body?.region === 'string' && req.body.region.trim() ? req.body.region.trim() : String(restRow.region || cuisine);
    const countryOrState =
      typeof req.body?.countryOrState === 'string' && req.body.countryOrState.trim()
        ? req.body.countryOrState.trim()
        : String(restRow.country_or_state || 'India');
    const description = typeof req.body?.description === 'string' ? req.body.description.trim() : String(restRow.description);
    const address = typeof req.body?.address === 'string' && req.body.address.trim() ? req.body.address.trim() : String(restRow.address);
    const phone = typeof req.body?.phone === 'string' ? req.body.phone.trim() : String(restRow.phone);
    const deliveryTimeMins = req.body?.deliveryTimeMins !== undefined ? Math.max(5, Math.min(180, Number(req.body.deliveryTimeMins) || 30)) : Number(restRow.delivery_time_mins);
    const isOpen = req.body?.isOpen !== undefined ? (req.body.isOpen ? 1 : 0) : Number(restRow.is_open);
    const timezone = typeof req.body?.timezone === 'string' && req.body.timezone.trim() ? req.body.timezone.trim() : String(restRow.timezone || 'Asia/Kolkata');
    const openTime = typeof req.body?.openTime === 'string' && req.body.openTime.trim() ? req.body.openTime.trim() : String(restRow.open_time || '07:00');
    const closeTime = typeof req.body?.closeTime === 'string' && req.body.closeTime.trim() ? req.body.closeTime.trim() : String(restRow.close_time || '23:00');
    if (!isValidTimeHHMM(openTime) || !isValidTimeHHMM(closeTime)) {
      res.status(400).json({ error: 'Operating hours must use HH:MM (24-hour) format' });
      return;
    }
    const operatingDays = req.body?.operatingDays !== undefined ? parseDays(req.body.operatingDays).join(',') : String(restRow.operating_days || 'mon,tue,wed,thu,fri,sat,sun');

    db.prepare(
      `UPDATE restaurants SET name = ?, cuisine = ?, cuisine_origin = ?, region = ?, country_or_state = ?, description = ?, address = ?, phone = ?, delivery_time_mins = ?, is_open = ?, timezone = ?, open_time = ?, close_time = ?, operating_days = ? WHERE id = ?`
    ).run(name, cuisine, cuisineOrigin, region, countryOrState, description, address, phone, deliveryTimeMins, isOpen, timezone, openTime, closeTime, operatingDays, id);

    const updated = db.prepare('SELECT * FROM restaurants WHERE id = ?').get(id) as SqlRow;
    res.json({ restaurant: mapRestaurant(updated, true) });
  });

  app.get('/api/restaurant/menu', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const items = db
      .prepare(
        `SELECT m.*, r.name AS restaurant_name FROM menu_items m
         JOIN restaurants r ON r.id = m.restaurant_id
         WHERE m.restaurant_id = ? ORDER BY m.category ASC, m.name ASC`
      )
      .all(Number(restRow.id)) as SqlRow[];
    res.json({ items: items.map(mapMenuItem) });
  });

  app.post('/api/restaurant/menu', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const parsed = menuItemSchema.safeParse(req.body);
    if (!parsed.success) {
      res.status(400).json({ error: parsed.error.issues[0]?.message || 'Invalid menu item' });
      return;
    }
    const restId = Number(restRow.id);
    const dup = db
      .prepare('SELECT id FROM menu_items WHERE restaurant_id = ? AND name = ?')
      .get(restId, parsed.data.name);
    if (dup) {
      res.status(409).json({ error: 'A menu item with this name already exists in your menu' });
      return;
    }
    const tagsRaw = parsed.data.tags;
    const tagsStr = Array.isArray(tagsRaw)
      ? tagsRaw.map((t) => String(t).trim()).filter(Boolean).join(',')
      : String(tagsRaw || '');
    const rawSched = parsed.data.availabilitySchedule;
    const scheduleJson =
      rawSched === undefined || rawSched === null || rawSched === ''
        ? ''
        : JSON.stringify(parseAvailabilitySchedule(rawSched as string));

    const result = db
      .prepare(
        `INSERT INTO menu_items (restaurant_id, name, category, cuisine, cuisine_origin, region, spice_level, portion_info, tags, is_trending, description, ingredients, price, image_url, is_veg, is_available, availability_schedule, prep_minutes, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
      )
      .run(
        restId,
        parsed.data.name,
        parsed.data.category,
        parsed.data.cuisine || String(restRow.cuisine || 'Indian'),
        parsed.data.cuisineOrigin || String(restRow.cuisine_origin || 'INDIAN'),
        parsed.data.region || String(restRow.region || restRow.cuisine || 'North Indian'),
        parsed.data.spiceLevel || 'Medium',
        parsed.data.portionInfo || 'Serves 1',
        tagsStr,
        parsed.data.isTrending ? 1 : 0,
        parsed.data.description || '',
        parsed.data.ingredients || '',
        Number(parsed.data.price.toFixed(2)),
        parsed.data.imageUrl !== undefined ? parsed.data.imageUrl : '',
        parsed.data.isVeg ? 1 : 0,
        parsed.data.isAvailable === false ? 0 : 1,
        scheduleJson,
        parsed.data.prepMinutes || 20,
        new Date().toISOString()
      );
    const row = db
      .prepare(
        `SELECT m.*, r.name AS restaurant_name, r.rating AS restaurant_rating,
                r.is_open AS restaurant_is_open, r.timezone AS restaurant_timezone,
                r.open_time AS restaurant_open_time, r.close_time AS restaurant_close_time,
                r.operating_days AS restaurant_operating_days
         FROM menu_items m JOIN restaurants r ON r.id = m.restaurant_id WHERE m.id = ?`
      )
      .get(Number(result.lastInsertRowid)) as SqlRow;
    res.status(201).json({ item: mapMenuItem(row) });
  });

  app.put('/api/restaurant/menu/:itemId', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const itemId = Number(req.params.itemId);
    const existing = db.prepare('SELECT * FROM menu_items WHERE id = ?').get(itemId) as SqlRow | undefined;
    if (!existing) {
      res.status(404).json({ error: 'Menu item not found' });
      return;
    }
    if (Number(existing.restaurant_id) !== Number(restRow.id)) {
      res.status(403).json({ error: "You cannot modify another restaurant's menu item" });
      return;
    }
    const name = typeof req.body?.name === 'string' && req.body.name.trim() ? req.body.name.trim() : String(existing.name);
    const dup = db
      .prepare('SELECT id FROM menu_items WHERE restaurant_id = ? AND name = ? AND id != ?')
      .get(Number(restRow.id), name, itemId);
    if (dup) {
      res.status(409).json({ error: 'Another item on your menu already uses this name' });
      return;
    }
    const category = typeof req.body?.category === 'string' && req.body.category.trim() ? req.body.category.trim() : String(existing.category);
    const cuisine = typeof req.body?.cuisine === 'string' && req.body.cuisine.trim() ? req.body.cuisine.trim() : String(existing.cuisine || 'Indian');
    const cuisineOrigin =
      typeof req.body?.cuisineOrigin === 'string' && ['INDIAN', 'INTERNATIONAL'].includes(req.body.cuisineOrigin.toUpperCase())
        ? req.body.cuisineOrigin.toUpperCase()
        : String(existing.cuisine_origin || 'INDIAN');
    const region = typeof req.body?.region === 'string' && req.body.region.trim() ? req.body.region.trim() : String(existing.region || 'North Indian');
    const spiceLevel = typeof req.body?.spiceLevel === 'string' && req.body.spiceLevel.trim() ? req.body.spiceLevel.trim() : String(existing.spice_level || 'Medium');
    const portionInfo = typeof req.body?.portionInfo === 'string' && req.body.portionInfo.trim() ? req.body.portionInfo.trim() : String(existing.portion_info || 'Serves 1');
    const tags =
      req.body?.tags !== undefined
        ? Array.isArray(req.body.tags)
          ? req.body.tags.map((t: unknown) => String(t).trim()).filter(Boolean).join(',')
          : String(req.body.tags)
        : String(existing.tags || '');
    const isTrending = req.body?.isTrending !== undefined ? (req.body.isTrending ? 1 : 0) : Number(existing.is_trending || 0);
    const imageUrl = typeof req.body?.imageUrl === 'string' ? req.body.imageUrl.trim() : String(existing.image_url || '');
    const description = typeof req.body?.description === 'string' ? req.body.description.trim() : String(existing.description);
    const ingredients = typeof req.body?.ingredients === 'string' ? req.body.ingredients.trim() : String(existing.ingredients || '');
    const price = req.body?.price !== undefined ? Number(req.body.price) : Number(existing.price);
    if (!Number.isFinite(price) || price <= 0) {
      res.status(400).json({ error: 'Price must be greater than zero' });
      return;
    }
    const isVeg = req.body?.isVeg !== undefined ? (req.body.isVeg ? 1 : 0) : Number(existing.is_veg);
    const isAvailable = req.body?.isAvailable !== undefined ? (req.body.isAvailable ? 1 : 0) : Number(existing.is_available);
    const availabilitySchedule =
      req.body?.availabilitySchedule !== undefined
        ? req.body.availabilitySchedule === null || req.body.availabilitySchedule === ''
          ? ''
          : JSON.stringify(parseAvailabilitySchedule(req.body.availabilitySchedule))
        : String(existing.availability_schedule || '');
    const prepMinutes = req.body?.prepMinutes !== undefined ? Math.max(1, Math.min(180, Number(req.body.prepMinutes) || 20)) : Number(existing.prep_minutes);

    db.prepare(
      `UPDATE menu_items SET name = ?, category = ?, cuisine = ?, cuisine_origin = ?, region = ?, spice_level = ?, portion_info = ?, tags = ?, is_trending = ?, description = ?, ingredients = ?, price = ?, image_url = ?, is_veg = ?, is_available = ?, availability_schedule = ?, prep_minutes = ? WHERE id = ?`
    ).run(name, category, cuisine, cuisineOrigin, region, spiceLevel, portionInfo, tags, isTrending, description, ingredients, Number(price.toFixed(2)), imageUrl, isVeg, isAvailable, availabilitySchedule, prepMinutes, itemId);

    const row = db
      .prepare(
        `SELECT m.*, r.name AS restaurant_name, r.rating AS restaurant_rating,
                r.is_open AS restaurant_is_open, r.timezone AS restaurant_timezone,
                r.open_time AS restaurant_open_time, r.close_time AS restaurant_close_time,
                r.operating_days AS restaurant_operating_days
         FROM menu_items m JOIN restaurants r ON r.id = m.restaurant_id WHERE m.id = ?`
      )
      .get(itemId) as SqlRow;
    res.json({ item: mapMenuItem(row) });
  });

  app.delete('/api/restaurant/menu/:itemId', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const itemId = Number(req.params.itemId);
    const existing = db.prepare('SELECT * FROM menu_items WHERE id = ?').get(itemId) as SqlRow | undefined;
    if (!existing) {
      res.status(404).json({ error: 'Menu item not found' });
      return;
    }
    if (Number(existing.restaurant_id) !== Number(restRow.id)) {
      res.status(403).json({ error: "You cannot delete another restaurant's menu item" });
      return;
    }
    db.prepare('DELETE FROM menu_items WHERE id = ?').run(itemId);
    res.json({ message: 'Menu item deleted' });
  });

  app.get('/api/restaurant/orders', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const orderRows = db
      .prepare(
        `SELECT o.*, u.full_name AS customer_name, r.name AS restaurant_name, r.address AS restaurant_address
         FROM orders o JOIN users u ON u.id = o.customer_id JOIN restaurants r ON r.id = o.restaurant_id
         WHERE o.restaurant_id = ? ORDER BY o.created_at DESC, o.id DESC`
      )
      .all(Number(restRow.id)) as SqlRow[];
    res.json({ orders: orderRows.map(mapOrder) });
  });

  app.patch('/api/restaurant/orders/:orderId/status', requireAuth(['RESTAURANT']), (req: AuthedRequest, res: Response) => {
    const restRow = getOwnedRestaurant(req.authUser!.id);
    if (!restRow) {
      res.status(404).json({ error: 'Restaurant profile not found' });
      return;
    }
    const orderId = Number(req.params.orderId);
    const orderRow = getOrderWithJoins(orderId);
    if (!orderRow) {
      res.status(404).json({ error: 'Order not found' });
      return;
    }
    if (Number(orderRow.restaurant_id) !== Number(restRow.id)) {
      res.status(403).json({ error: "You cannot update another restaurant's order" });
      return;
    }
    const target = String(req.body?.status || '').trim().toUpperCase();
    const allowed = RESTAURANT_TRANSITIONS[String(orderRow.status)] || [];
    if (!allowed.includes(target)) {
      res.status(400).json({ error: `Cannot transition order from ${String(orderRow.status)} to ${target}` });
      return;
    }
    db.prepare('UPDATE orders SET status = ?, updated_at = ? WHERE id = ?').run(
      target,
      new Date().toISOString(),
      orderId
    );
    const updatedOrder = mapOrder(getOrderWithJoins(orderId)!);
    recordLifecycleNotifications(target, updatedOrder);
    res.json({ order: updatedOrder });
  });

  // --- /api/delivery ---
  const getAvailableOrders = () => {
    const rows = db
      .prepare(
        `SELECT o.*, u.full_name AS customer_name, r.name AS restaurant_name, r.address AS restaurant_address
         FROM orders o
         JOIN users u ON u.id = o.customer_id
         JOIN restaurants r ON r.id = o.restaurant_id
         LEFT JOIN deliveries d ON d.order_id = o.id
         WHERE o.status = 'READY_FOR_PICKUP' AND d.id IS NULL
         ORDER BY o.updated_at ASC`
      )
      .all() as SqlRow[];
    return rows.map(mapOrder);
  };

  app.get('/api/delivery/dashboard', requireAuth(['DELIVERY_PARTNER']), (req: AuthedRequest, res: Response) => {
    const partnerId = req.authUser!.id;
    const availableOrders = getAvailableOrders();
    const assignmentRows = db
      .prepare(
        `SELECT d.*, u.full_name AS partner_name, u.phone AS partner_phone
         FROM deliveries d LEFT JOIN users u ON u.id = d.partner_id
         WHERE d.partner_id = ? ORDER BY d.assigned_at DESC, d.id DESC`
      )
      .all(partnerId) as SqlRow[];

    const assignments = assignmentRows.map((row) => ({
      ...mapDelivery(row),
      order: mapOrder(getOrderWithJoins(Number(row.order_id))!),
    }));

    const activeDeliveries = assignments.filter((a) =>
      ['ASSIGNED', 'PICKED_UP'].includes(a.status)
    ).length;
    const completedDeliveries = assignments.filter((a) => a.status === 'DELIVERED').length;

    res.json({
      stats: {
        availableCount: availableOrders.length,
        activeDeliveries,
        completedDeliveries,
        estimatedEarnings: Number((completedDeliveries * DELIVERY_PAYOUT).toFixed(2)),
        breakdown: [
          { status: 'Available', count: availableOrders.length },
          { status: 'Active', count: activeDeliveries },
          { status: 'Completed', count: completedDeliveries },
        ],
      },
      availableOrders,
      assignments,
    });
  });

  app.get('/api/delivery/available', requireAuth(['DELIVERY_PARTNER']), (_req: AuthedRequest, res: Response) => {
    res.json({ orders: getAvailableOrders() });
  });

  app.post('/api/delivery/orders/:orderId/accept', requireAuth(['DELIVERY_PARTNER']), (req: AuthedRequest, res: Response) => {
    const orderId = Number(req.params.orderId);
    const orderRow = getOrderWithJoins(orderId);
    if (!orderRow) {
      res.status(404).json({ error: 'Order not found' });
      return;
    }
    if (String(orderRow.status) !== 'READY_FOR_PICKUP') {
      res.status(400).json({ error: 'Only orders marked READY_FOR_PICKUP can be accepted' });
      return;
    }
    const existing = db.prepare('SELECT id FROM deliveries WHERE order_id = ?').get(orderId);
    if (existing) {
      res.status(409).json({ error: 'This delivery has already been claimed by another partner' });
      return;
    }
    const now = new Date().toISOString();
    const result = db
      .prepare(
        `INSERT INTO deliveries (order_id, partner_id, status, pickup_address, dropoff_address, assigned_at)
         VALUES (?, ?, 'ASSIGNED', ?, ?, ?)`
      )
      .run(
        orderId,
        req.authUser!.id,
        String(orderRow.restaurant_address || ''),
        String(orderRow.delivery_address),
        now
      );
    const delRow = db
      .prepare(
        `SELECT d.*, u.full_name AS partner_name, u.phone AS partner_phone
         FROM deliveries d LEFT JOIN users u ON u.id = d.partner_id WHERE d.id = ?`
      )
      .get(Number(result.lastInsertRowid)) as SqlRow;
    const updatedOrder = mapOrder(getOrderWithJoins(orderId)!);
    recordLifecycleNotifications('ASSIGNED', updatedOrder);
    res.status(201).json({ delivery: mapDelivery(delRow), order: updatedOrder });
  });

  app.patch('/api/delivery/assignments/:deliveryId/pickup', requireAuth(['DELIVERY_PARTNER']), (req: AuthedRequest, res: Response) => {
    const delId = Number(req.params.deliveryId);
    const delRow = db.prepare('SELECT * FROM deliveries WHERE id = ?').get(delId) as SqlRow | undefined;
    if (!delRow) {
      res.status(404).json({ error: 'Delivery assignment not found' });
      return;
    }
    if (Number(delRow.partner_id) !== req.authUser!.id) {
      res.status(403).json({ error: "You cannot update another partner's delivery" });
      return;
    }
    if (String(delRow.status) !== 'ASSIGNED') {
      res.status(400).json({ error: `Cannot mark delivery picked up from status ${String(delRow.status)}` });
      return;
    }
    const now = new Date().toISOString();
    db.prepare(`UPDATE deliveries SET status = 'PICKED_UP', picked_up_at = ? WHERE id = ?`).run(now, delId);
    db.prepare(`UPDATE orders SET status = 'PICKED_UP', updated_at = ? WHERE id = ?`).run(now, Number(delRow.order_id));

    const updatedDel = db
      .prepare(
        `SELECT d.*, u.full_name AS partner_name, u.phone AS partner_phone
         FROM deliveries d LEFT JOIN users u ON u.id = d.partner_id WHERE d.id = ?`
      )
      .get(delId) as SqlRow;
    const updatedOrder = mapOrder(getOrderWithJoins(Number(delRow.order_id))!);
    recordLifecycleNotifications('PICKED_UP', updatedOrder);
    res.json({ delivery: mapDelivery(updatedDel), order: updatedOrder });
  });

  app.patch('/api/delivery/assignments/:deliveryId/deliver', requireAuth(['DELIVERY_PARTNER']), (req: AuthedRequest, res: Response) => {
    const delId = Number(req.params.deliveryId);
    const delRow = db.prepare('SELECT * FROM deliveries WHERE id = ?').get(delId) as SqlRow | undefined;
    if (!delRow) {
      res.status(404).json({ error: 'Delivery assignment not found' });
      return;
    }
    if (Number(delRow.partner_id) !== req.authUser!.id) {
      res.status(403).json({ error: "You cannot update another partner's delivery" });
      return;
    }
    if (String(delRow.status) !== 'PICKED_UP') {
      res.status(400).json({ error: 'Delivery must be picked up before marking delivered' });
      return;
    }
    const now = new Date().toISOString();
    db.prepare(`UPDATE deliveries SET status = 'DELIVERED', delivered_at = ? WHERE id = ?`).run(now, delId);
    db.prepare(`UPDATE orders SET status = 'DELIVERED', updated_at = ? WHERE id = ?`).run(now, Number(delRow.order_id));

    const updatedDel = db
      .prepare(
        `SELECT d.*, u.full_name AS partner_name, u.phone AS partner_phone
         FROM deliveries d LEFT JOIN users u ON u.id = d.partner_id WHERE d.id = ?`
      )
      .get(delId) as SqlRow;
    const updatedOrder = mapOrder(getOrderWithJoins(Number(delRow.order_id))!);
    recordLifecycleNotifications('DELIVERED', updatedOrder);
    res.json({ delivery: mapDelivery(updatedDel), order: updatedOrder });
  });

  app.use('/api', (_req: Request, res: Response) => {
    res.status(404).json({ error: 'API route not found' });
  });

  app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
    console.error('Server error:', err.message);
    res.status(500).json({ error: 'An unexpected server error occurred' });
  });

  const isProd = process.env.NODE_ENV === 'production';
  if (!isProd) {
    const vite = await createViteServer({
      root: FRONTEND_ROOT,
      configFile: path.join(FRONTEND_ROOT, 'vite.config.ts'),
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(FRONTEND_ROOT, 'dist');
    app.use(express.static(distPath));
    app.use(async (req: Request, res: Response, next: NextFunction) => {
      if (req.method !== 'GET' || req.path.startsWith('/api')) {
        next();
        return;
      }
      try {
        const html = await fs.readFile(path.join(distPath, 'index.html'), 'utf-8');
        res.status(200).set({ 'Content-Type': 'text/html' }).end(html);
      } catch (error) {
        next(error);
      }
    });
  }

  const port = Number(process.env.PORT) || 3000;
  app.listen(port, '0.0.0.0', () => {
    console.log(`Next-Gen Online Food preview server listening on http://0.0.0.0:${port}`);
  });
}

startServer().catch((error) => {
  console.error('Failed to start server:', error);
  process.exit(1);
});
