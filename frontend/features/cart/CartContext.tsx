"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "@/features/auth/AuthContext";
import { CartResponse, cartService } from "./cartService";

interface CartContextValue {
  cart: CartResponse | null;
  isLoading: boolean;
  mergeWarnings: string[];
  clearMergeWarnings: () => void;
  refreshCart: () => Promise<CartResponse | null>;
  addToCart: (listingId: number, quantity?: number) => Promise<CartResponse>;
  updateQuantity: (itemId: number, quantity: number) => Promise<CartResponse>;
  removeItem: (itemId: number) => Promise<CartResponse>;
  mergeAfterLogin: () => Promise<string[]>;
}

const CartContext = createContext<CartContextValue | undefined>(undefined);

const EMPTY_GUEST_CART: CartResponse = {
  id: null,
  cart_scope: "GUEST",
  item_count: 0,
  total_quantity: 0,
  subtotal_amount: "0.00",
  currency: "INR",
  items: [],
  notices: [],
};

function hasCartHintCookie(): boolean {
  return (
    typeof document !== "undefined" && /(?:^|;\s*)cm_has_cart=1(?:;|$)/.test(document.cookie)
  );
}

export function CartProvider({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading: authLoading, user } = useAuth();
  const [cart, setCart] = useState<CartResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mergeWarnings, setMergeWarnings] = useState<string[]>([]);
  const lastAuthUserIdRef = useRef<number | null>(null);

  const refreshCart = useCallback(async (): Promise<CartResponse | null> => {
    try {
      const data = await cartService.getCart();
      setCart(data);
      return data;
    } catch {
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const mergeAfterLogin = useCallback(async (): Promise<string[]> => {
    try {
      const res = await cartService.mergeGuestCart();
      setCart(res.cart);
      if (res.warnings.length > 0) {
        setMergeWarnings(res.warnings);
      }
      return res.warnings;
    } catch {
      await refreshCart();
      return [];
    }
  }, [refreshCart]);

  useEffect(() => {
    if (authLoading) return;
    let active = true;
    const currentUserId = isAuthenticated && user ? user.id : null;
    const previousUserId = lastAuthUserIdRef.current;
    lastAuthUserIdRef.current = currentUserId;
    const hasGuestCart = hasCartHintCookie();

    void (async () => {
      await Promise.resolve();
      if (!active) return;
      if (currentUserId !== null && previousUserId !== currentUserId) {
        if (hasGuestCart) {
          await mergeAfterLogin();
          if (active) setIsLoading(false);
        } else {
          await refreshCart();
        }
      } else if (currentUserId !== null || hasGuestCart) {
        await refreshCart();
      } else {
        setCart(EMPTY_GUEST_CART);
        setIsLoading(false);
      }
    })();

    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated, user, mergeAfterLogin, refreshCart]);

  const addToCart = useCallback(async (listingId: number, quantity = 1) => {
    const updated = await cartService.addItem(listingId, quantity);
    setCart(updated);
    return updated;
  }, []);

  const updateQuantity = useCallback(async (itemId: number, quantity: number) => {
    const updated = await cartService.updateItem(itemId, quantity);
    setCart(updated);
    return updated;
  }, []);

  const removeItem = useCallback(async (itemId: number) => {
    const updated = await cartService.removeItem(itemId);
    setCart(updated);
    return updated;
  }, []);

  const clearMergeWarnings = useCallback(() => {
    setMergeWarnings([]);
  }, []);

  const value = useMemo<CartContextValue>(
    () => ({
      cart,
      isLoading,
      mergeWarnings,
      clearMergeWarnings,
      refreshCart,
      addToCart,
      updateQuantity,
      removeItem,
      mergeAfterLogin,
    }),
    [
      cart,
      isLoading,
      mergeWarnings,
      clearMergeWarnings,
      refreshCart,
      addToCart,
      updateQuantity,
      removeItem,
      mergeAfterLogin,
    ]
  );

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart(): CartContextValue {
  const ctx = useContext(CartContext);
  if (!ctx) {
    throw new Error("useCart must be used within a CartProvider.");
  }
  return ctx;
}
