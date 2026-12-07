import type { ReactNode } from "react";
import { AlertCircle, Inbox, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";

export function LoadingState({ message }: { message?: string }) {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-40 flex-col items-center justify-center gap-3 rounded-2xl border border-green-100 bg-white p-8 text-center">
      <Loader2 className="h-8 w-8 animate-spin text-green-700" aria-hidden="true" />
      <p className="text-sm font-medium text-slate-600">{message ?? t("common.loading")}</p>
    </div>
  );
}

export function EmptyState({
  title,
  subtitle,
  action,
}: {
  title?: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-44 flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-green-200 bg-white p-8 text-center">
      <div className="rounded-full bg-green-50 p-3 text-green-700">
        <Inbox className="h-7 w-7" aria-hidden="true" />
      </div>
      <div className="space-y-1">
        <h3 className="text-base font-semibold text-slate-900">
          {title ?? t("common.emptyTitle")}
        </h3>
        <p className="text-sm text-slate-500">{subtitle ?? t("common.emptySubtitle")}</p>
      </div>
      {action}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-red-200 bg-red-50/70 p-6 text-center">
      <AlertCircle className="h-7 w-7 text-red-600" aria-hidden="true" />
      <div className="space-y-1">
        <h3 className="text-base font-semibold text-red-900">{t("common.errorTitle")}</h3>
        {message && <p className="text-sm text-red-700">{message}</p>}
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="min-h-11 rounded-xl bg-red-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-red-700"
        >
          {t("common.retry")}
        </button>
      )}
    </div>
  );
}
