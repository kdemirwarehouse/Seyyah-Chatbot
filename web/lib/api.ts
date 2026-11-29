import { readSSE } from "./sse";
import type { CityKey, HealthInfo, StreamEvent, TripPlan } from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public retryAfter?: number,
  ) {
    super(message);
  }
}

async function failure(res: Response): Promise<ApiError> {
  const retry = Number(res.headers.get("Retry-After")) || undefined;
  if (res.status === 429) {
    return new ApiError(`Çok fazla istek gönderildi. ${retry ?? 30} sn sonra tekrar deneyin.`, 429, retry);
  }
  if (res.status === 422) return new ApiError("Girilen bilgiler geçersiz.", 422);
  return new ApiError("Sunucuya ulaşılamadı. Biraz sonra tekrar deneyin.", res.status);
}

export async function getHealth(signal?: AbortSignal): Promise<HealthInfo> {
  const res = await fetch(`${API_URL}/health`, { signal, cache: "no-store" });
  if (!res.ok) throw await failure(res);
  return res.json();
}

export async function postPlan(
  body: { city: CityKey; days: number; interests: string },
  signal?: AbortSignal,
): Promise<TripPlan> {
  const res = await fetch(`${API_URL}/api/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok) throw await failure(res);
  return res.json();
}

export interface Turn {
  role: "user" | "assistant";
  content: string;
}

/** Sohbet yanıtını SSE olayları olarak akıtır. */
export async function* chatStream(
  message: string,
  history: Turn[],
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history: history.slice(-8) }),
    signal,
  });
  if (!res.ok || !res.body) throw await failure(res);
  yield* readSSE(res.body);
}
