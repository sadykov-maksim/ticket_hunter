import { FormEvent, useCallback, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { PromoCodeItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { DataTable, type DataTableColumn } from "@/components/DataTable";

export default function PromoCodesPage() {
  const [promos, setPromos] = useState<PromoCodeItem[]>([]);
  const [code, setCode] = useState("");
  const [discount, setDiscount] = useState(15);
  const [maxUses, setMaxUses] = useState(100);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    apiRequest<PromoCodeItem[]>("/admin/promocodes")
      .then((res) => {
        setPromos(res);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const createPromo = async (e: FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await apiRequest("/admin/promocodes", {
        method: "POST",
        body: JSON.stringify({ code: code.trim().toUpperCase(), discount_percent: discount, max_uses: maxUses }),
      });
      setCode("");
      toast.success("Промокод создан.");
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Ошибка создания промокода");
    } finally {
      setCreating(false);
    }
  };

  const toggle = async (p: PromoCodeItem) => {
    try {
      await apiRequest(`/admin/promocodes/${p.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !p.is_active }),
      });
      toast.success(p.is_active ? `Промокод ${p.code} отключён` : `Промокод ${p.code} включён`);
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Ошибка обновления");
    }
  };

  const columns: DataTableColumn<PromoCodeItem>[] = [
    {
      key: "code",
      header: "Код",
      sortValue: (p) => p.code,
      render: (p) => <code className="rounded bg-zinc-800/80 px-2 py-0.5 text-xs font-semibold text-white">{p.code}</code>,
    },
    {
      key: "discount",
      header: "Скидка",
      className: "tabular-nums",
      sortValue: (p) => p.discount_percent,
      render: (p) => <Badge variant="default">-{p.discount_percent}%</Badge>,
    },
    {
      key: "used",
      header: "Использовано",
      className: "tabular-nums",
      sortValue: (p) => p.used_count,
      render: (p) => `${p.used_count} / ${p.max_uses ?? "∞"}`,
    },
    {
      key: "status",
      header: "Статус",
      sortValue: (p) => (p.is_active ? 1 : 0),
      render: (p) => (
        <Badge variant={p.is_active ? "success" : "destructive"}>
          {p.is_active ? "Активен" : "Отключён"}
        </Badge>
      ),
    },
    {
      key: "actions",
      header: "Действия",
      className: "text-right",
      render: (p) => (
        <Button variant={p.is_active ? "destructive" : "success"} size="sm" onClick={() => toggle(p)}>
          {p.is_active ? "Отключить" : "Включить"}
        </Button>
      ),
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
          <CardTitle>Создать промокод</CardTitle>
          <CardDescription>Скидка применяется при оплате мониторинга в Mini App</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={createPromo} className="grid grid-cols-1 gap-4 sm:grid-cols-4 sm:items-end">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400">Код</label>
              <Input
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="PROMO20"
                required
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400">Скидка (%)</label>
              <Input
                type="number"
                min={1}
                max={99}
                value={discount}
                onChange={(e) => setDiscount(Number(e.target.value))}
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-zinc-400">Лимит использований</label>
              <Input
                type="number"
                min={1}
                value={maxUses}
                onChange={(e) => setMaxUses(Number(e.target.value))}
              />
            </div>
            <Button type="submit" disabled={creating}>
              <Plus className="h-4 w-4" />
              {creating ? "Создание…" : "Создать"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <DataTable
        data={promos}
        columns={columns}
        rowKey={(p) => p.id}
        searchPlaceholder="Поиск по коду..."
        searchText={(p) => p.code}
        emptyMessage="Промокодов пока нет."
      />
    </div>
  );
}
