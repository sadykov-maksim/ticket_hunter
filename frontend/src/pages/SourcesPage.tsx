import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { SourceItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function SourcesPage() {
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<SourceItem[]>("/admin/sources");
      setSources(res);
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

  const toggleSource = async (s: SourceItem) => {
    try {
      await apiRequest(`/admin/sources/${s.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_enabled: !s.is_enabled }),
      });
      toast.success(s.is_enabled ? `Источник «${s.name}» отключён` : `Источник «${s.name}» включён`);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка обновления");
    }
  };

  const healthVariant = (status: string): "success" | "destructive" | "warning" | "secondary" => {
    if (status === "ok") return "success";
    if (status === "error") return "destructive";
    if (status === "degraded") return "warning";
    return "secondary";
  };

  const columns: DataTableColumn<SourceItem>[] = [
    {
      key: "name",
      header: "Оператор",
      sortValue: (s) => s.name,
      render: (s) => (
        <div>
          <div className="font-medium text-white">{s.name}</div>
          <div className="text-xs text-muted-foreground">{s.base_url}</div>
        </div>
      ),
    },
    {
      key: "code",
      header: "Код",
      sortValue: (s) => s.code,
      render: (s) => <code className="rounded bg-zinc-800/80 px-1.5 py-0.5 text-xs">{s.code}</code>,
    },
    {
      key: "health",
      header: "Статус",
      sortValue: (s) => s.health_status,
      render: (s) => (
        <div className="space-y-1">
          <Badge variant={healthVariant(s.health_status)}>{s.health_status}</Badge>
          {s.last_error && <div className="max-w-[220px] text-[11px] text-red-300">{s.last_error}</div>}
        </div>
      ),
    },
    {
      key: "interval",
      header: "Интервал",
      className: "tabular-nums whitespace-nowrap",
      sortValue: (s) => s.check_interval_seconds,
      render: (s) => `${s.check_interval_seconds} сек.`,
    },
    {
      key: "notes",
      header: "Примечания по API / условиям",
      render: (s) => <p className="max-w-sm text-xs text-muted-foreground">{s.notes || "—"}</p>,
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (s) => (
        <Button variant={s.is_enabled ? "destructive" : "success"} size="sm" onClick={() => toggleSource(s)}>
          {s.is_enabled ? "Отключить" : "Включить"}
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
        data={sources}
        columns={columns}
        rowKey={(s) => s.id}
        searchPlaceholder="Поиск оператора или кода..."
        searchText={(s) => `${s.name} ${s.code} ${s.health_status} ${s.notes ?? ""}`}
        emptyMessage={loading ? "Загрузка…" : "Источников пока нет."}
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
