import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  RefreshCw,
  Star,
  TrendingUp,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "@/api";
import type { SectionKey } from "@/navigation";
import type { AnalyticsReport, DashboardStats, EventItem, TrackingTaskItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

interface DashboardPageProps {
  onNavigate?: (key: SectionKey) => void;
}

const TRACKING_BADGE: Record<string, "success" | "warning" | "destructive" | "secondary"> = {
  active: "success",
  tickets_found: "success",
  pending_payment: "warning",
  paused: "warning",
  source_error: "destructive",
  completed: "secondary",
  refunded: "destructive",
};

export default function DashboardPage({ onNavigate }: DashboardPageProps) {
  const [data, setData] = useState<DashboardStats | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsReport | null>(null);
  const [trackings, setTrackings] = useState<TrackingTaskItem[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dash, report, tasks, evs] = await Promise.all([
        apiRequest<DashboardStats>("/admin/dashboard"),
        apiRequest<AnalyticsReport>("/admin/analytics"),
        apiRequest<TrackingTaskItem[]>("/admin/monitoring"),
        apiRequest<EventItem[]>("/admin/events"),
      ]);
      setData(dash);
      setAnalytics(report);
      setTrackings(tasks);
      setEvents(evs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ошибка загрузки дашборда");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const logColumns: DataTableColumn<DashboardStats["recent_logs"][number]>[] = [
    {
      key: "created_at",
      header: "Время",
      className: "whitespace-nowrap text-muted-foreground tabular-nums",
      sortValue: (r) => r.created_at,
      render: (r) => new Date(r.created_at).toLocaleString("ru-RU"),
    },
    {
      key: "level",
      header: "Уровень",
      sortValue: (r) => r.level,
      render: (r) => (
        <Badge
          variant={
            r.level === "ERROR" ? "destructive" : r.level === "WARNING" ? "warning" : "success"
          }
        >
          {r.level}
        </Badge>
      ),
    },
    {
      key: "component",
      header: "Компонент",
      sortValue: (r) => r.component,
      render: (r) => <code className="rounded bg-zinc-800/80 px-1.5 py-0.5 text-xs">{r.component}</code>,
    },
    {
      key: "message",
      header: "Сообщение",
      render: (r) => <span className="text-zinc-200">{r.message}</span>,
    },
  ];

  const trackingColumns: DataTableColumn<TrackingTaskItem>[] = [
    {
      key: "id",
      header: "#",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (r) => r.id,
      render: (r) => r.id,
    },
    {
      key: "event",
      header: "Мероприятие",
      sortValue: (r) => r.event_title || "",
      render: (r) => <span className="font-medium text-white">{r.event_title || `#${r.event_id}`}</span>,
    },
    {
      key: "user",
      header: "Telegram ID",
      className: "tabular-nums text-zinc-300",
      sortValue: (r) => r.user_telegram_id || 0,
      render: (r) => r.user_telegram_id ?? "—",
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (r) => r.status,
      render: (r) => <Badge variant={TRACKING_BADGE[r.status] || "secondary"}>{r.status}</Badge>,
    },
    {
      key: "notifications",
      header: "Уведомлений",
      className: "text-right tabular-nums",
      sortValue: (r) => r.notifications_sent_count,
      render: (r) => r.notifications_sent_count,
    },
  ];

  const eventColumns: DataTableColumn<EventItem>[] = [
    {
      key: "title",
      header: "Мероприятие",
      sortValue: (r) => r.title,
      render: (r) => (
        <div>
          <div className="font-medium text-white">{r.title}</div>
          <div className="text-xs text-muted-foreground">
            {r.city || "—"} {r.venue_name ? `· ${r.venue_name}` : ""}
          </div>
        </div>
      ),
    },
    {
      key: "source",
      header: "Источник",
      sortValue: (r) => r.source_code || "",
      render: (r) => <Badge variant="outline">{r.source_code || "—"}</Badge>,
    },
    {
      key: "price",
      header: "Цена от",
      className: "tabular-nums",
      sortValue: (r) => r.min_price_rub ?? 0,
      render: (r) => (r.min_price_rub ? `${r.min_price_rub.toLocaleString("ru-RU")} ₽` : "—"),
    },
    {
      key: "status",
      header: "Наличие",
      sortValue: (r) => (r.has_available_tickets ? 1 : 0),
      render: (r) => (
        <Badge variant={r.has_available_tickets ? "success" : "warning"}>
          {r.has_available_tickets ? "В продаже" : "Sold out"}
        </Badge>
      ),
    },
  ];

  if (error) {
    return (
      <Card className="border-red-500/25 bg-red-500/10 p-5 text-sm text-red-200">
        {error}
      </Card>
    );
  }

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-[132px] rounded-xl" />
          ))}
        </div>
        <Skeleton className="h-[340px] rounded-xl" />
        <Skeleton className="h-[280px] rounded-xl" />
      </div>
    );
  }

  if (!data) return null;

  const funnelChartData = (analytics?.funnel ?? []).map((s) => ({
    name: s.label.length > 16 ? `${s.label.slice(0, 15)}…` : s.label,
    fullLabel: s.label,
    count: s.count,
  }));

  const trafficChartData = (analytics?.traffic ?? []).map((t) => ({
    name: t.utm_source || "direct",
    users: t.users_count,
    paid: t.paid_users_count,
    revenue: t.revenue_stars,
  }));

  return (
    <div className="space-y-6">
      {/* KPI Section Cards (shadcn dashboard-01) */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="bg-gradient-to-b from-card to-zinc-950/60">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Выручка (Telegram Stars)</CardDescription>
            <Badge variant="default" className="gap-1">
              <Star className="h-3 w-3" />
              XTR
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight tabular-nums text-white sm:text-3xl">
              {data.revenue_stars.toLocaleString("ru-RU")} ⭐
            </div>
            <p className="mt-1.5 text-xs text-muted-foreground tabular-nums">
              ≈ {data.revenue_rub_equivalent.toLocaleString("ru-RU")} ₽ ориентир · заказов: {data.paid_orders}
            </p>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-b from-card to-zinc-950/60">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Пользователи</CardDescription>
            <Badge variant="secondary" className="gap-1">
              <Users className="h-3 w-3" />
              Всего
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight tabular-nums text-white sm:text-3xl">
              {data.total_users.toLocaleString("ru-RU")}
            </div>
            <p className="mt-1.5 text-xs text-muted-foreground">
              Возвраты: {data.refunded_orders} · обращений: {data.open_support_tickets}
            </p>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-b from-card to-zinc-950/60">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Активный мониторинг</CardDescription>
            <Badge variant={data.error_trackings > 0 ? "destructive" : "success"} className="gap-1">
              {data.error_trackings > 0 ? (
                <AlertTriangle className="h-3 w-3" />
              ) : (
                <Activity className="h-3 w-3" />
              )}
              {data.error_trackings > 0 ? `${data.error_trackings} ош.` : "OK"}
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight tabular-nums text-white sm:text-3xl">
              {data.active_trackings}
            </div>
            <p className="mt-1.5 text-xs text-muted-foreground">
              Мероприятий в базе: {data.total_events}
            </p>
          </CardContent>
        </Card>

        <Card className="bg-gradient-to-b from-card to-zinc-950/60">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Конверсия воронки</CardDescription>
            <Badge variant="success" className="gap-1">
              <TrendingUp className="h-3 w-3" />
              Оплата
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight tabular-nums text-white sm:text-3xl">
              {data.conversion_check_to_payment}%
            </div>
            <p className="mt-1.5 text-xs text-muted-foreground">
              Старт → бесплатная проверка: {data.conversion_bot_to_check}%
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Interactive Chart Card (Recharts) */}
      <Card>
        <Tabs defaultValue="funnel">
          <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle>Аналитика и динамика</CardTitle>
              <CardDescription className="mt-1">
                События воронки продаж и эффективность источников привлечения
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <TabsList>
                <TabsTrigger value="funnel">Воронка</TabsTrigger>
                <TabsTrigger value="traffic">Трафик</TabsTrigger>
              </TabsList>
              <Button variant="outline" size="icon" className="h-9 w-9" onClick={loadAll} aria-label="Обновить">
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <TabsContent value="funnel" className="mt-0">
              {funnelChartData.length === 0 ? (
                <div className="flex h-[280px] items-center justify-center text-sm text-muted-foreground">
                  Данных по воронке пока нет
                </div>
              ) : (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={funnelChartData} margin={{ top: 10, right: 16, left: -12, bottom: 16 }}>
                      <defs>
                        <linearGradient id="funnelFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#e11d48" stopOpacity={0.45} />
                          <stop offset="95%" stopColor="#e11d48" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                      <XAxis
                        dataKey="name"
                        tick={{ fill: "#a1a1aa", fontSize: 11 }}
                        tickLine={false}
                        axisLine={false}
                        interval={0}
                        angle={-22}
                        textAnchor="end"
                        height={54}
                      />
                      <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} tickLine={false} axisLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#09090b",
                          border: "1px solid rgba(255,255,255,0.12)",
                          borderRadius: 10,
                          fontSize: 12,
                          color: "#f4f4f5",
                        }}
                        formatter={(value: number) => [value, "Событий"]}
                        labelFormatter={(_label, payload) =>
                          payload?.[0]?.payload?.fullLabel || _label
                        }
                      />
                      <Area
                        type="monotone"
                        dataKey="count"
                        stroke="#e11d48"
                        strokeWidth={2}
                        fill="url(#funnelFill)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </TabsContent>

            <TabsContent value="traffic" className="mt-0">
              {trafficChartData.length === 0 ? (
                <div className="flex h-[280px] items-center justify-center text-sm text-muted-foreground">
                  Данных по источникам трафика пока нет — они появятся после переходов с UTM / ref метками.
                </div>
              ) : (
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={trafficChartData} margin={{ top: 10, right: 16, left: -12, bottom: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: "#a1a1aa", fontSize: 12 }} tickLine={false} axisLine={false} />
                      <YAxis tick={{ fill: "#a1a1aa", fontSize: 11 }} tickLine={false} axisLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#09090b",
                          border: "1px solid rgba(255,255,255,0.12)",
                          borderRadius: 10,
                          fontSize: 12,
                          color: "#f4f4f5",
                        }}
                      />
                      <Bar dataKey="users" name="Пользователей" fill="#e11d48" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="paid" name="Оплатили" fill="#10b981" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </TabsContent>
          </CardContent>
        </Tabs>
      </Card>

      {/* Multi-tab DataTable (shadcn dashboard-01) */}
      <Tabs defaultValue="logs">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <TabsList>
            <TabsTrigger value="logs">
              Системный журнал ({data.recent_logs.length})
            </TabsTrigger>
            <TabsTrigger value="trackings">
              Мониторинг ({trackings.length})
            </TabsTrigger>
            <TabsTrigger value="events">
              Мероприятия ({events.length})
            </TabsTrigger>
          </TabsList>

          {onNavigate && (
            <Button variant="ghost" size="sm" onClick={() => onNavigate("monitoring")} className="self-start text-xs">
              Открыть раздел
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>

        <TabsContent value="logs">
          <DataTable
            data={data.recent_logs}
            columns={logColumns}
            rowKey={(r) => r.id}
            searchPlaceholder="Фильтр по компоненту или сообщению..."
            searchText={(r) => `${r.level} ${r.component} ${r.message}`}
            emptyMessage="Системный журнал пока пуст."
            pageSize={8}
          />
        </TabsContent>

        <TabsContent value="trackings">
          <DataTable
            data={trackings}
            columns={trackingColumns}
            rowKey={(r) => r.id}
            searchPlaceholder="Поиск по мероприятию или Telegram ID..."
            searchText={(r) => `${r.event_title ?? ""} ${r.user_telegram_id ?? ""} ${r.status}`}
            emptyMessage="Задач мониторинга пока нет."
            pageSize={8}
          />
        </TabsContent>

        <TabsContent value="events">
          <DataTable
            data={events}
            columns={eventColumns}
            rowKey={(r) => r.id}
            searchPlaceholder="Поиск мероприятия, города, источника..."
            searchText={(r) => `${r.title} ${r.city ?? ""} ${r.venue_name ?? ""} ${r.source_code ?? ""}`}
            emptyMessage="Мероприятия не найдены."
            pageSize={8}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
