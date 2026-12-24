import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "th_favorite_event_ids";

export function useFavorites() {
  const [ids, setIds] = useState<number[]>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed.filter((x) => typeof x === "number") : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ids));
    } catch {
      // ignore storage errors
    }
  }, [ids]);

  const toggle = useCallback((eventId: number) => {
    setIds((prev) => (prev.includes(eventId) ? prev.filter((id) => id !== eventId) : [...prev, eventId]));
  }, []);

  const isFavorite = useCallback((eventId: number) => ids.includes(eventId), [ids]);

  return { favoriteIds: ids, toggleFavorite: toggle, isFavorite };
}
