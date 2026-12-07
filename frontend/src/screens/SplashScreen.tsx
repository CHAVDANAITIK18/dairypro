import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { BrandLogo } from "../components/BrandLogo";

export function SplashScreen() {
  const { t } = useTranslation();

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-b from-green-800 via-green-700 to-green-900 p-6 text-white">
      <div className="flex flex-col items-center gap-5 rounded-3xl bg-white/10 p-10 text-center backdrop-blur-md">
        <div className="rounded-3xl bg-white p-4 shadow-xl">
          <BrandLogo variant="full" />
        </div>
        <p className="max-w-sm text-sm text-green-50">{t("welcome.headline")}</p>
        <Link
          to="/welcome"
          className="mt-2 inline-flex min-h-12 items-center justify-center rounded-xl bg-white px-7 py-3 text-sm font-bold text-green-800 shadow-md transition hover:bg-green-50"
        >
          {t("common.getStarted")}
        </Link>
      </div>
    </div>
  );
}
