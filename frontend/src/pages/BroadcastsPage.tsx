import { FormEvent, useCallback, useEffect, useState } from "react";
import { Send } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { BroadcastItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function BroadcastsPage() {
  const [items, setItems] = useState<BroadcastItem[]>([]);
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    apiRequest<BroadcastItem[]>("/admin/broadcasts")
      .then((res) => {
        setItems(res);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSending(true);
    try {
      await apiRequest("/admin/broadcasts", {
        method: "POST",
        body: JSON.stringify({ title, message }),
      });
      setTitle("");
      setMessage("");
      toast.success("Рассылка поставлена в очередь Celery.");
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Ошибка рассылки");
    } finally {
      setSending(false);
    }
  };

  const columns: DataTableColumn<BroadcastItem>[] = [
    {
      key: "id",
      header: "#",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (b) => b.id,
      render: (b) => b.id,
    },
    {
      key: "title",
      header: "Заголовок",
      sortValue: (b) => b.title,
      render: (b) => <span className="font-medium text-white">{b.title}</span>,
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (b) => b.status,
      render: (b) => <Badge variant="default">{b.status}</Badge>,
    },
    {
      key: "recipients",
      header: "Получателей",
      className: "tabular-nums",
      sortValue: (b) => b.recipients_count,
      render: (b) => b.recipients_count,
    },
    {
      key: "stats",
      header: "Успешно / Ошибок",
      className: "tabular-nums",
      render: (b) => (
        <span>
          <span className="text-emerald-300">{b.sent_count}</span>
          {" / "}
          <span className="text-red-300">{b.failed_count}</span>
        </span>
      ),
    },
    {
      key: "date",
      header: "Дата",
      className: "whitespace-nowrap text-xs text-muted-foreground tabular-nums",
      sortValue: (b) => b.created_at,
      render: (b) => new Date(b.created_at).toLocaleString("ru-RU"),
    },
  ];

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Новая рассылка</CardTitle>
          <CardDescription>Отправляется только пользователям с включённым согласием (marketing_opt_in)</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400">Заголовок</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Например: Новые концерты в марте"
                required
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400">Текст сообщения (поддерживается HTML)</label>
              <Textarea
                rows={4}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Введите текст рассылки…"
                required
              />
            </div>
            <Button type="submit" disabled={sending}>
              <Send className="h-4 w-4" />
              {sending ? "Отправка…" : "Отправить рассылку"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <DataTable
        data={items}
        columns={columns}
        rowKey={(b) => b.id}
        searchPlaceholder="Поиск по заголовку рассылки..."
        searchText={(b) => `${b.title} ${b.status}`}
        emptyMessage="Рассылок пока не было."
      />
    </div>
  );
}
