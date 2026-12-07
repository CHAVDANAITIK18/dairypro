import { useTranslation } from "react-i18next";

export function BrandLogo({
  size = "md",
  variant = "compact",
}: {
  size?: "sm" | "md" | "lg";
  variant?: "compact" | "full";
}) {
  const { t } = useTranslation();

  if (variant === "full") {
    return (
      <div className="flex flex-col items-center">
        <img
          src="/logo-full.png"
          alt={`${t("brand.name")} – ${t("brand.tagline")}`}
          className="h-44 w-44 rounded-3xl object-contain"
        />
      </div>
    );
  }

  const iconSizes = {
    sm: "h-9 w-9",
    md: "h-11 w-11",
    lg: "h-16 w-16",
  };

  return (
    <div className="flex items-center gap-3">
      <img
        src="/logo.png"
        alt={t("brand.name")}
        className={`${iconSizes[size]} rounded-xl object-cover shadow-xs`}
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
