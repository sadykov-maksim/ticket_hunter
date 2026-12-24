import { useCallback, useEffect, useState } from "react";
import { Play, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { TrackingTaskItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

const STATUS_BADGE: Record<string, "success" | "warning" | "destructive" | "secondary"> = {
  active: "success",
  tickets_found: "success",
  pending_payment: "warning",
  paused: "warning",
  source_error: "destructive",
  completed: "secondary",
  refunded: "destructive",
};

export default function MonitoringPage() {
  const [tasks, setTasks] = useState<TrackingTaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<TrackingTaskItem[]>("/admin/monitoring");
      setTasks(res);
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

  const triggerCheck = async (eventId: number) => {
    try {
      await apiRequest(`/admin/monitoring/check/${eventId}`, { method: "POST" });
      toast.success(`Задача проверки для мероприятия #${eventId} отправлена в Celery.`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка запуска");
    }
  };

  const columns: DataTableColumn<TrackingTaskItem>[] = [
    {
      key: "id",
      header: "#",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (t) => t.id,
      render: (t) => t.id,
    },
    {
      key: "event",
      header: "Мероприятие",
      sortValue: (t) => t.event_title || "",
      render: (t) => <span className="font-medium text-white">{t.event_title || `#${t.event_id}`}</span>,
    },
    {
      key: "user",
      header: "Telegram ID",
      className: "tabular-nums",
      sortValue: (t) => t.user_telegram_id || 0,
      render: (t) => t.user_telegram_id ?? "—",
    },
    {
      key: "filters",
      header: "Фильтры",
      render: (t) => (
        <span className="text-xs text-zinc-300">
          {t.filters
            ? `${t.filters.quantity} бил. · до ${t.filters.max_price_per_ticket ?? "∞"} ₽ · ${t.filters.category || "Любая"}`
            : "—"}
        </span>
      ),
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (t) => t.status,
      render: (t) => <Badge variant={STATUS_BADGE[t.status] || "secondary"}>{t.status}</Badge>,
    },
    {
      key: "notifications",
      header: "Уведомл.",
      className: "tabular-nums",
      sortValue: (t) => t.notifications_sent_count,
      render: (t) => t.notifications_sent_count,
    },
    {
      key: "error",
      header: "Ошибка",
      render: (t) =>
        t.last_error ? (
          <span className="text-xs text-red-300">{t.last_error}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (t) => (
        <Button size="sm" onClick={() => triggerCheck(t.event_id)}>
          <Play className="h-3 w-3" />
          Проверить
        </Button>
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
        data={tasks}
        columns={columns}
        rowKey={(t) => t.id}
        searchPlaceholder="Поиск по мероприятию, статусу, Telegram ID..."
        searchText={(t) => `${t.event_title ?? ""} ${t.status} ${t.user_telegram_id ?? ""} ${t.last_error ?? ""}`}
        emptyMessage={loading ? "Загрузка…" : "Задач мониторинга пока нет."}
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
