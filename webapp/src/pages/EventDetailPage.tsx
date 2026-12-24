import {
  ArrowLeft,
  BellRing,
  Calendar,
  Clock,
  ExternalLink,
  Heart,
  MapPin,
  RefreshCw,
  Share2,
  ShieldCheck,
  Ticket,
} from "lucide-react";
import { motion } from "framer-motion";
import type { EventItem } from "@/types";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EventCard } from "@/components/EventCard";
import { daysUntil, formatDate, formatDateTime, formatRub, formatTime } from "@/utils/format";

interface EventDetailPageProps {
  event: EventItem;
  relatedEvents: EventItem[];
  checkIntervalSeconds: number;
  isFavorite: boolean;
  rechecking: boolean;
  onBack: () => void;
  onToggleFavorite: (id: number) => void;
  onShare: (event: EventItem) => void;
  onRecheck: (event: EventItem) => void;
  onConfigure: () => void;
  onOpenExternal: (url: string) => void;
  onSelectRelated: (event: EventItem) => void;
}

export function EventDetailPage({
  event,
  relatedEvents,
  checkIntervalSeconds,
  isFavorite,
  rechecking,
  onBack,
  onToggleFavorite,
  onShare,
  onRecheck,
  onConfigure,
  onOpenExternal,
  onSelectRelated,
}: EventDetailPageProps) {
  const countdown = daysUntil(event.starts_at);
  const timeStr = formatTime(event.starts_at);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 12 }}
      transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
      className="mx-auto min-h-dvh max-w-2xl pb-28"
    >
      {/* Sticky top bar */}
      <div className="sticky top-0 z-30 bg-background/80 backdrop-blur-xl">
        <div className="mx-auto flex h-14 max-w-2xl items-center justify-between px-4 sm:px-6">
          <motion.button
            type="button"
            whileTap={{ scale: 0.92 }}
            onClick={onBack}
            aria-label="Назад"
            className="flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-zinc-900/80 text-white transition hover:bg-zinc-800"
          >
            <ArrowLeft className="h-4 w-4" />
          </motion.button>

          <div className="flex items-center gap-2">
            <motion.button
              type="button"
              whileTap={{ scale: 0.92 }}
              onClick={() => onShare(event)}
              aria-label="Поделиться"
              className="flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-zinc-900/80 text-white transition hover:bg-zinc-800"
            >
              <Share2 className="h-4 w-4" />
            </motion.button>
            <motion.button
              type="button"
              whileTap={{ scale: 0.88 }}
              onClick={() => onToggleFavorite(event.id)}
              aria-label={isFavorite ? "Убрать из избранного" : "В избранное"}
              className="flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-zinc-900/80 text-white transition hover:bg-zinc-800"
            >
              <Heart className={cn("h-4 w-4 transition-colors", isFavorite && "fill-primary text-primary")} />
            </motion.button>
          </div>
        </div>
      </div>

      {/* Crisp poster card with subtle ambient glow */}
      <div className="px-4 pt-2 sm:px-6">
        <div className="relative">
          {event.image_url && (
            <img
              src={event.image_url}
              alt=""
              aria-hidden="true"
              className="pointer-events-none absolute inset-x-4 -bottom-2 h-full w-[calc(100%-2rem)] scale-95 rounded-2xl object-cover opacity-30 blur-3xl"
            />
          )}
          <div className="relative aspect-[16/10] w-full overflow-hidden rounded-2xl border border-white/10 bg-zinc-900 shadow-[0_18px_40px_rgba(0,0,0,0.45)]">
            {event.image_url ? (
              <img src={event.image_url} alt={event.title} className="h-full w-full object-cover" />
            ) : (
              <div className="flex h-full w-full items-center justify-center bg-zinc-900">
                <Ticket className="h-12 w-12 text-zinc-700" />
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Main vertical content */}
      <div className="space-y-6 px-4 pt-5 sm:px-6">
        {/* Status pills + Title & artist */}
        <div>
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <span
              className={cn(
                "inline-flex items-center rounded-full px-3 py-1 text-[12px] font-semibold",
                event.has_available_tickets
                  ? "border border-emerald-500/25 bg-emerald-500/15 text-emerald-300"
                  : "border border-white/10 bg-zinc-900 text-zinc-200"
              )}
            >
              {event.has_available_tickets ? "Билеты в продаже" : "Билетов сейчас нет"}
            </span>
            {countdown && (
              <span className="rounded-full border border-white/10 bg-zinc-900 px-3 py-1 text-[12px] font-medium text-zinc-300">
                {countdown}
              </span>
            )}
            {event.source_name && (
              <Badge variant="secondary" className="py-1 text-[12px]">
                {event.source_name}
              </Badge>
            )}
          </div>

          <h1 className="text-[26px] font-bold leading-tight tracking-tight text-white sm:text-3xl">
            {event.title}
          </h1>
          {event.artist_or_organizer && (
            <p className="mt-1.5 text-[15px] text-zinc-400">{event.artist_or_organizer}</p>
          )}
        </div>

        {/* Date & Venue tiles */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="flex items-start gap-3 rounded-2xl border border-white/[0.08] bg-zinc-900/70 p-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <Calendar className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[12px] font-medium uppercase tracking-wider text-zinc-500">Дата и время</div>
              <div className="mt-0.5 text-[15px] font-semibold text-zinc-100">
                {formatDate(event.starts_at)}
              </div>
              {timeStr && <div className="text-[13px] text-zinc-400">Начало в {timeStr}</div>}
            </div>
          </div>

          <div className="flex items-start gap-3 rounded-2xl border border-white/[0.08] bg-zinc-900/70 p-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <MapPin className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[12px] font-medium uppercase tracking-wider text-zinc-500">Площадка</div>
              <div className="mt-0.5 truncate text-[15px] font-semibold text-zinc-100">
                {event.venue_name || event.city || "Уточняется"}
              </div>
              <div className="truncate text-[13px] text-zinc-400">
                {[event.city, event.venue_address].filter(Boolean).join(" · ") || "Адрес уточняется"}
              </div>
            </div>
          </div>
        </div>

        {/* Price & check summary bar */}
        <Card className="flex flex-wrap items-center justify-between gap-3 p-4">
          <div className="min-w-0">
            <div className="text-[12px] font-medium uppercase tracking-wider text-zinc-500">Стоимость</div>
            <div className="mt-0.5 text-xl font-bold text-white tabular-nums">
              {event.min_price_rub ? `от ${formatRub(event.min_price_rub)}` : "Уточняется"}
            </div>
            {event.last_checked_at && (
              <div className="mt-1 flex items-center gap-1.5 text-[12px] text-zinc-400">
                <Clock className="h-3.5 w-3.5 shrink-0" />
                Проверено: {formatDateTime(event.last_checked_at)}
              </div>
            )}
          </div>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => onRecheck(event)}
            disabled={rechecking}
            className="h-9 shrink-0 rounded-full px-4 text-[13px]"
          >
            <RefreshCw className={cn("h-3.5 w-3.5", rechecking && "animate-spin")} />
            Проверить
          </Button>
        </Card>

        {/* Source error warning */}
        {event.last_check_error && (
          <Card className="border-red-500/25 bg-red-500/10 p-4 text-[14px] leading-relaxed text-red-200">
            Ошибка проверки источника: {event.last_check_error}. Это не означает, что билетов нет.
          </Card>
        )}

        {/* Offers / Sold-out block */}
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-[18px] font-bold tracking-tight">Наличие билетов</h2>
            {event.has_available_tickets && event.offers.length > 0 && (
              <span className="text-[13px] text-zinc-400 tabular-nums">
                {event.offers.length}{" "}
                {event.offers.length === 1 ? "вариант" : event.offers.length < 5 ? "варианта" : "вариантов"}
              </span>
            )}
          </div>

          {event.has_available_tickets && event.offers.length > 0 ? (
            <Card className="divide-y divide-white/[0.07] overflow-hidden">
              {event.offers.map((o) => (
                <div key={o.id} className="flex items-center justify-between gap-4 p-4">
                  <div className="min-w-0">
                    <div className="truncate text-[15px] font-semibold text-zinc-100">{o.category}</div>
                    <div className="mt-0.5 text-[13px] text-zinc-400">
                      {o.sector ? `${o.sector} · ` : ""}
                      Осталось {o.quantity_available} шт.
                      {o.is_adjacent_available ? " · есть рядом" : ""}
                    </div>
                  </div>
                  <div className="shrink-0 text-right">
                    <div className="text-[16px] font-bold text-emerald-400 tabular-nums">
                      {formatRub(o.price_rub)}
                    </div>
                  </div>
                </div>
              ))}
            </Card>
          ) : (
            <Card className="border-amber-500/20 bg-amber-500/10 p-5">
              <div className="text-[15px] font-semibold text-amber-100">Сейчас свободных мест нет</div>
              <p className="mt-1.5 text-[14px] leading-relaxed text-zinc-300">
                Билеты часто возвращаются при отмене брони, возвратах или открытии дополнительной квоты.
                Включите мониторинг — мы проверяем источник каждые {checkIntervalSeconds} сек.
              </p>
            </Card>
          )}
        </section>

        {/* Description */}
        <section className="space-y-2.5">
          <h2 className="text-[18px] font-bold tracking-tight">О мероприятии</h2>
          <p className="text-[15px] leading-relaxed text-zinc-300">
            {event.description ||
              "Подробное описание уточняется у организатора. Вы можете проверить актуальное наличие билетов или включить автоматический мониторинг."}
          </p>
        </section>

        {/* Trust badge */}
        <div className="flex items-center gap-2.5 rounded-2xl border border-white/[0.06] bg-zinc-900/50 px-4 py-3 text-[13px] text-zinc-400">
          <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>Официальный источник данных. Покупка происходит напрямую на сайте продавца.</span>
        </div>

        {/* Related events */}
        {relatedEvents.length > 0 && (
          <section className="pt-2">
            <h2 className="mb-4 text-[18px] font-bold tracking-tight">Похожие мероприятия</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {relatedEvents.slice(0, 2).map((rel, i) => (
                <EventCard
                  key={rel.id}
                  event={rel}
                  index={i}
                  isFavorite={false}
                  onToggleFavorite={onToggleFavorite}
                  onOpen={onSelectRelated}
                />
              ))}
            </div>
          </section>
        )}
      </div>

      {/* Floating Glassy Bottom Action Bar */}
      <div className="pointer-events-none fixed inset-x-0 bottom-[calc(14px+env(safe-area-inset-bottom))] z-30 px-4">
        <div className="mx-auto flex max-w-2xl justify-center">
          <div
            className={cn(
              "pointer-events-auto flex w-full items-center gap-1.5 rounded-full border border-white/20 bg-zinc-950/35 p-1.5 shadow-[0_12px_32px_rgba(0,0,0,0.4),inset_0_1px_0_rgba(255,255,255,0.2)] backdrop-blur-xl backdrop-saturate-150",
              event.has_available_tickets ? "max-w-md" : "max-w-sm"
            )}
          >
            {event.has_available_tickets && (
              <Button
                variant="success"
                className="h-11 flex-1 rounded-full text-[14px] font-semibold"
                onClick={() => onOpenExternal(event.official_url)}
              >
                <ExternalLink className="h-4 w-4" />
                Купить
              </Button>
            )}
            <Button
              className="h-11 flex-1 rounded-full bg-primary/90 text-[14px] font-semibold text-white hover:bg-primary"
              onClick={onConfigure}
            >
              <BellRing className="h-4 w-4" />
              {event.has_available_tickets ? "Отслеживать" : "Отслеживать билеты"}
            </Button>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
