import { authorizationHeaders, SessionExpiredError } from "./auth";
const BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"
).replace(/\/$/, "");
export interface HealthResponse {
  status: "ok";
  service: string;
}
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  constructor(message: string, status: number, code: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}
async function request(
  path: string,
  options: RequestInit = {},
  timeout = 30000,
  attempt = 0,
): Promise<Response> {
  const { signal, ...rest } = options;
  try {
    const response = await fetch(`${BASE_URL}${path}`, {
      ...rest,
      headers: {
        Accept: "application/json",
        ...await authorizationHeaders(),
        ...(options.body && !(options.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
      signal: signal
        ? AbortSignal.any([signal, AbortSignal.timeout(timeout)])
        : AbortSignal.timeout(timeout),
    });
    // A sleeping host can return one transient gateway error. Retry reads only;
    // payment/ledger mutations retain their explicit idempotent user retry flow.
    if ([502, 504].includes(response.status) && (!options.method || options.method === "GET") && attempt === 0) {
      await response.body?.cancel();
      await new Promise((resolve) => setTimeout(resolve, 300));
      return request(path, options, timeout, 1);
    }
    if (!response.ok) {
      if (response.status === 401) window.dispatchEvent(new Event("refundradar-session-expired"));
      const body = await response.json().catch(() => null);
      const details = body?.error?.details
        ?.map(
          (item: { loc?: string[]; message?: string }) =>
            `${item.loc?.at(-1) ?? "input"}: ${item.message}`,
        )
        .join("; ");
      throw new ApiError(
        details ||
          body?.error?.message ||
          `API request failed (${response.status})`,
        response.status,
        body?.error?.code || "request_failed",
      );
    }
    return response;
  } catch (error) {
    if (error instanceof SessionExpiredError) throw new ApiError(error.message, 401, "invalid_credentials");
    if (error instanceof ApiError || signal?.aborted) throw error;
    throw new ApiError(
      "The backend is unavailable or waking up. Wait a moment, then retry. If a save timed out, retry without changing the form.",
      0,
      "network_error",
    );
  }
}
export const api = {
  sandbox: async <T>(path: string, body: unknown = {}): Promise<T> =>
    (await request(`/sandbox${path}`, { method: "POST", body: JSON.stringify(body) }, 45000)).json() as Promise<T>,
  assistant: async <T>(body: unknown, signal?: AbortSignal): Promise<T> =>
    (await request("/assistant/ask", { method: "POST", body: JSON.stringify(body), signal }, 45000)).json() as Promise<T>,
  upload: async <T>(path: string, body: FormData, signal?: AbortSignal): Promise<T> =>
    (await request(path, { method: "POST", body, signal }, 20000)).json() as Promise<T>,
  get: async <T>(path: string, signal?: AbortSignal): Promise<T> =>
    (await request(path, { signal })).json() as Promise<T>,
  post: async <T>(path: string, body: unknown): Promise<T> =>
    (
      await request(path, { method: "POST", body: JSON.stringify(body) })
    ).json() as Promise<T>,
  text: async (path: string): Promise<string> => (await request(path)).text(),
  async health(signal?: AbortSignal): Promise<HealthResponse> {
    const data = await this.get<HealthResponse>("/health", signal);
    if (data.status !== "ok" || typeof data.service !== "string")
      throw new Error("Invalid health response");
    return data;
  },
};
