# ZRXPLAY REST API (`/api/v1`) & WebSocket Protocol (`/ws/rooms/{room_id}`)

- **Auth:** `/auth/register` (Host only), `/auth/login`, `/auth/logout`, `/auth/refresh`, `/auth/verify-email`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/me`
- **Quizzes:** `/quizzes`, `/quizzes/{id}`, `/quizzes/{id}/duplicate`, `/quizzes/{id}/publish`, `/quizzes/{id}/archive`, `/quizzes/{id}/questions`, `/quizzes/{id}/questions/reorder`, `/questions/{id}`
- **Rooms:** `/rooms/archetypes`, `/rooms`, `/rooms/{id}`, `/rooms/{id}/start`, `/rooms/{id}/pause`, `/rooms/{id}/resume`, `/rooms/{id}/advance`, `/rooms/{id}/end`, `/rooms/{id}/remove-player`, `/rooms/{id}/results`, `/rooms/{id}/host-report`
- **Guest Players:** `/guest/join`, `/guest/reconnect`, `/guest/room-state`, `/guest/opponents`, `/guest/answer`, `/guest/action`
- **Admin:** `/admin/overview`, `/admin/users`, `/admin/users/{id}/status`, `/admin/rooms/active`, `/admin/reports`, `/admin/reports/{id}`, `/admin/quizzes/{id}`, `/admin/audit-logs`, `/admin/settings`, `/admin/settings/{key}`, `/admin/system-health`

OpenAPI documentation is auto-generated at `/docs` and `/openapi.json`.
