import { useTranslation } from "react-i18next";

export function BrandLogo({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
  const { t } = useTranslation();
  const iconSizes = {
    sm: "h-8 w-8",
    md: "h-10 w-10",
    lg: "h-16 w-16",
  };

  return (
    <div className="flex items-center gap-3">
      <img
        src="/logo.svg"
        alt={t("brand.name")}
        className={`${iconSizes[size]} rounded-xl shadow-sm`}
      />
      <div>
        <div className="text-lg font-bold tracking-tight text-slate-900">
          {t("brand.name")}
        </div>
        <div className="text-xs font-medium text-green-700">
          {t("brand.tagline")}
        </div>
      </div>
    </div>
  );
}
