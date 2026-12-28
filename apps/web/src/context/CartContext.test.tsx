import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { CartProvider, useCart } from "./CartContext";
import { ToastProvider } from "./ToastContext";
import type { Product } from "../types";

const PRODUCT: Product = {
  id: 1,
  name: "Alimento Premium Perro Adulto 2 kg",
  slug: "alimento-premium-perro-adulto-2kg",
  description: "Alimento balanceado",
  price_cents: 45900,
  compare_at_price_cents: 52000,
  stock: 4,
  low_stock_threshold: 5,
  category_id: 1,
  category: { id: 1, name: "Perros", slug: "perros", icon: "🐶" },
  image_url: "/media/seed/products/alimento.jpg",
  is_active: true,
  is_featured: true,
  is_on_sale: true,
  discount_percent: 12,
  is_low_stock: true,
  units_sold: 3,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

function CartHarness() {
  const cart = useCart();
  return (
    <div>
      <span data-testid="count">{cart.count}</span>
      <span data-testid="subtotal">{cart.subtotalCents}</span>
      <span data-testid="lines">{cart.items.length}</span>
      <button type="button" onClick={() => cart.add(PRODUCT, 2)}>
        agregar
      </button>
      <button type="button" onClick={() => cart.add(PRODUCT, 10)}>
        agregar-muchos
      </button>
      <button type="button" onClick={() => cart.setQuantity(PRODUCT.id, 0)}>
        quitar-cero
      </button>
      <button type="button" onClick={() => cart.remove(PRODUCT.id)}>
        eliminar
      </button>
    </div>
  );
}

function renderCart() {
  return render(
    <ToastProvider>
      <CartProvider>
        <CartHarness />
      </CartProvider>
    </ToastProvider>,
  );
}

beforeEach(() => {
  window.localStorage.clear();
});

describe("CartContext", () => {
  it("agrega productos y calcula cantidad y subtotal", () => {
    renderCart();
    fireEvent.click(screen.getByText("agregar"));
    expect(screen.getByTestId("count")).toHaveTextContent("2");
    expect(screen.getByTestId("subtotal")).toHaveTextContent("91800");
    expect(screen.getByTestId("lines")).toHaveTextContent("1");
  });

  it("limita la cantidad al stock disponible", () => {
    renderCart();
    fireEvent.click(screen.getByText("agregar-muchos"));
    expect(screen.getByTestId("count")).toHaveTextContent("4");
    expect(screen.getByTestId("subtotal")).toHaveTextContent("183600");
  });

  it("elimina la línea cuando la cantidad llega a cero y persiste el carrito", () => {
    renderCart();
    fireEvent.click(screen.getByText("agregar"));
    fireEvent.click(screen.getByText("quitar-cero"));
    expect(screen.getByTestId("lines")).toHaveTextContent("0");
    expect(screen.getByTestId("subtotal")).toHaveTextContent("0");
    expect(window.localStorage.getItem("petfood.cart.v1")).toBe("[]");
  });

  it("restaura el carrito guardado desde localStorage", () => {
    window.localStorage.setItem(
      "petfood.cart.v1",
      JSON.stringify([{ product: PRODUCT, quantity: 3 }]),
    );
    renderCart();
    expect(screen.getByTestId("count")).toHaveTextContent("3");
    expect(screen.getByTestId("subtotal")).toHaveTextContent("137700");

    fireEvent.click(screen.getByText("eliminar"));
    expect(screen.getByTestId("lines")).toHaveTextContent("0");
  });
});
