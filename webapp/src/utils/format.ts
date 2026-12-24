export const STATUS_META: Record<
  string,
  { label: string; variant: "success" | "warning" | "destructive" | "default" | "secondary"; dot: string }
> = {
  pending_payment: { label: "Ожидает оплаты", variant: "warning", dot: "bg-amber-400" },
  active: { label: "Активен", variant: "success", dot: "bg-emerald-400" },
  tickets_found: { label: "Билеты найдены", variant: "success", dot: "bg-emerald-400" },
  paused: { label: "На паузе", variant: "warning", dot: "bg-amber-400" },
  source_error: { label: "Ошибка источника", variant: "destructive", dot: "bg-red-400" },
  completed: { label: "Завершён", variant: "secondary", dot: "bg-zinc-400" },
  refunded: { label: "Возврат", variant: "destructive", dot: "bg-red-400" },
};

export const PAYMENT_STATUS_RU: Record<
  string,
  { label: string; variant: "success" | "warning" | "destructive" | "secondary" }
> = {
  pending: { label: "Ожидает", variant: "warning" },
  paid: { label: "Оплачен", variant: "success" },
  failed: { label: "Ошибка", variant: "destructive" },
  refunded: { label: "Возврат", variant: "secondary" },
};

export const SUPPORT_STATUS_RU: Record<string, { label: string; variant: "warning" | "success" | "secondary" }> = {
  open: { label: "Открыто", variant: "warning" },
  in_progress: { label: "В работе", variant: "secondary" },
  closed: { label: "Закрыто", variant: "success" },
};

export function formatDate(iso: string | null): string {
  if (!iso) return "Дата уточняется";
  return new Date(iso).toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" });
}

export function formatShortDate(iso: string | null): string {
  if (!iso) return "Дата уточняется";
  return new Date(iso).toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
}

export function formatTime(iso: string | null): string {
  if (!iso) return "";
  return new Date(iso).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
}

export function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return `${d.toLocaleDateString("ru-RU", { day: "numeric", month: "short" })}, ${d.toLocaleTimeString("ru-RU", {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
}

export function formatRub(val: number | null | undefined): string {
  if (val === null || val === undefined) return "—";
  return `${val.toLocaleString("ru-RU")} ₽`;
}

export function daysUntil(iso: string | null): string | null {
  if (!iso) return null;
  const diffMs = new Date(iso).getTime() - Date.now();
  const days = Math.ceil(diffMs / (1000 * 60 * 60 * 24));
  if (days < 0) return "Прошло";
  if (days === 0) return "Сегодня";
  if (days === 1) return "Завтра";
  return `Через ${days} дн.`;
}
