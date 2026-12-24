export interface AuthResponse {
  access_token: string;
  email: string;
  full_name: string;
  role: string;
}

export interface DashboardStats {
  total_users: number;
  active_trackings: number;
  total_events: number;
  paid_orders: number;
  refunded_orders: number;
  revenue_stars: number;
  revenue_rub_equivalent: number;
  conversion_bot_to_check: number;
  conversion_check_to_payment: number;
  open_support_tickets: number;
  error_trackings: number;
  recent_logs: Array<{ id: number; level: string; component: string; message: string; created_at: string }>;
}

export interface UserItem {
  id: number;
  telegram_id: number;
  username: string | null;
  first_name: string | null;
  last_name: string | null;
  city: string | null;
  notifications_enabled: boolean;
  marketing_opt_in: boolean;
  is_blocked: boolean;
  created_at: string;
  last_active_at: string;
  trackings_count: number;
  payments_total_stars: number;
}

export interface EventItem {
  id: number;
  source_id: number;
  source_code: string | null;
  external_id: string;
  title: string;
  artist_or_organizer: string | null;
  city: string | null;
  venue_name: string | null;
  image_url: string | null;
  official_url: string;
  starts_at: string | null;
  min_price_rub: number | null;
  has_available_tickets: boolean;
  is_popular: boolean;
  last_checked_at: string | null;
  last_check_error: string | null;
}

export interface TrackingTaskItem {
  id: number;
  user_id: number;
  user_telegram_id: number | null;
  event_id: number;
  event_title: string | null;
  status: string;
  price_stars_snapshot: number;
  notifications_sent_count: number;
  last_checked_at: string | null;
  last_error: string | null;
  created_at: string;
  filters: {
    quantity: number;
    max_price_per_ticket: number | null;
    category: string | null;
    sector: string | null;
    adjacent_only: boolean;
  } | null;
}

export interface PaymentItem {
  id: number;
  user_id: number;
  user_telegram_id: number | null;
  tracking_task_id: number;
  currency: string;
  amount_stars: number;
  rub_equivalent: number;
  status: string;
  telegram_payment_charge_id: string | null;
  paid_at: string | null;
  created_at: string;
}

export interface TariffItem {
  id: number;
  code: string;
  name: string;
  description: string;
  stars_price: number;
  rub_reference_price: number;
  check_interval_seconds: number;
  is_active: boolean;
}

export interface SourceItem {
  id: number;
  code: string;
  name: string;
  base_url: string;
  priority: number;
  is_enabled: boolean;
  requires_partner_api: boolean;
  check_interval_seconds: number;
  health_status: string;
  last_checked_at: string | null;
  last_error: string | null;
  notes: string | null;
}

export interface BroadcastItem {
  id: number;
  title: string;
  message: string;
  status: string;
  recipients_count: number;
  sent_count: number;
  failed_count: number;
  created_at: string;
  sent_at: string | null;
}

export interface SupportItem {
  id: number;
  user_id: number;
  user_telegram_id: number | null;
  username: string | null;
  subject: string;
  message: string;
  admin_reply: string | null;
  status: string;
  created_at: string;
}

export interface PromoCodeItem {
  id: number;
  code: string;
  discount_percent: number;
  max_uses: number | null;
  used_count: number;
  valid_until: string | null;
  is_active: boolean;
}

export interface AnalyticsReport {
  funnel: Array<{ event_name: string; label: string; count: number }>;
  traffic: Array<{
    utm_source: string;
    utm_campaign: string;
    users_count: number;
    paid_users_count: number;
    revenue_stars: number;
    revenue_rub_equivalent: number;
    arpu_stars: number;
  }>;
  summary: {
    avg_check_stars: number;
    avg_check_rub: number;
    arpu_stars: number;
    refund_rate_pct: number;
    repeat_purchases: number;
  };
}
