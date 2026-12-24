import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { UserItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function UsersPage() {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<UserItem[]>("/admin/users");
      setUsers(res);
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

  const toggleBlock = async (u: UserItem) => {
    try {
      await apiRequest(`/admin/users/${u.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_blocked: !u.is_blocked }),
      });
      toast.success(u.is_blocked ? "Пользователь разблокирован" : "Пользователь заблокирован");
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка обновления");
    }
  };

  const columns: DataTableColumn<UserItem>[] = [
    {
      key: "id",
      header: "ID",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (u) => u.id,
      render: (u) => u.id,
    },
    {
      key: "telegram",
      header: "Telegram",
      sortValue: (u) => u.telegram_id,
      render: (u) => (
        <div>
          <div className="font-medium text-white tabular-nums">{u.telegram_id}</div>
          <div className="text-xs text-muted-foreground">{u.username ? `@${u.username}` : "—"}</div>
        </div>
      ),
    },
    {
      key: "name",
      header: "Имя",
      sortValue: (u) => [u.first_name, u.last_name].filter(Boolean).join(" "),
      render: (u) => [u.first_name, u.last_name].filter(Boolean).join(" ") || "—",
    },
    {
      key: "city",
      header: "Город",
      sortValue: (u) => u.city || "",
      render: (u) => (u.city ? <Badge variant="default">{u.city}</Badge> : <span className="text-muted-foreground">Все города</span>),
    },
    {
      key: "trackings",
      header: "Отслеживаний",
      className: "tabular-nums",
      sortValue: (u) => u.trackings_count,
      render: (u) => u.trackings_count,
    },
    {
      key: "payments",
      header: "Оплачено",
      className: "tabular-nums",
      sortValue: (u) => u.payments_total_stars,
      render: (u) => `${u.payments_total_stars} ⭐`,
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (u) => (u.is_blocked ? 1 : 0),
      render: (u) => (
        <Badge variant={u.is_blocked ? "destructive" : "success"}>
          {u.is_blocked ? "Заблокирован" : "Активен"}
        </Badge>
      ),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (u) => (
        <Button variant={u.is_blocked ? "outline" : "destructive"} size="sm" onClick={() => toggleBlock(u)}>
          {u.is_blocked ? "Разблокировать" : "Заблокировать"}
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
        data={users}
        columns={columns}
        rowKey={(u) => u.id}
        searchPlaceholder="Поиск по имени, @username, городу, Telegram ID..."
        searchText={(u) => `${u.telegram_id} ${u.username ?? ""} ${u.first_name ?? ""} ${u.last_name ?? ""} ${u.city ?? ""}`}
        emptyMessage={loading ? "Загрузка…" : "Пока нет пользователей."}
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
