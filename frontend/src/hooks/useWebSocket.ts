import { useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { NotificationItem } from "../types";

export function useNotificationWebSocket(
  token: string | null,
  onNotification?: (notif: NotificationItem) => void
) {
  const queryClient = useQueryClient();
  const callbackRef = useRef(onNotification);
  callbackRef.current = onNotification;

  useEffect(() => {
    if (!token) return;
    const apiBase = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");
    let wsUrl: string;
    if (apiBase) {
      const parsed = new URL(apiBase);
      const wsProto = parsed.protocol === "https:" ? "wss:" : "ws:";
      wsUrl = `${wsProto}//${parsed.host}/api/v1/ws/notifications?token=${encodeURIComponent(token)}`;
    } else {
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      wsUrl = `${protocol}//${window.location.host}/api/v1/ws/notifications?token=${encodeURIComponent(token)}`;
    }
    const ws = new WebSocket(wsUrl);

    const heartbeat = window.setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send("ping");
      }
    }, 25000);

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg?.type === "notification" && msg.data) {
          queryClient.invalidateQueries({ queryKey: ["notifications"] });
          queryClient.invalidateQueries({ queryKey: ["issues"] });
          queryClient.invalidateQueries({ queryKey: ["assignments"] });
          callbackRef.current?.(msg.data as NotificationItem);
        }
      } catch {
        // ignore malformed frames
      }
    };

    return () => {
      window.clearInterval(heartbeat);
      ws.close();
    };
  }, [token, queryClient]);
}
