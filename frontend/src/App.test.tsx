import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

describe("FactorForge dashboard", () => {
  it("labels the experience as historical research and exposes all five factors", () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(new Response('{"status":"ok"}', { status: 200 })),
    );
    render(
      <QueryClientProvider client={new QueryClient()}>
        <App />
      </QueryClientProvider>,
    );
    expect(
      screen.getByRole("heading", { name: /five-factor decision system/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/no live data or order execution/i),
    ).toBeInTheDocument();
    for (const name of [
      "Trend",
      "Momentum",
      "Volatility",
      "Volume confirmation",
      "Directional efficiency",
    ]) {
      expect(screen.getByRole("heading", { name })).toBeInTheDocument();
    }
  });
  afterEach(() => vi.unstubAllGlobals());
});
