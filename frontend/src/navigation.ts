import {
  Activity,
  BarChart3,
  CreditCard,
  Gift,
  LayoutDashboard,
  Megaphone,
  MessageSquare,
  Plug,
  Tag,
  Ticket,
  Users,
  type LucideIcon,
} from "lucide-react";

export type SectionKey =
  | "dashboard"
  | "users"
  | "events"
  | "monitoring"
  | "payments"
  | "tariffs"
  | "sources"
  | "broadcasts"
  | "support"
  | "promocodes"
  | "analytics";

export interface NavItem {
  key: SectionKey;
  label: string;
  title: string;
  description: string;
  icon: LucideIcon;
  group: "main" | "ops" | "growth";
}

export const NAV_GROUPS: Array<{ key: NavItem["group"]; label: string }> = [
  { key: "main", label: "Основное" },
  { key: "ops", label: "Операции" },
  { key: "growth", label: "Маркетинг и настройки" },
];

export const NAV_ITEMS: NavItem[] = [
  {
    key: "dashboard",
    label: "Дашборд",
    title: "Дашборд",
    description: "Ключевые показатели сервиса, выручка, графики и журнал событий",
    icon: LayoutDashboard,
    group: "main",
  },
  {
    key: "analytics",
    label: "Аналитика",
    title: "Аналитика воронки",
    description: "14 событий воронки продаж и атрибуция источников трафика (UTM / ref)",
    icon: BarChart3,
    group: "main",
  },
  {
    key: "users",
    label: "Пользователи",
    title: "Пользователи",
    description: "Управление аккаунтами пользователей Telegram-бота",
    icon: Users,
    group: "ops",
  },
  {
    key: "events",
    label: "Мероприятия",
    title: "Мероприятия",
    description: "База мероприятий, популярные позиции и эмуляция появления билетов",
    icon: Ticket,
    group: "ops",
  },
  {
    key: "monitoring",
    label: "Мониторинг",
    title: "Мониторинг",
    description: "Активные задачи отслеживания, фильтры и ошибки источников",
    icon: Activity,
    group: "ops",
  },
  {
    key: "payments",
    label: "Платежи",
    title: "Платежи",
    description: "История транзакций Telegram Stars и оформление возвратов",
    icon: CreditCard,
    group: "ops",
  },
  {
    key: "support",
    label: "Поддержка",
    title: "Поддержка",
    description: "Обращения пользователей из Telegram-бота и Mini App",
    icon: MessageSquare,
    group: "ops",
  },
  {
    key: "tariffs",
    label: "Тарифы",
    title: "Тарифы",
    description: "Стоимость мониторинга в Telegram Stars и интервал проверки",
    icon: Tag,
    group: "growth",
  },
  {
    key: "sources",
    label: "Источники",
    title: "Источники данных",
    description: "Статус интеграций билетных операторов и доступность API",
    icon: Plug,
    group: "growth",
  },
  {
    key: "broadcasts",
    label: "Рассылки",
    title: "Рассылки",
    description: "Отправка согласованных уведомлений пользователям",
    icon: Megaphone,
    group: "growth",
  },
  {
    key: "promocodes",
    label: "Промокоды",
    title: "Промокоды",
    description: "Создание и управление скидками на оплату мониторинга",
    icon: Gift,
    group: "growth",
  },
];
