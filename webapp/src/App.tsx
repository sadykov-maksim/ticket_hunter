import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowUpDown,
  Bell,
  BellRing,
  ChevronRight,
  Clock,
  ExternalLink,
  FileText,
  Globe,
  Headphones,
  Heart,
  Link2,
  MapPin,
  Pause,
  Play,
  RefreshCw,
  Search,
  Send,
  Shield,
  Square,
  Ticket,
  User,
  X,
} from "lucide-react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { Toaster, toast } from "sonner";
import { getTelegramWebApp, haptic, webappRequest } from "./api";
import type { BootstrapData, CabinetData, EventItem, TrackingItem } from "./types";
import { cn } from "@/lib/utils";
import { UserAvatar } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { CitySelector } from "@/components/CitySelector";
import { EventCard } from "@/components/EventCard";
import { useFavorites } from "@/hooks/useFavorites";
import { EventDetailPage } from "@/pages/EventDetailPage";
import { TrackingConfigPage } from "@/pages/TrackingConfigPage";
import {
  PAYMENT_STATUS_RU,
  STATUS_META,
  SUPPORT_STATUS_RU,
  formatDate,
  formatDateTime,
  formatRub,
} from "@/utils/format";

type TabKey = "home" | "trackings" | "cabinet" | "support";
type EventFilter = "all" | "available" | "soldout" | "favorites";
type SortKey = "date" | "price_asc" | "price_desc";
type TrackFilter = "all" | "active" | "paused" | "done";
type CabinetSection = "notifications" | "payments" | "docs";

const EVENT_CATEGORIES = [
  { key: "all", label: "Все" },
  { key: "концерт", label: "Концерты" },
  { key: "фестиваль", label: "Фестивали" },
  { key: "рок", label: "Рок" },
  { key: "хип-хоп", label: "Хип-хоп" },
  { key: "инди", label: "Инди" },
  { key: "спорт", label: "Спорт" },
  { key: "стендап", label: "Стендап" },
];
const QUICK_SUPPORT_TOPICS = [
  "Вопрос по оплате",
  "Не пришло уведомление",
  "Запрос возврата",
  "Добавить площадку",
];

