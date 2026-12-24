import { useEffect, useState } from "react";
import { Toaster } from "sonner";
import { getAdminProfile, getToken, setToken } from "@/api";
import { NAV_ITEMS, type SectionKey } from "@/navigation";
import { AppSidebar } from "@/components/AppSidebar";
import { SiteHeader } from "@/components/SiteHeader";
import type { DashboardStats } from "@/types";
import { apiRequest } from "@/api";
import AnalyticsPage from "@/pages/AnalyticsPage";
import BroadcastsPage from "@/pages/BroadcastsPage";
import DashboardPage from "@/pages/DashboardPage";
import EventsPage from "@/pages/EventsPage";
import LoginPage from "@/pages/LoginPage";
import MonitoringPage from "@/pages/MonitoringPage";
import PaymentsPage from "@/pages/PaymentsPage";
import PromoCodesPage from "@/pages/PromoCodesPage";
import SourcesPage from "@/pages/SourcesPage";
import SupportPage from "@/pages/SupportPage";
import TariffsPage from "@/pages/TariffsPage";
import UsersPage from "@/pages/UsersPage";

export default function App() {
  const [authed, setAuthed] = useState(Boolean(getToken()));
  const [active, setActive] = useState<SectionKey>("dashboard");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [badges, setBadges] = useState<Partial<Record<SectionKey, number>>>({});

  useEffect(() => {
    const onUnauthorized = () => setAuthed(false);
    window.addEventListener("th-unauthorized", onUnauthorized);
    return () => window.removeEventListener("th-unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    if (!authed) return;
    apiRequest<DashboardStats>("/admin/dashboard")
      .then((d) =>
        setBadges({
          support: d.open_support_tickets,
          monitoring: d.error_trackings,
        })
      )
      .catch(() => {});
  }, [authed, active]);

  if (!authed) {
    return (
      <>
        <Toaster theme="dark" position="top-right" richColors />
        <LoginPage onSuccess={() => setAuthed(true)} />
      </>
    );
  }

  const profile = getAdminProfile();
  const currentNav = NAV_ITEMS.find((i) => i.key === active) ?? NAV_ITEMS[0];

  const logout = () => {
    setToken(null);
    setAuthed(false);
  };

  return (
    <div className="flex min-h-dvh w-full bg-background text-foreground">
      <Toaster theme="dark" position="top-right" richColors />

      <AppSidebar
        active={active}
        collapsed={collapsed}
        mobileOpen={mobileOpen}
        adminEmail={profile.email}
        adminName={profile.full_name}
        badges={badges}
        onSelect={setActive}
        onCloseMobile={() => setMobileOpen(false)}
        onLogout={logout}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <SiteHeader
          title={currentNav.title}
          description={currentNav.description}
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed((c) => !c)}
          onOpenMobile={() => setMobileOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6">
          <div className="w-full space-y-6">
            {active === "dashboard" && <DashboardPage onNavigate={setActive} />}
            {active === "users" && <UsersPage />}
            {active === "events" && <EventsPage />}
            {active === "monitoring" && <MonitoringPage />}
            {active === "payments" && <PaymentsPage />}
            {active === "tariffs" && <TariffsPage />}
            {active === "sources" && <SourcesPage />}
            {active === "broadcasts" && <BroadcastsPage />}
            {active === "support" && <SupportPage />}
            {active === "promocodes" && <PromoCodesPage />}
            {active === "analytics" && <AnalyticsPage />}
          </div>
        </main>
      </div>
    </div>
  );
}
