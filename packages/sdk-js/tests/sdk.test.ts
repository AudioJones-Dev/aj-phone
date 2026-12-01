import { describe, expect, it, vi } from "vitest";
import { assertSafeEndpoint, PhoneApiError, PhoneClient } from "../src/index";

describe("@ajdigital/phone-sdk", () => {
  it("enforces encrypted transport for non-loopback endpoints", () => {
    expect(assertSafeEndpoint("http://127.0.0.1:7865")).toBe("http://127.0.0.1:7865");
    expect(assertSafeEndpoint("https://phone.ajdigital.ts.net")).toBe("https://phone.ajdigital.ts.net");
    expect(() => assertSafeEndpoint("http://203.0.113.10:7865")).toThrow(/insecure/i);
    expect(assertSafeEndpoint("http://100.80.12.5:7865", true)).toBe("http://100.80.12.5:7865");
  });

  it("validates speech events client-side and sends bearer auth", async () => {
    const mockFetch = vi.fn(async () =>
      new Response(
        JSON.stringify({
          request_id: "req_1",
          event_id: "evt_1",
          status: "queued",
          queue_position: 0,
          routed_devices: ["local-desktop"],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const client = new PhoneClient({
      endpoint: "http://127.0.0.1:7865",
      token: "phone_test_tok",
      fetchImpl: mockFetch as unknown as typeof fetch,
    });

    const resp = await client.speak({
      text: "Deployment finished.",
      sourceId: "atlas",
      priority: "normal",
      routing: { delivery_policy: "preferred_device" },
    });
    expect(resp.status).toBe("queued");
    expect(mockFetch).toHaveBeenCalledTimes(1);
    const call = mockFetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(call[0]).toBe("http://127.0.0.1:7865/v1/speak");
    expect((call[1].headers as Record<string, string>).Authorization).toBe("Bearer phone_test_tok");
  });

  it("throws structured PhoneApiError on server rejection", async () => {
    const mockFetch = vi.fn(async () =>
      new Response(
        JSON.stringify({
          error: {
            code: "PRIORITY_ESCALATION_DENIED",
            message: "Priority denied",
            request_id: "req_err",
          },
        }),
        { status: 403, headers: { "Content-Type": "application/json" } },
      ),
    );
    const client = new PhoneClient({
      endpoint: "http://127.0.0.1:7865",
      token: "phone_limited",
      fetchImpl: mockFetch as unknown as typeof fetch,
    });

    await expect(client.speak({ text: "Alert", priority: "critical" })).rejects.toThrow(PhoneApiError);
  });
});
