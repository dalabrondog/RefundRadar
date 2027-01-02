import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";

vi.mock("./auth", () => ({
  authorizationHeaders: async () => ({}),
  SessionExpiredError: class extends Error {},
}));
afterEach(() => vi.unstubAllGlobals());

describe("sleeping backend recovery", () => {
  it("retries a gateway failure once for a read", async () => {
    const fetch = vi.fn().mockResolvedValueOnce(new Response(null, { status: 502 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: "ok", service: "RefundRadar" })));
    vi.stubGlobal("fetch", fetch);
    await expect(api.health()).resolves.toMatchObject({ status: "ok" });
    expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("never automatically repeats a mutation", async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(null, { status: 502 }));
    vi.stubGlobal("fetch", fetch);
    await expect(api.post("/transactions", {})).rejects.toMatchObject({ status: 502 });
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
