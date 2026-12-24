import { useCallback, useEffect, useState } from "react";
import { MessageSquareReply, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { SupportItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function SupportPage() {
  const [tickets, setTickets] = useState<SupportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [replyTarget, setReplyTarget] = useState<SupportItem | null>(null);
  const [replyText, setReplyText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<SupportItem[]>("/admin/support");
      setTickets(res);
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

  const submitReply = async () => {
    if (!replyTarget || !replyText.trim()) return;
    setSubmitting(true);
    try {
      await apiRequest(`/admin/support/${replyTarget.id}/reply`, {
        method: "POST",
        body: JSON.stringify({ reply: replyText.trim(), status: "closed" }),
      });
      toast.success(`Ответ на обращение #${replyTarget.id} сохранён и отправлен в Telegram.`);
      setReplyTarget(null);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка отправки ответа");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: DataTableColumn<SupportItem>[] = [
    {
      key: "id",
      header: "#",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (t) => t.id,
      render: (t) => t.id,
    },
    {
      key: "user",
      header: "Пользователь",
      sortValue: (t) => t.username || String(t.user_telegram_id ?? ""),
      render: (t) => (
        <span className="font-medium text-white">
          {t.username ? `@${t.username}` : t.user_telegram_id}
        </span>
      ),
    },
    {
      key: "message",
      header: "Сообщение",
      render: (t) => <div className="max-w-sm text-zinc-200">{t.message}</div>,
    },
    {
      key: "reply",
      header: "Ответ",
      render: (t) => (
        <div className="max-w-xs text-xs text-muted-foreground">{t.admin_reply || "—"}</div>
      ),
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (t) => t.status,
      render: (t) => (
        <Badge variant={t.status === "open" ? "warning" : "success"}>{t.status}</Badge>
      ),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (t) => (
        <Button
          size="sm"
          onClick={() => {
            setReplyText(t.admin_reply || "");
            setReplyTarget(t);
          }}
        >
          <MessageSquareReply className="h-3.5 w-3.5" />
          Ответить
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
        data={tickets}
        columns={columns}
        rowKey={(t) => t.id}
        searchPlaceholder="Поиск по пользователю или тексту обращения..."
        searchText={(t) => `${t.username ?? ""} ${t.user_telegram_id ?? ""} ${t.message} ${t.status}`}
        emptyMessage={loading ? "Загрузка…" : "Обращений пока нет."}
        toolbarExtra={
          <Button variant="outline" size="sm" onClick={load}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Обновить
          </Button>
        }
      />

      <Dialog open={Boolean(replyTarget)} onOpenChange={(o) => !o && setReplyTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Ответ на обращение #{replyTarget?.id}</DialogTitle>
            <DialogDescription>
              {replyTarget?.username ? `@${replyTarget.username}` : replyTarget?.user_telegram_id}:{" "}
              {replyTarget?.message}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-zinc-300">Текст ответа (отправится в Telegram)</label>
            <Textarea
              rows={4}
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Напишите ответ пользователю…"
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setReplyTarget(null)}>
              Отмена
            </Button>
            <Button onClick={submitReply} disabled={submitting || !replyText.trim()}>
              {submitting ? "Отправка…" : "Отправить ответ"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
