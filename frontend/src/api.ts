// Live Battle — cliente HTTP da API com token JWT.

const TOKEN_KEY = "lb_token";

// Base da API — definida via variável de ambiente no build (NUNCA hardcoded).
// Desenvolvimento: vazio → mesmo origin (Vite faz proxy para :8000).
// Produção (Vercel): VITE_API_URL=https://api.seu-dominio.com
const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

// Base do overlay — o overlay vive no backend (junto com o WebSocket).
// Produção: VITE_OVERLAY_URL=https://api.seu-dominio.com
const OVERLAY_BASE = (import.meta.env.VITE_OVERLAY_URL || "").replace(/\/$/, "");

export function overlayUrl(publicId: string): string {
  return `${OVERLAY_BASE}/overlay/${publicId}`;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function api<T = unknown>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(API_BASE + path, { ...options, headers });
  if (res.status === 401) {
    setToken(null);
    window.dispatchEvent(new Event("lb:unauthorized"));
  }
  if (!res.ok) {
    let detail = `Erro ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* resposta sem JSON */
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function uploadImage(file: File): Promise<{ url: string }> {
  const form = new FormData();
  form.append("file", file);
  const token = getToken();
  const res = await fetch(API_BASE + "/api/uploads", {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body?.detail || "Falha no upload");
  }
  return res.json();
}

// ── Tipos ──
export interface User {
  id: number;
  email: string;
  name: string;
  plan: string;
  tiktok_username: string | null;
  avatar_url: string | null;
  created_at: string;
}

export interface Team {
  id: number;
  name: string;
  image_url: string | null;
  color: string | null;
}

export interface GiftRule {
  id: number;
  battle_id: number;
  team_id: number;
  gift_id: number | null;
  gift_name: string | null;
  points: number;
  enabled: boolean;
  animation: string | null;
  sound: string | null;
  multiplier: number;
}

export interface Battle {
  id: number;
  name: string;
  status: string;
  template_slug: string | null;
  created_at: string;
  teams: Team[];
  gift_rules: GiftRule[];
}

export interface Snapshot {
  type: string;
  session: { public_id: string; status: string; battle_name: string };
  teams: { id: number; name: string; image_url: string | null; color: string | null }[];
  scores: Record<string, number>;
  votes: Record<string, number>;
  total_gifts: number;
  total_points: number;
  top_supporters: { username: string; points: number; gifts: number; avatar: string | null }[];
  last_gift: Record<string, unknown> | null;
  gift_rules?: { gift_id: number | null; gift_name: string | null; team: string; team_id: number; points: number }[];
}

export interface HistoryEntry {
  public_id: string;
  battle_name: string;
  status: string;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  total_gifts: number;
  total_points: number;
  team_scores: Record<string, number>;
  top_supporters: { username: string; points: number; gifts: number; avatar: string | null }[];
  gifts_per_minute: number;
  points_per_minute: number;
  winner_team_name: string | null;
}
