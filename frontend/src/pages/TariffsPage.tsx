import { useCallback, useEffect, useState } from "react";
import { Save } from "lucide-react";
import { toast } from "sonner";
import { apiRequest } from "@/api";
import type { TariffItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function TariffsPage() {
  const [tariffs, setTariffs] = useState<TariffItem[]>([]);
  const [error, setError] = useState("");
  const [savingId, setSavingId] = useState<number | null>(null);

  const load = useCallback(() => {
    apiRequest<TariffItem[]>("/admin/tariffs")
      .then((res) => {
        setTariffs(res);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  const saveTariff = async (t: TariffItem) => {
    setSavingId(t.id);
    try {
      await apiRequest(`/admin/tariffs/${t.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          stars_price: t.stars_price,
          rub_reference_price: t.rub_reference_price,
          check_interval_seconds: t.check_interval_seconds,
          name: t.name,
        }),
      });
      toast.success(`Тариф «${t.name}» сохранён.`);
      load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Ошибка сохранения");
    } finally {
      setSavingId(null);
    }
  };

  const updateLocal = (id: number, patch: Partial<TariffItem>) => {
    setTariffs((prev) => prev.map((t) => (t.id === id ? { ...t, ...patch } : t)));
  };

  return (
    <div className="space-y-4">
      {error && (
        <div className="rounded-xl border border-red-500/25 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          {error}
        </div>
      )}
      {tariffs.map((t) => (
        <Card key={t.id}>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>{t.name}</CardTitle>
              <CardDescription className="mt-1">{t.description || `Код: ${t.code}`}</CardDescription>
            </div>
            <Badge variant={t.is_active ? "success" : "secondary"}>{t.is_active ? "Активен" : "Выключен"}</Badge>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-400">Название</label>
                <Input value={t.name} onChange={(e) => updateLocal(t.id, { name: e.target.value })} />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-400">Стоимость (Telegram Stars ⭐)</label>
                <Input
                  type="number"
                  value={t.stars_price}
                  onChange={(e) => updateLocal(t.id, { stars_price: Number(e.target.value) })}
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-400">Ориентир в рублях (₽)</label>
                <Input
                  type="number"
                  value={t.rub_reference_price}
                  onChange={(e) => updateLocal(t.id, { rub_reference_price: Number(e.target.value) })}
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-zinc-400">Интервал проверки (сек.)</label>
                <Input
                  type="number"
                  min={30}
                  value={t.check_interval_seconds}
                  onChange={(e) => updateLocal(t.id, { check_interval_seconds: Number(e.target.value) })}
                />
              </div>
            </div>
            <Button onClick={() => saveTariff(t)} disabled={savingId === t.id}>
              <Save className="h-4 w-4" />
              {savingId === t.id ? "Сохранение…" : "Сохранить изменения"}
            </Button>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
