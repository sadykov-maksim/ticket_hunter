import { useMemo, useState } from "react";
import { Check, Globe, MapPin, Search, X } from "lucide-react";
import { cn } from "@/lib/utils";
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
} from "@/components/ui/drawer";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";

const RUSSIAN_CITIES = [
  "Москва",
  "Санкт-Петербург",
  "Екатеринбург",
  "Казань",
  "Новосибирск",
  "Нижний Новгород",
  "Челябинск",
  "Самара",
  "Ростов-на-Дону",
  "Уфа",
  "Красноярск",
  "Краснодар",
  "Воронеж",
  "Пермь",
  "Волгоград",
  "Сочи",
  "Тюмень",
  "Саратов",
  "Калининград",
  "Омск",
  "Тольятти",
  "Ижевск",
  "Ярославль",
  "Владивосток",
  "Хабаровск",
];

interface CitySelectorProps {
  open: boolean;
  currentCity: string | null;
  topCities: string[];
  canDismiss: boolean;
  onOpenChange: (open: boolean) => void;
  onSelect: (city: string | null) => void;
}

export function CitySelector({
  open,
  currentCity,
  topCities,
  canDismiss,
  onOpenChange,
  onSelect,
}: CitySelectorProps) {
  const [search, setSearch] = useState("");

  const normalized = search.trim().toLowerCase();

  const allCities = useMemo(() => {
    const merged = Array.from(new Set([...topCities, ...RUSSIAN_CITIES]));
    return merged.sort((a, b) => a.localeCompare(b, "ru"));
  }, [topCities]);

  const filtered = useMemo(() => {
    if (!normalized) return allCities;
    return allCities.filter((city) => city.toLowerCase().includes(normalized));
  }, [allCities, normalized]);

  const exactExists = useMemo(
    () => allCities.some((city) => city.toLowerCase() === normalized),
    [allCities, normalized]
  );

  const pick = (city: string | null) => {
    setSearch("");
    onSelect(city);
  };

  return (
    <Drawer
      open={open}
      onOpenChange={(next) => {
        if (!next) setSearch("");
        if (canDismiss || next) onOpenChange(next);
      }}
    >
      <DrawerContent className="h-[82dvh] max-h-[680px]">
        <DrawerHeader className="pb-3">
          <DrawerTitle className="text-xl font-bold">Выберите город</DrawerTitle>
          <DrawerDescription className="text-[14px]">
            Покажем актуальные мероприятия и подборки для вашего региона
          </DrawerDescription>
        </DrawerHeader>

        {/* Search input (Combobox style) */}
        <div className="px-5 pb-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-400" />
            <Input
              autoFocus
              className="h-9 py-1.5 pl-9 pr-9 text-[14px]"
              placeholder="Начните вводить название города..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            {search && (
              <button
                type="button"
                onClick={() => setSearch("")}
                aria-label="Очистить"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-full p-1 text-zinc-400 hover:bg-white/10 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        <Separator />

        {/* Scrollable results list */}
        <div className="flex-1 overflow-y-auto px-5 py-4 pb-[calc(24px+env(safe-area-inset-bottom))] no-scrollbar">
          {/* "All cities" row */}
          {(!normalized || "все города".includes(normalized)) && (
            <button
              type="button"
              onClick={() => pick(null)}
              className={cn(
                "mb-4 flex w-full items-center justify-between rounded-xl px-3.5 py-3 text-left text-[15px] transition hover:bg-white/[0.06]",
                currentCity === null && "bg-primary/10 text-white"
              )}
            >
              <span className="flex items-center gap-3 font-medium">
                <Globe className={cn("h-4 w-4", currentCity === null ? "text-primary" : "text-zinc-400")} />
                Все города России
              </span>
              {currentCity === null && <Check className="h-4 w-4 text-primary" />}
            </button>
          )}

          {/* Top 5 popular chips when not searching */}
          {!normalized && (
            <div className="mb-5">
              <div className="mb-2.5 px-1 text-[12px] font-semibold uppercase tracking-wider text-zinc-500">
                Популярные
              </div>
              <div className="flex flex-wrap gap-2">
                {topCities.map((city) => {
                  const selected = currentCity === city;
                  return (
                    <button
                      key={city}
                      type="button"
                      onClick={() => pick(city)}
                      className={cn(
                        "inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-[14px] font-medium transition active:scale-[0.97]",
                        selected
                          ? "border-primary bg-primary text-white"
                          : "border-white/[0.1] bg-zinc-900 text-zinc-200 hover:bg-zinc-800"
                      )}
                    >
                      {city}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Custom city quick option if not in list */}
          {normalized.length >= 2 && !exactExists && (
            <button
              type="button"
              onClick={() => pick(search.trim())}
              className="mb-3 flex w-full items-center justify-between rounded-xl border border-primary/40 bg-primary/10 px-3.5 py-3 text-left text-[15px] font-medium text-white transition hover:bg-primary/20"
            >
              <span className="flex items-center gap-2.5">
                <MapPin className="h-4 w-4 text-primary" />
                Выбрать «{search.trim()}»
              </span>
              <Check className="h-4 w-4 text-primary" />
            </button>
          )}

          {/* Alphabetical list */}
          <div className="mb-2 px-1 text-[12px] font-semibold uppercase tracking-wider text-zinc-500">
            {normalized ? `Найдено: ${filtered.length}` : "Все города"}
          </div>

          {filtered.length === 0 ? (
            <div className="py-6 text-center text-[14px] text-zinc-400">
              Город не найден в списке — нажмите «Выбрать «{search.trim()}»» выше.
            </div>
          ) : (
            <div className="divide-y divide-white/[0.05]">
              {filtered.map((city) => {
                const selected = currentCity === city;
                return (
                  <button
                    key={city}
                    type="button"
                    onClick={() => pick(city)}
                    className={cn(
                      "flex w-full items-center justify-between px-2 py-3.5 text-left text-[15px] transition hover:bg-white/[0.04]",
                      selected ? "font-semibold text-white" : "text-zinc-200"
                    )}
                  >
                    <span>{city}</span>
                    {selected && <Check className="h-4 w-4 text-primary" />}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </DrawerContent>
    </Drawer>
  );
}
