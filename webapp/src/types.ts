export interface TelegramWebApp {
  initData: string;
  initDataUnsafe?: {
    user?: {
      id: number;
      first_name?: string;
      last_name?: string;
      username?: string;
      photo_url?: string;
    };
  };
  ready: () => void;
  expand: () => void;
  BackButton?: {
    show: () => void;
    hide: () => void;
    onClick: (cb: () => void) => void;
    offClick: (cb: () => void) => void;
  };
  openInvoice?: (url: string, callback?: (status: string) => void) => void;
  openLink?: (url: string) => void;
  HapticFeedback?: {
    impactOccurred: (style: "light" | "medium" | "heavy") => void;
    notificationOccurred: (type: "success" | "warning" | "error") => void;
  };
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp;
    };
  }
}

export interface BootstrapData {
  user: {
    id: number;
    telegram_id: number;
    username: string | null;
    first_name: string | null;
    last_name: string | null;
    city: string | null;
    avatar_url: string | null;
    notifications_enabled: boolean;
    created_at: string;
  };
  support_username: string;
  top_cities: string[];
  tariff: {
    name: string;
    description: string;
    stars_price: number;
    rub_reference_price: number;
    check_interval_seconds: number;
  };
  legal: {
    privacy_url: string;
    terms_url: string;
  };
}

export interface EventOffer {
  id: number;
  category: string;
  sector: string | null;
  price_rub: number;
  quantity_available: number;
  is_adjacent_available: boolean | null;
  buy_url: string;
}

export interface EventItem {
  id: number;
  source_code: string | null;
  source_name: string | null;
  title: string;
  artist_or_organizer: string | null;
  description: string | null;
  image_url: string | null;
  official_url: string;
  city: string | null;
  venue_name: string | null;
  venue_address: string | null;
  starts_at: string | null;
  min_price_rub: number | null;
  has_available_tickets: boolean;
  supports_categories: boolean;
  supports_sectors: boolean;
  supports_adjacent: boolean;
  last_checked_at: string | null;
  last_check_error: string | null;
  offers: EventOffer[];
}

export interface TrackingItem {
  id: number;
  event_id: number;
  event_title: string;
  event_city: string | null;
  event_image_url: string | null;
  event_starts_at: string | null;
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
    adjacent_only: boolean;
  } | null;
}

export interface CabinetData {
  notifications: Array<{ id: number; title: string; delivered: boolean; sent_at: string }>;
  payments: Array<{ id: number; amount_stars: number; status: string; created_at: string }>;
  support_tickets: Array<{
    id: number;
    message: string;
    admin_reply: string | null;
    status: string;
    created_at: string;
  }>;
}
