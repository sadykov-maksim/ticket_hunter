import { ArrowLeft, Check, RefreshCw, ShieldCheck, Star, Tag } from "lucide-react";
import { motion } from "framer-motion";
import type { EventItem } from "@/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { formatDate, formatRub } from "@/utils/format";

const CATEGORIES = ["Любая категория", "Танцпол", "Фан-зона", "Сидячие места", "VIP"];
const QUICK_PRICES = [3000, 5000, 8000, 12000];

interface TrackingConfigPageProps {
  event: EventItem;
  checkIntervalSeconds: number;
  rubReferencePrice: number;
  quantity: number;
  maxPrice: number;
  category: string;
  adjacentOnly: boolean;
  promoInput: string;
  appliedPromo: { code: string; discount: number; stars: number } | null;
  effectiveStars: number;
  loading: boolean;
  onBack: () => void;
  onChangeQuantity: (n: number) => void;
  onChangeMaxPrice: (p: number) => void;
  onChangeCategory: (c: string) => void;
  onChangeAdjacent: (v: boolean) => void;
  onChangePromoInput: (v: string) => void;
  onApplyPromo: () => void;
  onCheckout: () => void;
}

export function TrackingConfigPage({
  event,
  checkIntervalSeconds,
  rubReferencePrice,
  quantity,
  maxPrice,
  category,
  adjacentOnly,
  promoInput,
  appliedPromo,
  effectiveStars,
  loading,
  onBack,
  onChangeQuantity,
  onChangeMaxPrice,
  onChangeCategory,
  onChangeAdjacent,
  onChangePromoInput,
  onApplyPromo,
  onCheckout,
}: TrackingConfigPageProps) {
  return (
    <motion.div
      initial={{ opacity: 0, x: 24 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 24 }}
      transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
      className="min-h-dvh pb-32"
    >
      <div className="sticky top-0 z-30 border-b border-white/[0.06] bg-background/85 backdrop-blur-xl">
        <div className="mx-auto flex h-14 max-w-2xl items-center px-4">
          <Button variant="ghost" size="sm" onClick={onBack} className="-ml-2 gap-1.5 text-[14px]">
            <ArrowLeft className="h-4 w-4" />
            К мероприятию
          </Button>
        </div>
      </div>

      <div className="mx-auto max-w-2xl px-4 pt-5 space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Настройка мониторинга</h1>
          <p className="mt-1 text-[15px] text-zinc-400">
            {event.title} · {event.city || "—"} · {formatDate(event.starts_at)}
          </p>
        </div>

        <Card className="p-5 space-y-6">
          {/* Quantity */}
          <div>
            <div className="mb-2.5 text-[14px] font-semibold text-zinc-100">Количество билетов</div>
            <div className="grid grid-cols-4 gap-2.5">
              {[1, 2, 3, 4].map((n) => (
                <button
                  key={n}
                  onClick={() => onChangeQuantity(n)}
                  className={cn(
                    "h-12 rounded-xl border text-[15px] font-semibold transition tabular-nums",
                    quantity === n
                      ? "border-primary bg-primary text-white"
                      : "border-white/[0.08] bg-zinc-900 text-zinc-200 hover:bg-zinc-800"
                  )}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <Separator />

          {/* Price */}
          <div>
            <div className="mb-2 flex items-center justify-between">
              <span className="text-[14px] font-semibold text-zinc-100">Максимальная цена за билет</span>
              <span className="text-[16px] font-bold text-zinc-50 tabular-nums">{formatRub(maxPrice)}</span>
            </div>
            <Slider
              min={1500}
              max={25000}
              step={500}
              value={[maxPrice]}
              onValueChange={([v]) => onChangeMaxPrice(v)}
            />
            <div className="mt-2.5 grid grid-cols-4 gap-2">
              {QUICK_PRICES.map((p) => (
                <button
                  key={p}
                  onClick={() => onChangeMaxPrice(p)}
                  className={cn(
                    "h-9 rounded-lg border text-[13px] font-medium tabular-nums transition",
                    maxPrice === p
                      ? "border-primary bg-primary/15 text-rose-300"
                      : "border-white/[0.08] bg-zinc-900 text-zinc-300 hover:bg-zinc-800"
                  )}
                >
                  до {p / 1000}k
                </button>
              ))}
            </div>
          </div>

          {event.supports_categories && (
            <>
              <Separator />
              <div>
                <div className="mb-2.5 text-[14px] font-semibold text-zinc-100">Категория билетов</div>
                <div className="flex flex-wrap gap-2">
                  {CATEGORIES.map((c) => (
                    <button
                      key={c}
                      onClick={() => onChangeCategory(c)}
                      className={cn(
                        "rounded-full border px-4 py-2 text-[14px] font-medium transition",
                        category === c
                          ? "border-primary bg-primary text-white"
                          : "border-white/[0.08] bg-zinc-900 text-zinc-200 hover:bg-zinc-800"
                      )}
                    >
                      {c}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {event.supports_adjacent && (
            <>
              <Separator />
              <div className="flex items-center justify-between gap-4">
                <div>
                  <div className="text-[15px] font-semibold text-zinc-100">Только соседние места</div>
                  <div className="text-[13px] text-zinc-400">
                    Присылать уведомление, только если места рядом
                  </div>
                </div>
                <Switch checked={adjacentOnly} onCheckedChange={onChangeAdjacent} />
              </div>
            </>
          )}

          <Separator />

          {/* Promo */}
          <div>
            <div className="mb-2 flex items-center gap-1.5 text-[14px] font-semibold text-zinc-100">
              <Tag className="h-4 w-4 text-zinc-400" />
              Промокод
            </div>
            <div className="flex gap-2">
              <Input
                placeholder="Например, HUNTER15"
                value={promoInput}
                onChange={(e) => onChangePromoInput(e.target.value.toUpperCase())}
                className="text-[15px]"
              />
              <Button variant="secondary" type="button" onClick={onApplyPromo} className="px-5">
                Применить
              </Button>
            </div>
            {appliedPromo && (
              <div className="mt-2 flex items-center gap-1.5 text-[13px] font-medium text-emerald-400">
                <Check className="h-4 w-4" />
                Промокод {appliedPromo.code} применён — скидка {appliedPromo.discount}%
              </div>
            )}
          </div>
        </Card>

        {/* Summary */}
        <Card className="p-5 space-y-3 text-[15px]">
          <div className="flex justify-between">
            <span className="text-zinc-400">Билетов</span>
            <span className="font-medium tabular-nums">{quantity} шт.</span>
          </div>
          <div className="flex justify-between">
            <span className="text-zinc-400">Общий бюджет</span>
            <span className="font-semibold tabular-nums">до {formatRub(maxPrice * quantity)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-zinc-400">Категория</span>
            <span className="font-medium">{category}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-zinc-400">Интервал проверки</span>
            <span className="tabular-nums">каждые {checkIntervalSeconds} сек</span>
          </div>
          <div className="flex justify-between">
            <span className="text-zinc-400">Срок работы</span>
            <span>до начала мероприятия</span>
          </div>
          <Separator />
          <div className="flex items-baseline justify-between">
            <span className="font-semibold">Итого к оплате</span>
            <div className="text-right">
              <div className="text-xl font-bold tabular-nums">{effectiveStars} ⭐</div>
              <div className="text-[12px] text-zinc-400">ориентир ~{formatRub(rubReferencePrice)}, без автопродления</div>
            </div>
          </div>
        </Card>

        <div className="flex items-start gap-2.5 text-[13px] text-zinc-400">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
          Бот не выкупает и не бронирует билеты самостоятельно. При длительной недоступности источника предусмотрен возврат Telegram Stars.
        </div>
      </div>

      {/* Sticky Footer */}
      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-white/[0.08] bg-zinc-950/95 backdrop-blur-xl pb-[env(safe-area-inset-bottom)]">
        <div className="mx-auto max-w-2xl px-4 py-3">
          <Button size="lg" className="w-full text-[15px]" disabled={loading} onClick={onCheckout}>
            {loading ? <RefreshCw className="h-4 w-4 animate-spin" /> : <Star className="h-4 w-4 fill-current" />}
            Оплатить {effectiveStars} ⭐ и запустить
          </Button>
        </div>
      </div>
    </motion.div>
  );
}
