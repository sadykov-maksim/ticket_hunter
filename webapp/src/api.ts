const API_BASE = "/api/v1/webapp";

export function getTelegramWebApp() {
  return window.Telegram?.WebApp;
}

export async function webappRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const tg = getTelegramWebApp();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (tg?.initData) {
    headers["X-Telegram-Init-Data"] = tg.initData;
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Ошибка (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export function haptic(type: "light" | "medium" | "success" | "error" = "light"): void {
  const fb = getTelegramWebApp()?.HapticFeedback;
  if (!fb) return;
  if (type === "success" || type === "error") {
    fb.notificationOccurred(type);
  } else {
    fb.impactOccurred(type);
  }
}