export default function App() {
  const [boot, setBoot] = useState<BootstrapData | null>(null);
  const [tab, setTab] = useState<TabKey>("home");
  const [cityDrawerOpen, setCityDrawerOpen] = useState(false);

  // Separate page route state: list -> event detail -> tracking config
  const [routeView, setRouteView] = useState<"main" | "event" | "config">("main");
  const [selectedEvent, setSelectedEvent] = useState<EventItem | null>(null);

  // Favorites hook
  const { favoriteIds, toggleFavorite, isFavorite } = useFavorites();

  // Discovery / Search / Sort
  const [searchMode, setSearchMode] = useState<"text" | "url">("text");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [eventFilter, setEventFilter] = useState<EventFilter>("all");
  const [sortBy, setSortBy] = useState<SortKey>("date");
  const [query, setQuery] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [events, setEvents] = useState<EventItem[]>([]);
  const [eventsLoading, setEventsLoading] = useState(true);
  const [fallbackAll, setFallbackAll] = useState(false);
  const [showAllCities, setShowAllCities] = useState(false);

  // Tracking configurator state
  const [fltQty, setFltQty] = useState(2);
  const [fltMaxPrice, setFltMaxPrice] = useState(5000);
  const [fltCategory, setFltCategory] = useState("Любая категория");
  const [fltAdjacent, setFltAdjacent] = useState(false);
  const [promoInput, setPromoInput] = useState("");
  const [appliedPromo, setAppliedPromo] = useState<{ code: string; discount: number; stars: number } | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // Data
  const [trackings, setTrackings] = useState<TrackingItem[]>([]);
  const [trackFilter, setTrackFilter] = useState<TrackFilter>("all");
  const [cabinet, setCabinet] = useState<CabinetData | null>(null);
  const [cabinetSection, setCabinetSection] = useState<CabinetSection>("notifications");
  const [supportText, setSupportText] = useState("");

  const tgUnsafeUser = getTelegramWebApp()?.initDataUnsafe?.user;
  const displayAvatar = boot?.user.avatar_url || tgUnsafeUser?.photo_url || null;
  const displayName =
    [boot?.user.first_name || tgUnsafeUser?.first_name, boot?.user.last_name || tgUnsafeUser?.last_name]
      .filter(Boolean)
      .join(" ") || "Пользователь";

  const trackingStats = useMemo(() => {
    const active = trackings.filter((t) => ["active", "source_error"].includes(t.status)).length;
    const found = trackings.filter((t) => t.status === "tickets_found").length;
    return { active, found, total: trackings.length, liveCount: active + found };
  }, [trackings]);

  const displayedEvents = useMemo(() => {
    let list = [...events];
    if (selectedCategory !== "all") {
      list = list.filter((e) => {
        const hay = `${e.title} ${e.description || ""} ${e.artist_or_organizer || ""}`.toLowerCase();
        return hay.includes(selectedCategory);
      });
    }
    if (eventFilter === "available") list = list.filter((e) => e.has_available_tickets);
    else if (eventFilter === "soldout") list = list.filter((e) => !e.has_available_tickets);
    else if (eventFilter === "favorites") list = list.filter((e) => favoriteIds.includes(e.id));

    if (sortBy === "price_asc") {
      list.sort((a, b) => (a.min_price_rub ?? 999999) - (b.min_price_rub ?? 999999));
    } else if (sortBy === "price_desc") {
      list.sort((a, b) => (b.min_price_rub ?? 0) - (a.min_price_rub ?? 0));
    } else {
      list.sort((a, b) => {
        const ta = a.starts_at ? new Date(a.starts_at).getTime() : Number.MAX_SAFE_INTEGER;
        const tb = b.starts_at ? new Date(b.starts_at).getTime() : Number.MAX_SAFE_INTEGER;
        return ta - tb;
      });
    }
    return list;
  }, [events, selectedCategory, eventFilter, favoriteIds, sortBy]);

  const relatedEvents = useMemo(
    () => (selectedEvent ? events.filter((e) => e.id !== selectedEvent.id) : []),
    [events, selectedEvent]
  );

  const filteredTrackings = useMemo(() => {
    if (trackFilter === "active")
      return trackings.filter((t) => ["active", "tickets_found", "source_error"].includes(t.status));
    if (trackFilter === "paused") return trackings.filter((t) => t.status === "paused");
    if (trackFilter === "done")
      return trackings.filter((t) => ["completed", "refunded", "pending_payment"].includes(t.status));
    return trackings;
  }, [trackings, trackFilter]);

  const totalPaidStars = useMemo(
    () => (cabinet?.payments || []).filter((p) => p.status === "paid").reduce((acc, p) => acc + p.amount_stars, 0),
    [cabinet]
  );

  const loadEvents = useCallback(async (q?: string, cityOverride?: string) => {
    setEventsLoading(true);
    try {
      const params = new URLSearchParams();
      if (q && q.trim()) params.set("q", q.trim());
      if (cityOverride) params.set("city", cityOverride);
      const data = await webappRequest<{ events: EventItem[]; fallback_all: boolean }>(`/events?${params.toString()}`);
      setEvents(data.events);
      setFallbackAll(data.fallback_all);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Не удалось загрузить мероприятия");
    } finally {
      setEventsLoading(false);
    }
  }, []);

  const loadTrackings = useCallback(async () => {
    try {
      const data = await webappRequest<TrackingItem[]>("/trackings");
      setTrackings(data);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка загрузки отслеживаний");
    }
  }, []);

  const loadCabinet = useCallback(async () => {
    try {
      const data = await webappRequest<CabinetData>("/cabinet");
      setCabinet(data);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка загрузки кабинета");
    }
  }, []);

  // Navigation helpers (with browser hash + Telegram BackButton)
  const openEventPage = useCallback((ev: EventItem) => {
    haptic("light");
    setSelectedEvent(ev);
    setAppliedPromo(null);
    setRouteView("event");
    window.history.pushState({ view: "event", id: ev.id }, "", `#event-${ev.id}`);
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, []);

  const openConfigPage = useCallback(() => {
    haptic("light");
    setRouteView("config");
    window.history.pushState({ view: "config" }, "", `#config-${selectedEvent?.id ?? ""}`);
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [selectedEvent]);

  const goBackFromPage = useCallback(() => {
    haptic("light");
    if (routeView === "config") {
      setRouteView("event");
    } else {
      setRouteView("main");
      setSelectedEvent(null);
      window.history.pushState({ view: "main" }, "", window.location.pathname);
    }
  }, [routeView]);

  useEffect(() => {
    const onPop = () => {
      if (routeView === "config") setRouteView("event");
      else if (routeView === "event") {
        setRouteView("main");
        setSelectedEvent(null);
      }
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, [routeView]);

  useEffect(() => {
    const tg = getTelegramWebApp();
    if (!tg?.BackButton) return;
    if (routeView !== "main") {
      tg.BackButton.show();
      tg.BackButton.onClick(goBackFromPage);
      return () => {
        tg.BackButton?.offClick(goBackFromPage);
        tg.BackButton?.hide();
      };
    }
    tg.BackButton.hide();
  }, [routeView, goBackFromPage]);

  // Initial bootstrap
  useEffect(() => {
    const tg = getTelegramWebApp();
    tg?.ready();
    tg?.expand();

    webappRequest<BootstrapData>("/bootstrap")
      .then((data) => {
        setBoot(data);
        if (!data.user.city) setCityDrawerOpen(true);
        loadEvents();
        loadTrackings();
        loadCabinet();
      })
      .catch((e) => toast.error(e.message));
  }, [loadEvents, loadTrackings, loadCabinet]);

  useEffect(() => {
    if (tab === "trackings") loadTrackings();
    if (tab === "cabinet" || tab === "support") loadCabinet();
  }, [tab, loadTrackings, loadCabinet]);

  const handleToggleFav = useCallback(
    (id: number) => {
      const wasFav = isFavorite(id);
      toggleFavorite(id);
      haptic("light");
      toast.success(wasFav ? "Убрано из избранного" : "Сохранено в избранное");
    },
    [isFavorite, toggleFavorite]
  );

  const handleShareEvent = useCallback(async (ev: EventItem) => {
    const shareData = {
      title: ev.title,
      text: `${ev.title} — ${ev.city || ""} (${formatDate(ev.starts_at)})`,
      url: ev.official_url,
    };
    try {
      if (navigator.share) {
        await navigator.share(shareData);
      } else {
        await navigator.clipboard.writeText(`${shareData.text}\n${shareData.url}`);
        toast.success("Ссылка скопирована");
      }
    } catch {
      // user cancelled share
    }
  }, []);

  const handleSelectCity = async (city: string | null) => {
    haptic("light");
    try {
      const res = await webappRequest<{ city: string | null }>("/profile/city", {
        method: "POST",
        body: JSON.stringify({ city }),
      });
      setBoot((prev) => (prev ? { ...prev, user: { ...prev.user, city: res.city } } : prev));
      setCityDrawerOpen(false);
      setShowAllCities(false);
      toast.success(`Город: ${res.city || "Все города"}`);
      await loadEvents(query, res.city || "__all__");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка сохранения города");
    }
  };

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    haptic("light");
    if (searchMode === "url") {
      if (!urlInput.trim()) return;
      setActionLoading(true);
      try {
        const ev = await webappRequest<EventItem>("/events/check-url", {
          method: "POST",
          body: JSON.stringify({ url: urlInput }),
        });
        openEventPage(ev);
        haptic("success");
      } catch (err) {
        haptic("error");
        toast.error(err instanceof Error ? err.message : "Ошибка проверки источника");
      } finally {
        setActionLoading(false);
      }
    } else {
      await loadEvents(query, showAllCities ? "__all__" : undefined);
    }
  };

  const handleRecheck = async (ev: EventItem) => {
    setActionLoading(true);
    try {
      const refreshed = await webappRequest<EventItem>(`/events/${ev.id}/recheck`, { method: "POST" });
      setSelectedEvent(refreshed);
      setEvents((prev) => prev.map((item) => (item.id === refreshed.id ? refreshed : item)));
      toast.success(refreshed.has_available_tickets ? "Билеты в продаже" : "Без изменений");
      haptic("light");
    } catch (err) {
      haptic("error");
      toast.error(err instanceof Error ? err.message : "Источник временно недоступен");
    } finally {
      setActionLoading(false);
    }
  };

  const handleApplyPromo = async () => {
    if (!promoInput.trim()) return;
    try {
      const res = await webappRequest<{ code: string; discount_percent: number; stars_price: number }>("/promo/check", {
        method: "POST",
        body: JSON.stringify({ code: promoInput }),
      });
      setAppliedPromo({ code: res.code, discount: res.discount_percent, stars: res.stars_price });
      haptic("success");
      toast.success(`Промокод ${res.code}: −${res.discount_percent}%`);
    } catch (err) {
      setAppliedPromo(null);
      haptic("error");
      toast.error(err instanceof Error ? err.message : "Промокод не найден");
    }
  };

  const handleCheckout = async () => {
    if (!selectedEvent) return;
    setActionLoading(true);
    try {
      const res = await webappRequest<{
        task_id: number;
        amount_stars: number;
        invoice_link: string | null;
      }>("/tracking/checkout", {
        method: "POST",
        body: JSON.stringify({
          event_id: selectedEvent.id,
          quantity: fltQty,
          max_price_per_ticket: fltMaxPrice || null,
          category: fltCategory,
          adjacent_only: fltAdjacent,
          promo_code: appliedPromo?.code || null,
        }),
      });

      const tg = getTelegramWebApp();
      if (res.invoice_link && tg?.openInvoice) {
        tg.openInvoice(res.invoice_link, (status) => {
          if (status === "paid") {
            haptic("success");
            toast.success("Мониторинг активирован");
            setRouteView("main");
            setSelectedEvent(null);
            setTab("trackings");
            loadTrackings();
          } else if (status === "cancelled") {
            toast.info("Оплата отменена");
          } else {
            toast.error(`Статус оплаты: ${status}`);
          }
        });
      } else {
        toast.success(`Заказ #${res.task_id} (${res.amount_stars} ⭐) создан`);
        setRouteView("main");
        setSelectedEvent(null);
        setTab("trackings");
        loadTrackings();
      }
    } catch (err) {
      haptic("error");
      toast.error(err instanceof Error ? err.message : "Ошибка оформления");
    } finally {
      setActionLoading(false);
    }
  };

  const handleTrackAction = async (id: number, action: "pause" | "resume" | "stop") => {
    haptic("light");
    try {
      await webappRequest(`/trackings/${id}/${action}`, { method: "POST" });
      await loadTrackings();
      toast.success(
        action === "pause" ? "Поставлено на паузу" : action === "resume" ? "Возобновлено" : "Завершено"
      );
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка обновления");
    }
  };

  const handleToggleNotif = async (checked: boolean) => {
    if (!boot) return;
    haptic("light");
    setBoot({ ...boot, user: { ...boot.user, notifications_enabled: checked } });
    try {
      await webappRequest("/profile/notifications", {
        method: "POST",
        body: JSON.stringify({ enabled: checked }),
      });
    } catch {
      setBoot({ ...boot, user: { ...boot.user, notifications_enabled: !checked } });
      toast.error("Не удалось сохранить настройку");
    }
  };

  const handleSendSupport = async (e: FormEvent) => {
    e.preventDefault();
    if (supportText.trim().length < 3) return;
    setActionLoading(true);
    try {
      await webappRequest("/support", {
        method: "POST",
        body: JSON.stringify({ message: supportText }),
      });
      setSupportText("");
      toast.success("Обращение отправлено");
      haptic("success");
      await loadCabinet();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Ошибка отправки");
    } finally {
      setActionLoading(false);
    }
  };

  const openExternal = (url: string) => {
    const tg = getTelegramWebApp();
    if (tg?.openLink) tg.openLink(url);
    else window.open(url, "_blank", "noopener,noreferrer");
  };

  const cycleSort = () => {
    haptic("light");
    setSortBy((prev) => (prev === "date" ? "price_asc" : prev === "price_asc" ? "price_desc" : "date"));
  };

  const sortLabel = sortBy === "date" ? "По дате" : sortBy === "price_asc" ? "Дешевле" : "Дороже";
  const effectiveStars = appliedPromo ? appliedPromo.stars : boot?.tariff.stars_price ?? 250;

  return (
    <MotionConfig reducedMotion="user">
      <div className="min-h-dvh">
        <Toaster
          position="top-center"
          theme="dark"
          toastOptions={{ className: "rounded-xl border-white/10 bg-zinc-900 text-zinc-100 text-[14px]" }}
        />

        <AnimatePresence mode="wait">
          {routeView === "config" && selectedEvent ? (
            <TrackingConfigPage
              key="page-config"
              event={selectedEvent}
              checkIntervalSeconds={boot?.tariff.check_interval_seconds ?? 60}
              rubReferencePrice={boot?.tariff.rub_reference_price ?? 399}
              quantity={fltQty}
              maxPrice={fltMaxPrice}
              category={fltCategory}
              adjacentOnly={fltAdjacent}
              promoInput={promoInput}
              appliedPromo={appliedPromo}
              effectiveStars={effectiveStars}
              loading={actionLoading}
              onBack={goBackFromPage}
              onChangeQuantity={(n) => {
                setFltQty(n);
                haptic("light");
              }}
              onChangeMaxPrice={setFltMaxPrice}
              onChangeCategory={(c) => {
                setFltCategory(c);
                haptic("light");
              }}
              onChangeAdjacent={setFltAdjacent}
              onChangePromoInput={setPromoInput}
              onApplyPromo={handleApplyPromo}
              onCheckout={handleCheckout}
            />
          ) : routeView === "event" && selectedEvent ? (
            <EventDetailPage
              key={`page-event-${selectedEvent.id}`}
              event={selectedEvent}
              relatedEvents={relatedEvents}
              checkIntervalSeconds={boot?.tariff.check_interval_seconds ?? 60}
              isFavorite={isFavorite(selectedEvent.id)}
              rechecking={actionLoading}
              onBack={goBackFromPage}
              onToggleFavorite={handleToggleFav}
              onShare={handleShareEvent}
              onRecheck={handleRecheck}
              onConfigure={openConfigPage}
              onOpenExternal={openExternal}
              onSelectRelated={openEventPage}
            />
          ) : (
            <motion.div
              key="page-main"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="mx-auto min-h-dvh max-w-2xl pb-28"
            >
              {/* Header */}
              <header className="sticky top-0 z-30 border-b border-white/[0.06] bg-background/85 backdrop-blur-xl">
                <div className="mx-auto flex h-16 max-w-2xl items-center justify-between px-4 sm:px-6">
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-white">
                      <Ticket className="h-5 w-5" />
                    </div>
                    <div className="hidden sm:block">
                      <div className="text-[15px] font-bold tracking-tight">TICKET HUNTER</div>
                    </div>
                    <button
                      onClick={() => {
                        haptic("light");
                        setCityDrawerOpen(true);
                      }}
                      className="flex h-9 items-center gap-1.5 rounded-full border border-white/[0.1] bg-zinc-900 px-3.5 text-[14px] font-medium text-zinc-100 transition hover:bg-zinc-800 active:scale-95"
                    >
                      {boot?.user.city ? (
                        <MapPin className="h-4 w-4 text-primary" />
                      ) : (
                        <Globe className="h-4 w-4 text-zinc-400" />
                      )}
                      <span className="max-w-[140px] truncate">{boot?.user.city || "Все города"}</span>
                    </button>
                  </div>

                  <button
                    onClick={() => {
                      haptic("light");
                      setTab("cabinet");
                    }}
                    className="flex items-center gap-2.5 rounded-full py-1 pl-2.5 pr-1 transition hover:bg-white/[0.06]"
                    aria-label="Открыть профиль"
                  >
                    <span className="hidden text-[14px] font-medium text-zinc-300 sm:inline">
                      {displayName.split(" ")[0]}
                    </span>
                    <UserAvatar src={displayAvatar} name={displayName} size="md" />
                  </button>
                </div>
              </header>

              <main className="px-4 pt-6 sm:px-6">
                <AnimatePresence mode="wait">
                  {/* HOME / DISCOVERY */}
                  {tab === "home" && (
                    <motion.div
                      key="tab-home"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -8 }}
                      transition={{ duration: 0.18 }}
                      className="space-y-6"
                    >
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
                        <div>
                          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
                            {showAllCities || !boot?.user.city ? "Афиша мероприятий" : `Афиша · ${boot.user.city}`}
                          </h1>
                          <p className="mt-1 text-[15px] text-zinc-400">
                            Отслеживайте возвраты билетов у официальных продавцов
                          </p>
                        </div>
                        {trackingStats.liveCount > 0 && (
                          <button
                            onClick={() => setTab("trackings")}
                            className="inline-flex items-center gap-2 self-start rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2 text-[13px] font-medium text-emerald-300 transition hover:bg-emerald-500/15"
                          >
                            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                            Активный мониторинг: {trackingStats.liveCount}
                          </button>
                        )}
                      </div>

                      {/* Top Event Categories Strip + Search */}
                      <div className="space-y-3">
                        <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:px-0 no-scrollbar">
                          {EVENT_CATEGORIES.map((cat) => {
                            const active = selectedCategory === cat.key;
                            return (
                              <button
                                key={cat.key}
                                type="button"
                                onClick={() => {
                                  setSelectedCategory(cat.key);
                                  haptic("light");
                                }}
                                className={cn(
                                  "shrink-0 rounded-full border px-4 py-2 text-[14px] font-medium transition active:scale-[0.97]",
                                  active
                                    ? "border-primary bg-primary text-white"
                                    : "border-white/[0.08] bg-zinc-900 text-zinc-200 hover:bg-zinc-800 hover:text-white"
                                )}
                              >
                                {cat.label}
                              </button>
                            );
                          })}
                        </div>

                        <form
                          onSubmit={handleSearch}
                          className="flex h-12 w-full items-center gap-1.5 rounded-full border border-white/10 bg-zinc-900/90 p-1.5 shadow-[0_8px_24px_rgba(0,0,0,0.28)] transition focus-within:border-white/20"
                        >
                          <button
                            type="button"
                            onClick={() => {
                              setSearchMode((m) => (m === "text" ? "url" : "text"));
                              haptic("light");
                            }}
                            title={searchMode === "text" ? "Переключить на поиск по ссылке" : "Переключить на поиск по названию"}
                            className="flex h-9 shrink-0 items-center gap-1.5 rounded-full border border-white/10 bg-white/10 px-3 text-[13px] font-medium text-zinc-100 transition hover:bg-white/15 active:scale-95"
                          >
                            {searchMode === "text" ? (
                              <>
                                <Search className="h-3.5 w-3.5 text-zinc-300" />
                                <span>Поиск</span>
                              </>
                            ) : (
                              <>
                                <Link2 className="h-3.5 w-3.5 text-primary" />
                                <span>Ссылка</span>
                              </>
                            )}
                          </button>

                          <div className="relative min-w-0 flex-1">
                            <Input
                              className="h-9 border-0 bg-transparent px-2 pr-7 text-[14px] placeholder:text-zinc-500 focus-visible:ring-0"
                              placeholder={
                                searchMode === "url"
                                  ? "Вставьте URL мероприятия..."
                                  : "Концерт, артист, город..."
                              }
                              value={searchMode === "url" ? urlInput : query}
                              onChange={(e) =>
                                searchMode === "url" ? setUrlInput(e.target.value) : setQuery(e.target.value)
                              }
                            />
                            {(searchMode === "url" ? urlInput : query) && (
                              <button
                                type="button"
                                onClick={() => {
                                  if (searchMode === "url") {
                                    setUrlInput("");
                                  } else {
                                    setQuery("");
                                    loadEvents("", showAllCities ? "__all__" : undefined);
                                  }
                                }}
                                className="absolute right-1 top-1/2 -translate-y-1/2 rounded-full p-1 text-zinc-400 hover:text-white"
                              >
                                <X className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>

                          <Button
                            type="submit"
                            size="icon"
                            disabled={searchMode === "url" ? actionLoading : eventsLoading}
                            className="h-9 w-9 shrink-0 rounded-full"
                            aria-label={searchMode === "url" ? "Проверить ссылку" : "Найти"}
                          >
                            {actionLoading && searchMode === "url" ? (
                              <RefreshCw className="h-4 w-4 animate-spin" />
                            ) : searchMode === "url" ? (
                              <Link2 className="h-4 w-4" />
                            ) : (
                              <Search className="h-4 w-4" />
                            )}
                          </Button>
                        </form>
                      </div>

                      {/* Filter & Sort toolbar */}
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex gap-2 overflow-x-auto no-scrollbar">
                          {(
                            [
                              { key: "all", label: `Все (${events.length})` },
                              { key: "available", label: "В продаже" },
                              { key: "soldout", label: "Нет билетов" },
                              { key: "favorites", label: `Избранное (${favoriteIds.length})` },
                            ] as Array<{ key: EventFilter; label: string }>
                          ).map((chip) => (
                            <button
                              key={chip.key}
                              onClick={() => {
                                setEventFilter(chip.key);
                                haptic("light");
                              }}
                              className={cn(
                                "shrink-0 rounded-full border px-4 py-1.5 text-[14px] font-medium transition",
                                eventFilter === chip.key
                                  ? "border-primary bg-primary text-white"
                                  : "border-white/[0.08] bg-zinc-900 text-zinc-300 hover:bg-zinc-800"
                              )}
                            >
                              {chip.label}
                            </button>
                          ))}
                        </div>

                        <div className="flex items-center gap-2">
                          <Button variant="secondary" size="sm" onClick={cycleSort} className="h-9 text-[13px]">
                            <ArrowUpDown className="h-3.5 w-3.5" />
                            {sortLabel}
                          </Button>
                          {boot?.user.city && (
                            <Button
                              variant="outline"
                              size="sm"
                              className="h-9 text-[13px]"
                              onClick={() => {
                                const next = !showAllCities;
                                setShowAllCities(next);
                                loadEvents(query, next ? "__all__" : undefined);
                              }}
                            >
                              {showAllCities ? boot.user.city : "Все города"}
                            </Button>
                          )}
                        </div>
                      </div>

                      {fallbackAll && boot?.user.city && (
                        <div className="rounded-xl border border-white/[0.08] bg-zinc-900/70 px-4 py-3 text-[14px] text-zinc-300">
                          В городе <span className="font-semibold text-white">{boot.user.city}</span> сейчас нет подходящих
                          мероприятий — показаны события в других городах.
                        </div>
                      )}

                      {/* Events grid */}
                      {eventsLoading ? (
                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                          {[1, 2, 3, 4].map((i) => (
                            <Card key={i} className="overflow-hidden">
                              <Skeleton className="aspect-[16/10] w-full rounded-none" />
                              <div className="space-y-3 p-4">
                                <Skeleton className="h-5 w-4/5" />
                                <Skeleton className="h-4 w-3/5" />
                                <Skeleton className="h-5 w-1/3" />
                              </div>
                            </Card>
                          ))}
                        </div>
                      ) : displayedEvents.length === 0 ? (
                        <Card className="p-8 text-center">
                          <Heart className="mx-auto mb-3 h-8 w-8 text-zinc-600" />
                          <div className="text-[16px] font-semibold">
                            {eventFilter === "favorites" ? "В избранном пока пусто" : "Мероприятия не найдены"}
                          </div>
                          <p className="mt-1.5 text-[14px] text-zinc-400">
                            {eventFilter === "favorites"
                              ? "Нажмите на сердечко на карточке, чтобы сохранить событие."
                              : "Попробуйте другой запрос или проверьте ссылку билетного оператора."}
                          </p>
                        </Card>
                      ) : (
                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                          {displayedEvents.map((ev, idx) => (
                            <EventCard
                              key={ev.id}
                              event={ev}
                              index={idx}
                              isFavorite={isFavorite(ev.id)}
                              onToggleFavorite={handleToggleFav}
                              onOpen={openEventPage}
                            />
                          ))}
                        </div>
                      )}
                    </motion.div>
                  )}

                  {/* TRACKINGS */}
                  {tab === "trackings" && (
                    <motion.div
                      key="tab-trackings"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -8 }}
                      transition={{ duration: 0.18 }}
                      className="space-y-5"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <h1 className="text-2xl font-bold tracking-tight">Мои отслеживания</h1>
                          <p className="mt-0.5 text-[14px] text-zinc-400">
                            Автоматическая проверка наличия билетов
                          </p>
                        </div>
                        <Button variant="secondary" onClick={loadTrackings}>
                          <RefreshCw className="h-4 w-4" />
                          Обновить
                        </Button>
                      </div>

                      <div className="grid grid-cols-3 gap-3">
                        <Card className="p-4">
                          <div className="text-[13px] text-zinc-400">Активных</div>
                          <div className="mt-1 text-2xl font-bold tabular-nums">{trackingStats.active}</div>
                        </Card>
                        <Card className="p-4">
                          <div className="text-[13px] text-zinc-400">Найдены</div>
                          <div className="mt-1 text-2xl font-bold text-emerald-400 tabular-nums">
                            {trackingStats.found}
                          </div>
                        </Card>
                        <Card className="p-4">
                          <div className="text-[13px] text-zinc-400">Всего</div>
                          <div className="mt-1 text-2xl font-bold tabular-nums">{trackingStats.total}</div>
                        </Card>
                      </div>

                      <div className="flex gap-2 overflow-x-auto no-scrollbar">
                        {(
                          [
                            { key: "all", label: "Все" },
                            { key: "active", label: "Активные" },
                            { key: "paused", label: "На паузе" },
                            { key: "done", label: "Завершённые" },
                          ] as Array<{ key: TrackFilter; label: string }>
                        ).map((c) => (
                          <button
                            key={c.key}
                            onClick={() => setTrackFilter(c.key)}
                            className={cn(
                              "shrink-0 rounded-full border px-4 py-1.5 text-[14px] font-medium transition",
                              trackFilter === c.key
                                ? "border-primary bg-primary text-white"
                                : "border-white/[0.08] bg-zinc-900 text-zinc-300"
                            )}
                          >
                            {c.label}
                          </button>
                        ))}
                      </div>

                      {filteredTrackings.length === 0 ? (
                        <Card className="p-8 text-center">
                          <BellRing className="mx-auto mb-3 h-8 w-8 text-zinc-600" />
                          <div className="text-[16px] font-semibold">Нет отслеживаний</div>
                          <p className="mt-1.5 text-[14px] text-zinc-400">
                            Откройте любое мероприятие в разделе «Афиша», чтобы запустить мониторинг.
                          </p>
                          <Button className="mt-5" onClick={() => setTab("home")}>
                            Перейти к афише
                          </Button>
                        </Card>
                      ) : (
                        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                          {filteredTrackings.map((t) => {
                            const st = STATUS_META[t.status] || {
                              label: t.status,
                              variant: "secondary" as const,
                              dot: "bg-zinc-400",
                            };
                            const budget = t.filters?.max_price_per_ticket
                              ? t.filters.max_price_per_ticket * t.filters.quantity
                              : null;
                            return (
                              <Card key={t.id} className="p-4 space-y-3.5">
                                <div className="flex items-start justify-between gap-3">
                                  <div className="flex min-w-0 items-center gap-3">
                                    <div className="h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-zinc-900">
                                      {t.event_image_url ? (
                                        <img src={t.event_image_url} alt="" className="h-full w-full object-cover" />
                                      ) : (
                                        <div className="flex h-full w-full items-center justify-center">
                                          <Ticket className="h-5 w-5 text-zinc-600" />
                                        </div>
                                      )}
                                    </div>
                                    <div className="min-w-0">
                                      <div className="truncate text-[16px] font-semibold">{t.event_title}</div>
                                      <div className="mt-0.5 text-[13px] text-zinc-400">
                                        {t.event_city || "—"}
                                        {t.event_starts_at ? ` · ${formatDate(t.event_starts_at)}` : ""}
                                      </div>
                                    </div>
                                  </div>
                                  <Badge variant={st.variant} className="shrink-0 py-1 text-[12px]">
                                    <span className={cn("h-1.5 w-1.5 rounded-full", st.dot)} />
                                    {st.label}
                                  </Badge>
                                </div>

                                {t.filters && (
                                  <div className="grid grid-cols-2 gap-2 rounded-xl bg-zinc-900/75 p-3 text-[13px]">
                                    <div>
                                      <span className="text-zinc-400">Билетов: </span>
                                      <span className="font-medium tabular-nums">{t.filters.quantity} шт.</span>
                                    </div>
                                    <div>
                                      <span className="text-zinc-400">Категория: </span>
                                      <span className="font-medium">{t.filters.category || "Любая"}</span>
                                    </div>
                                    <div>
                                      <span className="text-zinc-400">До цены: </span>
                                      <span className="font-medium tabular-nums">
                                        {formatRub(t.filters.max_price_per_ticket)}
                                      </span>
                                    </div>
                                    <div>
                                      <span className="text-zinc-400">Бюджет: </span>
                                      <span className="font-medium tabular-nums">
                                        {budget ? `до ${formatRub(budget)}` : "любой"}
                                      </span>
                                    </div>
                                  </div>
                                )}

                                <div className="flex items-center justify-between text-[13px] text-zinc-400">
                                  <span className="flex items-center gap-1.5">
                                    <Clock className="h-3.5 w-3.5" />
                                    {formatDateTime(t.last_checked_at)}
                                  </span>
                                  <span className="tabular-nums">
                                    Увед.: {t.notifications_sent_count} · {t.price_stars_snapshot} ⭐
                                  </span>
                                </div>

                                {t.last_error && (
                                  <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-[13px] text-red-300">
                                    {t.last_error}
                                  </div>
                                )}

                                {["active", "tickets_found", "source_error", "paused"].includes(t.status) && (
                                  <div className="flex gap-2">
                                    {t.status === "paused" ? (
                                      <Button
                                        variant="success"
                                        className="flex-1"
                                        onClick={() => handleTrackAction(t.id, "resume")}
                                      >
                                        <Play className="h-4 w-4" />
                                        Возобновить
                                      </Button>
                                    ) : (
                                      <Button
                                        variant="secondary"
                                        className="flex-1"
                                        onClick={() => handleTrackAction(t.id, "pause")}
                                      >
                                        <Pause className="h-4 w-4" />
                                        Пауза
                                      </Button>
                                    )}
                                    <Button
                                      variant="destructive"
                                      className="flex-1"
                                      onClick={() => handleTrackAction(t.id, "stop")}
                                    >
                                      <Square className="h-3.5 w-3.5" />
                                      Остановить
                                    </Button>
                                  </div>
                                )}
                              </Card>
                            );
                          })}
                        </div>
                      )}
                    </motion.div>
                  )}

                  {/* CABINET */}
                  {tab === "cabinet" && boot && (
                    <motion.div
                      key="tab-cabinet"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -8 }}
                      transition={{ duration: 0.18 }}
                      className="space-y-5"
                    >
                      <Card className="p-5">
                        <div className="flex items-center gap-4">
                          <UserAvatar src={displayAvatar} name={displayName} size="lg" />
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-xl font-bold">{displayName}</div>
                            <div className="mt-0.5 text-[14px] text-zinc-400">
                              {boot.user.username ? `@${boot.user.username}` : `ID ${boot.user.telegram_id}`} · с{" "}
                              {formatDate(boot.user.created_at)}
                            </div>
                          </div>
                        </div>

                        <div className="mt-5 grid grid-cols-4 gap-2 border-t border-white/[0.07] pt-4 text-center">
                          <div>
                            <div className="text-xl font-bold tabular-nums">{trackingStats.total}</div>
                            <div className="text-[12px] text-zinc-400">Трекинг</div>
                          </div>
                          <div>
                            <div className="text-xl font-bold tabular-nums">{favoriteIds.length}</div>
                            <div className="text-[12px] text-zinc-400">Избранное</div>
                          </div>
                          <div>
                            <div className="text-xl font-bold tabular-nums">
                              {cabinet?.notifications.length ?? 0}
                            </div>
                            <div className="text-[12px] text-zinc-400">Уведомл.</div>
                          </div>
                          <div>
                            <div className="text-xl font-bold tabular-nums">{totalPaidStars} ⭐</div>
                            <div className="text-[12px] text-zinc-400">Оплаты</div>
                          </div>
                        </div>
                      </Card>

                      <Card className="divide-y divide-white/[0.07] overflow-hidden">
                        <button
                          onClick={() => setCityDrawerOpen(true)}
                          className="flex w-full items-center justify-between px-5 py-4 text-left transition hover:bg-white/[0.03]"
                        >
                          <div className="flex items-center gap-3 text-[15px] font-medium">
                            <MapPin className="h-5 w-5 text-zinc-400" />
                            Город
                          </div>
                          <div className="flex items-center gap-1.5 text-[14px] text-zinc-400">
                            <span>{boot.user.city || "Все города"}</span>
                            <ChevronRight className="h-4 w-4" />
                          </div>
                        </button>

                        <div className="flex items-center justify-between px-5 py-4">
                          <div className="flex items-center gap-3">
                            <Bell className="h-5 w-5 text-zinc-400" />
                            <div>
                              <div className="text-[15px] font-medium">Уведомления о билетах</div>
                              <div className="text-[13px] text-zinc-400">Мгновенные сообщения в чат с ботом</div>
                            </div>
                          </div>
                          <Switch checked={boot.user.notifications_enabled} onCheckedChange={handleToggleNotif} />
                        </div>

                        <div className="flex items-center justify-between px-5 py-4">
                          <div className="flex items-center gap-3 text-[15px] font-medium">
                            <Clock className="h-5 w-5 text-zinc-400" />
                            Тариф мониторинга
                          </div>
                          <span className="text-[14px] text-zinc-400 tabular-nums">
                            {boot.tariff.stars_price} ⭐ · каждые {boot.tariff.check_interval_seconds} сек
                          </span>
                        </div>
                      </Card>

                      <Tabs value={cabinetSection} onValueChange={(v) => setCabinetSection(v as CabinetSection)}>
                        <TabsList>
                          <TabsTrigger value="notifications" className="text-[13px]">
                            Уведомления
                          </TabsTrigger>
                          <TabsTrigger value="payments" className="text-[13px]">
                            Платежи
                          </TabsTrigger>
                          <TabsTrigger value="docs" className="text-[13px]">
                            Документы
                          </TabsTrigger>
                        </TabsList>

                        <TabsContent value="notifications">
                          <Card className="p-4">
                            {!cabinet || cabinet.notifications.length === 0 ? (
                              <div className="py-4 text-center text-[14px] text-zinc-400">
                                История найденных билетов пока пуста.
                              </div>
                            ) : (
                              <div className="divide-y divide-white/[0.06]">
                                {cabinet.notifications.map((n) => (
                                  <div key={n.id} className="flex items-center justify-between gap-3 py-3 text-[14px]">
                                    <span className="font-medium text-zinc-100">{n.title}</span>
                                    <span className="shrink-0 text-[13px] text-zinc-400 tabular-nums">
                                      {formatDateTime(n.sent_at)}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </Card>
                        </TabsContent>

                        <TabsContent value="payments">
                          <Card className="p-4">
                            {!cabinet || cabinet.payments.length === 0 ? (
                              <div className="py-4 text-center text-[14px] text-zinc-400">Платежей пока нет.</div>
                            ) : (
                              <div className="divide-y divide-white/[0.06]">
                                {cabinet.payments.map((p) => {
                                  const meta = PAYMENT_STATUS_RU[p.status] || {
                                    label: p.status,
                                    variant: "secondary" as const,
                                  };
                                  return (
                                    <div key={p.id} className="flex items-center justify-between py-3">
                                      <div>
                                        <div className="text-[15px] font-semibold tabular-nums">
                                          Заказ #{p.id} · {p.amount_stars} ⭐
                                        </div>
                                        <div className="text-[13px] text-zinc-400">{formatDateTime(p.created_at)}</div>
                                      </div>
                                      <Badge variant={meta.variant} className="text-[12px] py-1">
                                        {meta.label}
                                      </Badge>
                                    </div>
                                  );
                                })}
                              </div>
                            )}
                          </Card>
                        </TabsContent>

                        <TabsContent value="docs">
                          <Card className="divide-y divide-white/[0.06] overflow-hidden">
                            <button
                              onClick={() => openExternal(boot.legal.privacy_url)}
                              className="flex w-full items-center justify-between px-5 py-4 text-left text-[15px] transition hover:bg-white/[0.03]"
                            >
                              <span className="flex items-center gap-3">
                                <Shield className="h-5 w-5 text-zinc-400" />
                                Политика конфиденциальности
                              </span>
                              <ExternalLink className="h-4 w-4 text-zinc-500" />
                            </button>
                            <button
                              onClick={() => openExternal(boot.legal.terms_url)}
                              className="flex w-full items-center justify-between px-5 py-4 text-left text-[15px] transition hover:bg-white/[0.03]"
                            >
                              <span className="flex items-center gap-3">
                                <FileText className="h-5 w-5 text-zinc-400" />
                                Условия оказания услуг
                              </span>
                              <ExternalLink className="h-4 w-4 text-zinc-500" />
                            </button>
                          </Card>
                        </TabsContent>
                      </Tabs>
                    </motion.div>
                  )}

                  {/* SUPPORT */}
                  {tab === "support" && (
                    <motion.div
                      key="tab-support"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -8 }}
                      transition={{ duration: 0.18 }}
                      className="space-y-5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <h1 className="text-2xl font-bold tracking-tight">Поддержка</h1>
                          <p className="mt-0.5 text-[14px] text-zinc-400">
                            Отвечаем прямо в этот чат и сохраняем историю
                          </p>
                        </div>
                        {boot?.support_username && (
                          <Badge variant="secondary" className="py-1 text-[13px]">
                            {boot.support_username}
                          </Badge>
                        )}
                      </div>

                      <div className="flex flex-wrap gap-2">
                        {QUICK_SUPPORT_TOPICS.map((topic) => (
                          <button
                            key={topic}
                            type="button"
                            onClick={() => setSupportText(`${topic}: `)}
                            className="rounded-full border border-white/[0.08] bg-zinc-900 px-3.5 py-1.5 text-[13px] font-medium text-zinc-300 transition hover:bg-zinc-800"
                          >
                            {topic}
                          </button>
                        ))}
                      </div>

                      <Card className="p-4">
                        <form onSubmit={handleSendSupport} className="space-y-3">
                          <Textarea
                            className="text-[15px]"
                            placeholder="Опишите ваш вопрос по отслеживанию, оплате или возврату..."
                            value={supportText}
                            onChange={(e) => setSupportText(e.target.value)}
                            required
                          />
                          <Button
                            type="submit"
                            size="lg"
                            className="w-full"
                            disabled={actionLoading || supportText.trim().length < 3}
                          >
                            <Send className="h-4 w-4" />
                            Отправить обращение
                          </Button>
                        </form>
                      </Card>

                      <div className="space-y-3">
                        <h2 className="text-base font-semibold">
                          История обращений ({cabinet?.support_tickets.length ?? 0})
                        </h2>
                        {!cabinet || cabinet.support_tickets.length === 0 ? (
                          <Card className="p-6 text-center text-[14px] text-zinc-400">Обращений пока нет.</Card>
                        ) : (
                          cabinet.support_tickets.map((s) => {
                            const meta = SUPPORT_STATUS_RU[s.status] || {
                              label: s.status,
                              variant: "secondary" as const,
                            };
                            return (
                              <Card key={s.id} className="p-4">
                                <div className="flex items-center justify-between">
                                  <span className="text-[13px] text-zinc-400">
                                    #{s.id} · {formatDateTime(s.created_at)}
                                  </span>
                                  <Badge variant={meta.variant} className="text-[12px] py-0.5">
                                    {meta.label}
                                  </Badge>
                                </div>
                                <p className="mt-2.5 text-[15px] leading-relaxed text-zinc-100">{s.message}</p>
                                {s.admin_reply && (
                                  <div className="mt-3 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3.5 text-[14px] text-emerald-200">
                                    <span className="font-semibold">Ответ: </span>
                                    {s.admin_reply}
                                  </div>
                                )}
                              </Card>
                            );
                          })
                        )}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </main>

              {/* Floating Capsule Tab Dock */}
              <div className="pointer-events-none fixed inset-x-0 bottom-[calc(14px+env(safe-area-inset-bottom))] z-40 px-4">
                <div className="mx-auto flex max-w-2xl flex-col items-center">
                  <nav
                    aria-label="Основная навигация"
                    className="pointer-events-auto grid h-14 w-full max-w-md grid-cols-4 items-center gap-1 rounded-full border border-white/20 bg-zinc-950/25 p-1.5 shadow-[0_12px_32px_rgba(0,0,0,0.35),inset_0_1px_0_rgba(255,255,255,0.2)] backdrop-blur-xl backdrop-saturate-150"
                  >
                    {(
                      [
                        { key: "home", label: "Афиша", icon: Search },
                        { key: "trackings", label: "Трекинг", icon: Ticket, badge: trackingStats.liveCount },
                        { key: "cabinet", label: "Кабинет", icon: User },
                        { key: "support", label: "Помощь", icon: Headphones },
                      ] as Array<{ key: TabKey; label: string; icon: typeof Search; badge?: number }>
                    ).map(({ key, label, icon: Icon, badge }) => {
                      const active = tab === key;
                      return (
                        <button
                          key={key}
                          type="button"
                          onClick={() => {
                            haptic("light");
                            setTab(key);
                          }}
                          className={cn(
                            "relative flex h-full w-full flex-col items-center justify-center gap-0.5 rounded-full text-[11px] font-semibold transition-all duration-200 select-none active:scale-95",
                            active
                              ? "border border-white/25 bg-primary/80 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.28)]"
                              : "border border-transparent text-zinc-200 hover:bg-white/10 hover:text-white"
                          )}
                        >
                          <div className="relative flex items-center justify-center">
                            <Icon className="h-[18px] w-[18px]" strokeWidth={active ? 2.2 : 1.8} />
                            {badge && badge > 0 ? (
                              <span
                                className={cn(
                                  "absolute -right-2.5 -top-1.5 flex h-4 min-w-[16px] items-center justify-center rounded-full px-1 text-[10px] font-bold leading-none tabular-nums",
                                  active ? "bg-white text-zinc-950" : "bg-primary text-white"
                                )}
                              >
                                {badge}
                              </span>
                            ) : null}
                          </div>
                          <span className="leading-none">{label}</span>
                        </button>
                      );
                    })}
                  </nav>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <CitySelector
          open={cityDrawerOpen}
          currentCity={boot?.user.city ?? null}
          topCities={boot?.top_cities ?? []}
          canDismiss={Boolean(boot?.user.city)}
          onOpenChange={setCityDrawerOpen}
          onSelect={handleSelectCity}
        />
      </div>
    </MotionConfig>
  );
}
