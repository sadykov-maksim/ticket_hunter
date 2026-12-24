import { useCallback, useEffect, useState } from "react";
import { RefreshCw, Star } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { EventItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function EventsPage() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<EventItem[]>("/admin/events");
      setEvents(res);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка загрузки");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const togglePopular = async (ev: EventItem) => {
    try {
      await apiRequest(`/admin/events/${ev.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_popular: !ev.is_popular }),
      });
      toast.success(ev.is_popular ? "Убрано из популярных" : "Добавлено в популярные");
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка обновления");
    }
  };

  const toggleMockTickets = async (ev: EventItem) => {
    try {
      await apiRequest(`/admin/monitoring/mock-toggle/${ev.id}`, {
        method: "POST",
        body: JSON.stringify({
          has_tickets: !ev.has_available_tickets,
          category: "Танцпол",
          price_rub: 4500,
          quantity: 4,
          adjacent_available: true,
        }),
      });
      toast.success(`Для «${ev.title}» статус обновлён и поставлена проверка в Celery.`);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка переключения");
    }
  };

  const columns: DataTableColumn<EventItem>[] = [
    {
      key: "title",
      header: "Мероприятие",
      sortValue: (ev) => ev.title,
      render: (ev) => (
        <div>
          <div className="font-medium text-white">{ev.title}</div>
          <div className="text-xs text-muted-foreground">
            {ev.starts_at ? new Date(ev.starts_at).toLocaleDateString("ru-RU") : "—"}
          </div>
        </div>
      ),
    },
    {
      key: "source",
      header: "Источник",
      sortValue: (ev) => ev.source_code || "",
      render: (ev) => <Badge variant="outline">{ev.source_code || "—"}</Badge>,
    },
    {
      key: "city",
      header: "Город / Площадка",
      sortValue: (ev) => ev.city || "",
      render: (ev) => (
        <div>
          <div>{ev.city || "—"}</div>
          <div className="text-xs text-muted-foreground">{ev.venue_name || ""}</div>
        </div>
      ),
    },
    {
      key: "price",
      header: "Цена от",
      className: "tabular-nums",
      sortValue: (ev) => ev.min_price_rub ?? 0,
      render: (ev) => (ev.min_price_rub ? `${ev.min_price_rub.toLocaleString("ru-RU")} ₽` : "—"),
    },
    {
      key: "status",
      header: "Наличие",
      sortValue: (ev) => (ev.has_available_tickets ? 1 : 0),
      render: (ev) => (
        <Badge variant={ev.has_available_tickets ? "success" : "warning"}>
          {ev.has_available_tickets ? "Есть билеты" : "Sold out"}
        </Badge>
      ),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (ev) => (
        <div className="flex flex-wrap justify-end gap-1.5">
          <Button variant={ev.is_popular ? "default" : "outline"} size="sm" onClick={() => togglePopular(ev)}>
            <Star className={`h-3.5 w-3.5 ${ev.is_popular ? "fill-current" : ""}`} />
            {ev.is_popular ? "Популярное" : "В топ"}
          </Button>
          {ev.source_code === "mock" && (
            <Button
              variant={ev.has_available_tickets ? "destructive" : "success"}
              size="sm"
              onClick={() => toggleMockTickets(ev)}
            >
              {ev.has_available_tickets ? "Сделать sold out" : "Вернуть билеты"}
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          {error}
        </div>
      )}
      <DataTable
        data={events}
        columns={columns}
        rowKey={(ev) => ev.id}
        searchPlaceholder="Поиск по названию, городу, площадке..."
        searchText={(ev) => `${ev.title} ${ev.city ?? ""} ${ev.venue_name ?? ""} ${ev.source_code ?? ""}`}
        emptyMessage={loading ? "Загрузка…" : "Мероприятий пока нет."}
        toolbarExtra={
          <Button variant="outline" size="sm" onClick={load}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Обновить
          </Button>
        }
      />
    </div>
  );
}
