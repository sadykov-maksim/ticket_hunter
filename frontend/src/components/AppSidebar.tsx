import { LogOut, Ticket, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { NAV_GROUPS, NAV_ITEMS, type SectionKey } from "@/navigation";
import { Separator } from "@/components/ui/separator";

interface AppSidebarProps {
  active: SectionKey;
  collapsed: boolean;
  mobileOpen: boolean;
  adminEmail: string;
  adminName: string;
  badges?: Partial<Record<SectionKey, number>>;
  onSelect: (key: SectionKey) => void;
  onCloseMobile: () => void;
  onLogout: () => void;
}

export function AppSidebar({
  active,
  collapsed,
  mobileOpen,
  adminEmail,
  adminName,
  badges = {},
  onSelect,
  onCloseMobile,
  onLogout,
}: AppSidebarProps) {
  const initials = (adminName || adminEmail || "A")
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");

  const renderContent = (isCompact: boolean, showMobileClose: boolean) => (
    <div className="flex h-full flex-col bg-sidebar text-sidebar-foreground">
      {/* Brand header */}
      <div className={cn("flex h-14 items-center gap-2.5 border-b border-sidebar-border px-4", isCompact && "justify-center px-2")}>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <Ticket className="h-4 w-4" />
        </div>
        {!isCompact && (
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-semibold tracking-tight text-white">TICKET HUNTER</div>
            <div className="truncate text-[11px] text-muted-foreground">Админ-панель</div>
          </div>
        )}
        {showMobileClose && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Закрыть меню"
            className="rounded-md p-1.5 text-zinc-400 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Grouped nav links */}
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4 no-scrollbar">
        {NAV_GROUPS.map((group) => {
          const items = NAV_ITEMS.filter((i) => i.group === group.key);
          return (
            <div key={group.key} className="space-y-1">
              {!isCompact && (
                <div className="px-2.5 pb-1 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  {group.label}
                </div>
              )}
              {items.map((item) => {
                const Icon = item.icon;
                const isActive = active === item.key;
                const badgeCount = badges[item.key];
                return (
                  <button
                    key={item.key}
                    type="button"
                    title={isCompact ? item.label : undefined}
                    onClick={() => {
                      onSelect(item.key);
                      onCloseMobile();
                    }}
                    className={cn(
                      "flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                      isCompact && "justify-center px-2",
                      isActive
                        ? "bg-primary/15 text-white border border-primary/25"
                        : "border border-transparent text-zinc-400 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
                    )}
                  >
                    <Icon className={cn("h-4 w-4 shrink-0", isActive ? "text-primary" : "text-zinc-400")} />
                    {!isCompact && <span className="flex-1 truncate text-left">{item.label}</span>}
                    {!isCompact && badgeCount && badgeCount > 0 ? (
                      <span className="inline-flex h-5 min-w-[20px] items-center justify-center rounded-full bg-primary/20 px-1.5 text-[11px] font-semibold text-rose-200 tabular-nums">
                        {badgeCount}
                      </span>
                    ) : null}
                  </button>
                );
              })}
            </div>
          );
        })}
      </nav>

      <Separator className="bg-sidebar-border" />

      {/* Admin footer */}
      <div className="p-3">
        <div className={cn("flex items-center gap-2.5 rounded-lg p-2", isCompact && "flex-col gap-2")}>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-white/10 bg-zinc-800 text-xs font-semibold text-zinc-100">
            {initials || "A"}
          </div>
          {!isCompact && (
            <div className="min-w-0 flex-1">
              <div className="truncate text-xs font-medium text-white">{adminName || "Администратор"}</div>
              <div className="truncate text-[11px] text-zinc-500">{adminEmail}</div>
            </div>
          )}
          <button
            type="button"
            onClick={onLogout}
            title="Выйти"
            aria-label="Выйти"
            className="rounded-md p-1.5 text-zinc-400 transition hover:bg-red-500/15 hover:text-red-300"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-sidebar-border transition-[width] duration-200 lg:block",
          collapsed ? "w-[68px]" : "w-[252px]"
        )}
      >
        <div className="sticky top-0 h-dvh">{renderContent(collapsed, false)}</div>
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={onCloseMobile} />
          <aside className="relative z-10 h-dvh w-[264px] border-r border-sidebar-border shadow-2xl">
            {renderContent(false, true)}
          </aside>
        </div>
      )}
    </>
  );
}
