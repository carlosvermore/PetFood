import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { useToast } from "./ToastContext";
import type { Product } from "../types";

const CART_KEY = "petfood.cart.v1";

export interface CartItem {
  product: Pick<
    Product,
    "id" | "name" | "slug" | "price_cents" | "compare_at_price_cents" | "image_url" | "stock" | "category"
  >;
  quantity: number;
}

interface CartContextValue {
  items: CartItem[];
  count: number;
  subtotalCents: number;
  add: (product: Product, quantity?: number) => void;
  setQuantity: (productId: number, quantity: number) => void;
  remove: (productId: number) => void;
  clear: () => void;
}

const CartContext = createContext<CartContextValue | null>(null);

function loadCart(): CartItem[] {
  try {
    const raw = window.localStorage.getItem(CART_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item): item is CartItem =>
        Boolean(item) &&
        typeof item === "object" &&
        typeof (item as CartItem).quantity === "number" &&
        Boolean((item as CartItem).product?.id),
    );
  } catch {
    return [];
  }
}

export function CartProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<CartItem[]>(() => loadCart());
  const toast = useToast();

  useEffect(() => {
    try {
      window.localStorage.setItem(CART_KEY, JSON.stringify(items));
    } catch {
      // sin persistencia disponible
    }
  }, [items]);

  const add = useCallback(
    (product: Product, quantity = 1) => {
      if (product.stock <= 0) {
        toast.error("Este producto está agotado por el momento.");
        return;
      }
      const existing = items.find((item) => item.product.id === product.id);
      const limit = Math.min(product.stock, 99);
      const currentQuantity = existing?.quantity ?? 0;
      const nextQuantity = Math.min(currentQuantity + quantity, limit);
      if (nextQuantity === currentQuantity) {
        toast.info(`Solo hay ${limit} unidades disponibles de este producto.`);
        return;
      }
      toast.success(`${product.name} se agregó al carrito.`);
      const snapshot: CartItem["product"] = {
        id: product.id,
        name: product.name,
        slug: product.slug,
        price_cents: product.price_cents,
        compare_at_price_cents: product.compare_at_price_cents,
        image_url: product.image_url,
        stock: product.stock,
        category: product.category,
      };
      setItems((current) =>
        existing
          ? current.map((item) =>
              item.product.id === product.id ? { product: snapshot, quantity: nextQuantity } : item,
            )
          : [...current, { product: snapshot, quantity: nextQuantity }],
      );
    },
    [items, toast],
  );

  const setQuantity = useCallback((productId: number, quantity: number) => {
    setItems((current) =>
      current
        .map((item) => {
          if (item.product.id !== productId) return item;
          const limit = Math.min(item.product.stock, 99);
          return { ...item, quantity: Math.max(0, Math.min(quantity, limit)) };
        })
        .filter((item) => item.quantity > 0),
    );
  }, []);

  const remove = useCallback((productId: number) => {
    setItems((current) => current.filter((item) => item.product.id !== productId));
  }, []);

  const clear = useCallback(() => setItems([]), []);

  const value = useMemo<CartContextValue>(() => {
    const count = items.reduce((total, item) => total + item.quantity, 0);
    const subtotalCents = items.reduce(
      (total, item) => total + item.product.price_cents * item.quantity,
      0,
    );
    return { items, count, subtotalCents, add, setQuantity, remove, clear };
  }, [items, add, setQuantity, remove, clear]);

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart(): CartContextValue {
  const context = useContext(CartContext);
  if (!context) throw new Error("useCart debe usarse dentro de CartProvider");
  return context;
}
