const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getAccessToken(): string | null {
  return localStorage.getItem("zrx_access_token");
}

export function setAccessToken(token: string | null): void {
  if (token) {
    localStorage.setItem("zrx_access_token", token);
  } else {
    localStorage.removeItem("zrx_access_token");
  }
}

export function getGuestToken(): string | null {
  return sessionStorage.getItem("zrx_guest_token");
}

export function setGuestToken(token: string | null): void {
  if (token) {
    sessionStorage.setItem("zrx_guest_token", token);
  } else {
    sessionStorage.removeItem("zrx_guest_token");
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { useGuestToken?: boolean } = {}
): Promise<T> {
  const { useGuestToken, headers, ...rest } = options;
  const reqHeaders: Record<string, string> = {
    "Content-Type": "application/json",
    ...(headers as Record<string, string>),
  };

  if (useGuestToken) {
    const gTok = getGuestToken();
    if (gTok) reqHeaders["X-Guest-Token"] = gTok;
  } else {
    const aTok = getAccessToken();
    if (aTok) reqHeaders["Authorization"] = `Bearer ${aTok}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: reqHeaders,
    credentials: "include",
  });

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || err.message || msg;
    } catch {
      // ignore parse error
    }
    throw new ApiError(res.status, msg);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  get: <T>(path: string, useGuestToken = false) =>
    request<T>(path, { method: "GET", useGuestToken }),
  post: <T>(path: string, body?: unknown, useGuestToken = false) =>
    request<T>(path, {
      method: "POST",
      body: body !== undefined ? JSON.stringify(body) : undefined,
      useGuestToken,
    }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "PATCH",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
  put: <T>(path: string, body?: unknown, useGuestToken = false) =>
    request<T>(path, {
      method: "PUT",
      body: body !== undefined ? JSON.stringify(body) : undefined,
      useGuestToken,
    }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
