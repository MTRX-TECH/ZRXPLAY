import math
import time
import uuid
from collections import deque
from threading import Lock
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class PerformanceMetricsCollector:
    """Thread-safe in-memory sliding-window performance telemetry."""

    def __init__(self, max_samples: int = 2000) -> None:
        self._lock = Lock()
        self._latencies_ms: deque[float] = deque(maxlen=max_samples)
        self._route_latencies: dict[str, deque[float]] = {}
        self._total_requests = 0
        self._error_requests = 0
        self._ws_active_connections = 0
        self._ws_total_connects = 0
        self._ws_reconnects = 0
        self._ws_events_sent = 0
        self._ws_delivery_ms: deque[float] = deque(maxlen=max_samples)

    def record_http(self, route: str, status_code: int, duration_ms: float) -> None:
        with self._lock:
            self._total_requests += 1
            if status_code >= 500:
                self._error_requests += 1
            self._latencies_ms.append(duration_ms)
            bucket = self._route_latencies.setdefault(route, deque(maxlen=500))
            bucket.append(duration_ms)

    def record_ws_connect(self, is_reconnect: bool = False) -> None:
        with self._lock:
            self._ws_active_connections += 1
            self._ws_total_connects += 1
            if is_reconnect:
                self._ws_reconnects += 1

    def record_ws_disconnect(self) -> None:
        with self._lock:
            self._ws_active_connections = max(0, self._ws_active_connections - 1)

    def record_ws_broadcast(self, duration_ms: float, recipient_count: int) -> None:
        with self._lock:
            self._ws_events_sent += recipient_count
            self._ws_delivery_ms.append(duration_ms)

    @staticmethod
    def _percentile(sorted_vals: list[float], pct: float) -> float:
        if not sorted_vals:
            return 0.0
        idx = min(len(sorted_vals) - 1, max(0, math.ceil((pct / 100.0) * len(sorted_vals)) - 1))
        return round(sorted_vals[idx], 2)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            all_lat = sorted(self._latencies_ms)
            ws_lat = sorted(self._ws_delivery_ms)
            per_route = {}
            for route, q in self._route_latencies.items():
                s = sorted(q)
                per_route[route] = {
                    "count": len(s),
                    "p50_ms": self._percentile(s, 50),
                    "p95_ms": self._percentile(s, 95),
                    "p99_ms": self._percentile(s, 99),
                }
            return {
                "http": {
                    "total_requests": self._total_requests,
                    "error_5xx_count": self._error_requests,
                    "error_rate_pct": round(
                        (self._error_requests / max(1, self._total_requests)) * 100, 3
                    ),
                    "p50_ms": self._percentile(all_lat, 50),
                    "p95_ms": self._percentile(all_lat, 95),
                    "p99_ms": self._percentile(all_lat, 99),
                    "by_route": per_route,
                },
                "websocket": {
                    "active_connections": self._ws_active_connections,
                    "total_connects": self._ws_total_connects,
                    "reconnects": self._ws_reconnects,
                    "events_delivered": self._ws_events_sent,
                    "delivery_p50_ms": self._percentile(ws_lat, 50),
                    "delivery_p95_ms": self._percentile(ws_lat, 95),
                    "delivery_p99_ms": self._percentile(ws_lat, 99),
                },
            }

    def reset(self) -> None:
        with self._lock:
            self._latencies_ms.clear()
            self._route_latencies.clear()
            self._ws_delivery_ms.clear()
            self._total_requests = 0
            self._error_requests = 0
            self._ws_events_sent = 0


metrics_collector = PerformanceMetricsCollector()


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID and X-Process-Time-Ms headers and record request latency."""

    async def dispatch(self, request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        route = request.url.path
        metrics_collector.record_http(route, response.status_code, elapsed_ms)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response
