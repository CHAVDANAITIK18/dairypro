import type { ReactNode } from "react";
import {
  Bell,
  IndianRupee,
  LayoutDashboard,
  Menu,
  Milk,
  PawPrint,
  Settings,
  Stethoscope,
  User,
  Wallet,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "./BrandLogo";
import { InstallAppButton } from "./InstallAppButton";
import { LanguageSwitcher } from "./LanguageSwitcher";

export function AppShell({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const location = useLocation();
  const { activeFarm, user, isAuthenticated } = useAuth();

  const sideLinks = [
    { to: "/", label: t("screens.dashboard"), icon: LayoutDashboard },
    { to: "/animals", label: t("screens.animals"), icon: PawPrint },
    { to: "/milk-production", label: t("screens.milkProduction"), icon: Milk },
    { to: "/milk-sales", label: t("screens.milkSales"), icon: IndianRupee },
    { to: "/analytics", label: t("screens.analytics"), icon: Wallet },
    { to: "/veterinary", label: t("screens.veterinary"), icon: Stethoscope },
    { to: "/notifications", label: t("screens.notifications"), icon: Bell },
    { to: "/profile", label: t("screens.profile"), icon: User },
    { to: "/settings", label: t("screens.settings"), icon: Settings },
  ];

  const bottomTabs = [
    { to: "/", label: t("nav.dashboard"), icon: LayoutDashboard },
    { to: "/animals", label: t("nav.animals"), icon: PawPrint },
    { to: "/milk-production", label: t("nav.milk"), icon: Milk },
    { to: "/milk-sales", label: t("nav.sales"), icon: IndianRupee },
    { to: "/settings", label: t("nav.more"), icon: Menu },
  ];

  return (
    <div className="min-h-screen bg-[#F4FAF6] text-slate-900">
      <div className="mx-auto flex min-h-screen max-w-7xl">
        {/* Desktop Sidebar */}
        <aside className="no-print hidden w-68 shrink-0 flex-col border-r border-green-100 bg-white p-5 lg:flex">
          <div className="mb-6">
            <BrandLogo />
          </div>
          <Link
            to="/profile"
            className="mb-5 block rounded-xl border border-green-100 bg-green-50/70 p-3 hover:border-green-300"
          >
            <div className="text-xs font-medium text-green-700">{t("common.activeFarm")}</div>
            <div className="text-sm font-bold text-green-950">
              {activeFarm?.name ?? t("common.defaultFarmLabel")}
            </div>
            {isAuthenticated && user && (
              <div className="mt-0.5 text-xs text-slate-600">{user.full_name}</div>
            )}
          </Link>
          <nav className="flex-1 space-y-1.5" aria-label="Main Navigation">
            {sideLinks.map((item) => {
              const Icon = item.icon;
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex min-h-11 items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
                    active
                      ? "bg-green-700 text-white shadow-xs"
                      : "text-slate-700 hover:bg-green-50 hover:text-green-800"
                  }`}
                >
                  <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </aside>

        {/* Main Content */}
        <div className="flex min-w-0 flex-1 flex-col pb-20 lg:pb-0">
          <header className="no-print sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-green-100 bg-white/95 px-4 py-3 backdrop-blur sm:px-6">
            <div className="lg:hidden">
              <BrandLogo size="sm" />
            </div>
            <div className="hidden text-sm font-medium text-slate-600 lg:block">
              {t("dashboard.subtitle")}
            </div>
            <div className="flex items-center gap-2">
              <InstallAppButton />
              <LanguageSwitcher />
            </div>
          </header>

          <main className="flex-1 p-4 sm:p-6">{children}</main>
        </div>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile Navigation"
        className="no-print fixed right-0 bottom-0 left-0 z-30 grid grid-cols-5 border-t border-green-100 bg-white px-1 py-1.5 shadow-lg lg:hidden"
      >
        {bottomTabs.map((tab) => {
          const Icon = tab.icon;
          const active = location.pathname === tab.to;
          return (
            <Link
              key={tab.to}
              to={tab.to}
              className={`flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-xl px-1 text-[11px] font-semibold ${
                active ? "bg-green-50 text-green-700" : "text-slate-600"
              }`}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span className="truncate">{tab.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
