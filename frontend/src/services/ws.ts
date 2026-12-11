export type WsMessageHandler = (event: string, data: any, serverTime: string) => void;

export function connectRoomWebSocket(
  roomId: string,
  auth: { token?: string | null; guestToken?: string | null },
  onMessage: WsMessageHandler,
  onStatusChange?: (connected: boolean) => void
): () => void {
  const wsBase =
    import.meta.env.VITE_WS_BASE_URL ||
    `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;

  const params = new URLSearchParams();
  if (auth.token) params.set("token", auth.token);
  if (auth.guestToken) params.set("guest_token", auth.guestToken);

  const url = `${wsBase}/ws/rooms/${roomId}?${params.toString()}`;
  let ws: WebSocket | null = null;
  let closedByCaller = false;
  let pingTimer: number | null = null;
  let reconnectTimer: number | null = null;

  const connect = () => {
    if (closedByCaller) return;
    ws = new WebSocket(url);

    ws.onopen = () => {
      onStatusChange?.(true);
      pingTimer = window.setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 20000);
    };

    ws.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        if (parsed.event && parsed.event !== "pong") {
          onMessage(parsed.event, parsed.data, parsed.server_time);
        }
      } catch {
        // ignore malformed
      }
    };

    ws.onclose = () => {
      onStatusChange?.(false);
      if (pingTimer) clearInterval(pingTimer);
      if (!closedByCaller) {
        reconnectTimer = window.setTimeout(connect, 2000);
      }
    };
  };

  connect();

  return () => {
    closedByCaller = true;
    if (pingTimer) clearInterval(pingTimer);
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (ws) ws.close();
  };
}
