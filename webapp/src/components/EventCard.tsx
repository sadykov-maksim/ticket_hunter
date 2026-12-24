import { Calendar, Heart, MapPin } from "lucide-react";
import { motion } from "framer-motion";
import type { EventItem } from "@/types";
import { cn } from "@/lib/utils";
import { daysUntil, formatRub, formatShortDate, formatTime } from "@/utils/format";

interface EventCardProps {
  event: EventItem;
  isFavorite: boolean;
  onToggleFavorite: (id: number) => void;
  onOpen: (event: EventItem) => void;
  index?: number;
}

export function EventCard({ event, isFavorite, onToggleFavorite, onOpen, index = 0 }: EventCardProps) {
  const countdown = daysUntil(event.starts_at);
  const timeStr = formatTime(event.starts_at);

  return (
    <motion.article
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24, delay: Math.min(index * 0.04, 0.2), ease: [0.22, 1, 0.36, 1] }}
      className="group relative flex flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-card transition-colors hover:border-white/20"
    >
      <div
        role="button"
        tabIndex={0}
        onClick={() => onOpen(event)}
        onKeyDown={(e) => e.key === "Enter" && onOpen(event)}
        className="flex flex-1 cursor-pointer flex-col text-left"
      >
        <div className="relative aspect-[16/10] w-full overflow-hidden bg-zinc-900">
          {event.image_url ? (
            <img
              src={event.image_url}
              alt={event.title}
              loading="lazy"
              className="h-full w-full object-cover transition-transform duration-500 ease-out group-hover:scale-[1.04]"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center bg-zinc-900 text-zinc-600 text-sm">
              Без изображения
            </div>
          )}
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-transparent" />

          <div className="absolute left-3 top-3 flex items-center gap-1.5">
            <span
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] font-medium backdrop-blur-md",
                event.has_available_tickets
                  ? "bg-emerald-500/90 text-zinc-950"
                  : "bg-black/65 text-zinc-100 border border-white/15"
              )}
            >
              {event.has_available_tickets ? "В продаже" : "Билетов нет"}
            </span>
          </div>

          {countdown && (
            <div className="absolute bottom-3 left-3">
              <span className="rounded-full bg-black/60 px-2.5 py-1 text-[12px] font-medium text-zinc-100 backdrop-blur-md border border-white/10">
                {countdown}
              </span>
            </div>
          )}
        </div>

        <div className="flex flex-1 flex-col justify-between p-4">
          <div>
            <h3 className="line-clamp-2 text-[17px] font-semibold leading-snug tracking-tight text-zinc-50">
              {event.title}
            </h3>

            <div className="mt-2 space-y-1.5 text-[13px] text-zinc-400">
              <div className="flex items-center gap-1.5 truncate">
                <Calendar className="h-3.5 w-3.5 shrink-0 text-zinc-500" />
                <span className="truncate">
                  {formatShortDate(event.starts_at)}
                  {timeStr ? `, ${timeStr}` : ""}
                </span>
              </div>
              <div className="flex items-center gap-1.5 truncate">
                <MapPin className="h-3.5 w-3.5 shrink-0 text-zinc-500" />
                <span className="truncate">
                  {event.city || "—"}
                  {event.venue_name ? ` · ${event.venue_name}` : ""}
                </span>
              </div>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between border-t border-white/[0.07] pt-3">
            <span className="text-[15px] font-semibold text-zinc-50 tabular-nums">
              от {formatRub(event.min_price_rub)}
            </span>
            <span className="text-[13px] font-medium text-zinc-400 group-hover:text-primary transition-colors">
              Подробнее →
            </span>
          </div>
        </div>
      </div>

      <motion.button
        type="button"
        whileTap={{ scale: 0.85 }}
        onClick={(e) => {
          e.stopPropagation();
          onToggleFavorite(event.id);
        }}
        aria-label={isFavorite ? "Убрать из избранного" : "Добавить в избранное"}
        className="absolute right-3 top-3 flex h-9 w-9 items-center justify-center rounded-full bg-black/55 text-white backdrop-blur-md border border-white/15 transition hover:bg-black/75"
      >
        <Heart className={cn("h-4 w-4 transition-colors", isFavorite && "fill-primary text-primary")} />
      </motion.button>
    </motion.article>
  );
}
