import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../lib/api";
import { DEFAULT_STORE } from "../lib/format";
import type { StoreConfig } from "../types";

interface StoreContextValue {
  settings: StoreConfig;
  refresh: () => Promise<void>;
}

const StoreContext = createContext<StoreContextValue>({
  settings: DEFAULT_STORE,
  refresh: async () => undefined,
});

export function StoreProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<StoreConfig>(DEFAULT_STORE);

  const refresh = useCallback(async () => {
    try {
      const data = await api<StoreConfig>("/settings/public", { auth: false });
      setSettings({ ...DEFAULT_STORE, ...data });
    } catch {
      // se conserva la configuración por defecto si la API aún no responde
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    document.title = `${settings.store_name} · ${settings.tagline || "Todo para tu mascota"}`;
  }, [settings]);

  const value = useMemo(() => ({ settings, refresh }), [settings, refresh]);

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStore(): StoreContextValue {
  return useContext(StoreContext);
}
