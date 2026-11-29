export type CityKey = "istanbul" | "antalya" | "elazig";
export type CategoryKey = "history" | "places" | "foods" | "gift";

export interface Source {
  n: number;
  entry_id: number;
  title: string;
  city: CityKey;
  city_name: string;
  category: CategoryKey;
  category_name: string;
  url: string | null;
  snippet: string;
}

export type ChatMode = "llm" | "offline";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  mode?: ChatMode;
  notice?: string;
  error?: string;
  streaming?: boolean;
}

export interface PlanPlace {
  entry_id: number;
  title: string;
  snippet: string;
  source_url: string | null;
  category_name: string;
  ref: number;
}

export interface PlanDay {
  day: number;
  places: PlanPlace[];
  food: PlanPlace | null;
}

export interface TripPlan {
  city: CityKey;
  city_name: string;
  days: PlanDay[];
  gift: PlanPlace | null;
  note: string;
  sources: Source[];
}

export interface HealthInfo {
  status: string;
  version: string;
  mode: ChatMode;
  entries: number;
}

export type StreamEventName = "mode" | "notice" | "tool" | "token" | "sources" | "done" | "error";

export interface StreamEvent {
  event: StreamEventName | string;
  data: unknown;
}
