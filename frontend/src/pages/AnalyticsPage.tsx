import { useEffect, useState } from "react";
import { Repeat, RotateCcw, Star, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "@/api";
import type { AnalyticsReport } from "@/types";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsReport | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest<AnalyticsReport>("/admin/analytics")
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-200">
        {error}
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-[116px] rounded-xl" />
          ))}
        </div>
        <Skeleton className="h-[340px] rounded-xl" />
      </div>
    );
  }

  const maxCount = Math.max(1, ...data.funnel.map((s) => s.count));

  const funnelChartData = data.funnel.map((s) => ({
    name: s.event_name,
    label: s.label,
    count: s.count,
  }));

  const trafficColumns: DataTableColumn<AnalyticsReport["traffic"][number]>[] = [
    {
      key: "source",
      header: "Источник",
      sortValue: (r) => r.utm_source,
      render: (r) => <span className="font-medium text-white">{r.utm_source}</span>,
    },
    {
      key: "campaign",
      header: "Кампания",
      sortValue: (r) => r.utm_campaign,
      render: (r) => <span className="text-zinc-300">{r.utm_campaign}</span>,
    },
    {
      key: "users",
      header: "Пользователи",
      className: "tabular-nums",
      sortValue: (r) => r.users_count,
      render: (r) => r.users_count,
    },
    {
      key: "paid",
      header: "Оплатили",
      className: "tabular-nums",
      sortValue: (r) => r.paid_users_count,
      render: (r) => r.paid_users_count,
    },
    {
      key: "revenue",
      header: "Выручка",
      className: "tabular-nums font-medium text-white",
      sortValue: (r) => r.revenue_stars,
      render: (r) => `${r.revenue_stars} ⭐`,
    },
    {
      key: "arpu",
      header: "ARPU",
      className: "tabular-nums",
      sortValue: (r) => r.arpu_stars,
      render: (r) => `${r.arpu_stars} ⭐`,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Summary KPI cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Средний чек</CardDescription>
            <Star className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tabular-nums text-white">{data.summary.avg_check_stars} ⭐</div>
            <p className="mt-1 text-xs text-muted-foreground tabular-nums">≈ {data.summary.avg_check_rub} ₽</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">ARPU</CardDescription>
            <TrendingUp className="h-4 w-4 text-emerald-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tabular-nums text-white">{data.summary.arpu_stars} ⭐</div>
            <p className="mt-1 text-xs text-muted-foreground">Доход на пользователя</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Доля возвратов</CardDescription>
            <RotateCcw className="h-4 w-4 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tabular-nums text-white">{data.summary.refund_rate_pct}%</div>
            <p className="mt-1 text-xs text-muted-foreground">От оплаченных заказов</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardDescription className="text-xs font-medium">Повторные покупки</CardDescription>
            <Repeat className="h-4 w-4 text-zinc-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tabular-nums text-white">{data.summary.repeat_purchases}</div>
            <p className="mt-1 text-xs text-muted-foreground">Событий repeat_purchase</p>
          </CardContent>
        </Card>
      </div>

      {/* Recharts Funnel Chart */}
      <Card>
        <CardHeader>
          <CardTitle>График воронки продаж</CardTitle>
          <CardDescription>Распределение пользователей по 14 событиям воронки</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-[320px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnelChartData} margin={{ top: 8, right: 16, left: -12, bottom: 24 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fill: "#a1a1aa", fontSize: 10 }}
                  tickLine={false}
                  axisLine={false}
                  interval={0}
                  angle={-25}
                  textAnchor="end"
                  height={64}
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
                  formatter={(v: number) => [v, "Событий"]}
                  labelFormatter={(_l, payload) => payload?.[0]?.payload?.label || _l}
                />
                <Bar dataKey="count" fill="#e11d48" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Breakdown list */}
          <div className="mt-6 divide-y divide-white/[0.06] border-t border-white/[0.06]">
            {data.funnel.map((step) => (
              <div key={step.event_name} className="grid grid-cols-1 gap-2 py-2.5 sm:grid-cols-[240px_1fr_56px] sm:items-center">
                <div>
                  <div className="text-sm font-medium text-zinc-100">{step.label}</div>
                  <code className="text-[11px] text-muted-foreground">{step.event_name}</code>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-800">
                  <div
                    className="h-full rounded-full bg-primary transition-all"
                    style={{ width: `${Math.max(step.count ? 2 : 0, (step.count / maxCount) * 100)}%` }}
                  />
                </div>
                <div className="text-right text-sm font-semibold tabular-nums text-white">{step.count}</div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Traffic attribution table */}
      <div className="space-y-3">
        <div>
          <h3 className="text-base font-semibold text-white">Источники трафика (UTM / Referral)</h3>
          <p className="text-xs text-muted-foreground">Атрибуция через start-параметры Telegram-бота</p>
        </div>
        <DataTable
          data={data.traffic}
          columns={trafficColumns}
          rowKey={(r) => `${r.utm_source}-${r.utm_campaign}`}
          searchPlaceholder="Поиск источника или кампании..."
          searchText={(r) => `${r.utm_source} ${r.utm_campaign}`}
          emptyMessage="Пока нет данных по источникам трафика."
        />
      </div>
    </div>
  );
}
