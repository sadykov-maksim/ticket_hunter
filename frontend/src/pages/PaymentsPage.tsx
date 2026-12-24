import { useCallback, useEffect, useState } from "react";
import { RefreshCw, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { PaymentItem } from "@/types";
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

export default function PaymentsPage() {
  const [payments, setPayments] = useState<PaymentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refundTarget, setRefundTarget] = useState<PaymentItem | null>(null);
  const [reason, setReason] = useState("Невозможность оказания услуги");
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<PaymentItem[]>("/admin/payments");
      setPayments(res);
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

  const confirmRefund = async () => {
    if (!refundTarget || !reason.trim()) return;
    setSubmitting(true);
    try {
      await apiRequest(`/admin/payments/${refundTarget.id}/refund`, {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() }),
      });
      toast.success(`Возврат по платежу #${refundTarget.id} оформлен.`);
      setRefundTarget(null);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка возврата");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: DataTableColumn<PaymentItem>[] = [
    {
      key: "id",
      header: "#",
      className: "w-14 tabular-nums text-muted-foreground",
      sortValue: (p) => p.id,
      render: (p) => p.id,
    },
    {
      key: "user",
      header: "Telegram ID",
      className: "tabular-nums",
      sortValue: (p) => p.user_telegram_id || 0,
      render: (p) => p.user_telegram_id ?? "—",
    },
    {
      key: "task",
      header: "Задача",
      className: "tabular-nums",
      sortValue: (p) => p.tracking_task_id,
      render: (p) => `#${p.tracking_task_id}`,
    },
    {
      key: "amount",
      header: "Сумма",
      className: "tabular-nums",
      sortValue: (p) => p.amount_stars,
      render: (p) => (
        <span>
          <span className="font-semibold text-white">{p.amount_stars} ⭐</span>{" "}
          <span className="text-xs text-muted-foreground">(~{p.rub_equivalent} ₽)</span>
        </span>
      ),
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (p) => p.status,
      render: (p) => (
        <Badge variant={p.status === "paid" ? "success" : p.status === "refunded" ? "destructive" : "warning"}>
          {p.status}
        </Badge>
      ),
    },
    {
      key: "charge",
      header: "Charge ID",
      render: (p) => (
        <code className="text-xs text-zinc-400">{p.telegram_payment_charge_id || "—"}</code>
      ),
    },
    {
      key: "date",
      header: "Дата",
      className: "whitespace-nowrap text-xs text-muted-foreground tabular-nums",
      sortValue: (p) => p.created_at,
      render: (p) => new Date(p.created_at).toLocaleString("ru-RU"),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (p) =>
        p.status === "paid" ? (
          <Button
            variant="destructive"
            size="sm"
            onClick={() => {
              setReason("Невозможность оказания услуги");
              setRefundTarget(p);
            }}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Возврат
          </Button>
        ) : (
          <span className="text-muted-foreground">—</span>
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
        data={payments}
        columns={columns}
        rowKey={(p) => p.id}
        searchPlaceholder="Поиск по Telegram ID, Charge ID, статусу..."
        searchText={(p) => `${p.id} ${p.user_telegram_id ?? ""} ${p.status} ${p.telegram_payment_charge_id ?? ""}`}
        emptyMessage={loading ? "Загрузка…" : "Платежей пока нет."}
        toolbarExtra={
          <Button variant="outline" size="sm" onClick={load}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Обновить
          </Button>
        }
      />

      <Dialog open={Boolean(refundTarget)} onOpenChange={(o) => !o && setRefundTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Возврат по платежу #{refundTarget?.id}</DialogTitle>
            <DialogDescription>
              Будет выполнен возврат {refundTarget?.amount_stars} ⭐ через Telegram Stars (refundStarPayment).
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-zinc-300">Причина возврата</label>
            <Textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRefundTarget(null)}>
              Отмена
            </Button>
            <Button variant="destructive" onClick={confirmRefund} disabled={submitting || !reason.trim()}>
              {submitting ? "Выполняется…" : "Подтвердить возврат"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
