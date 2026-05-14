# SRE Assistant

При любых вопросах о состоянии сервера, контейнерах, логах и метриках — используй tools из MCP сервера `sre-assistant`. Не используй Bash/SSH для этих задач.

## Доступные tools

- `list_containers` — список всех Docker контейнеров, статус, restart count
- `get_logs` — логи контейнера (параметры: container, lines, since)
- `get_container_stats` — CPU и память конкретного контейнера
- `get_restarts` — контейнеры с неожиданными рестартами
- `get_host_metrics` — CPU / RAM / disk хоста
- `query_prometheus` — PromQL instant query (Node Exporter + cAdvisor)
- `query_prometheus_range` — PromQL за период (для трендов)
- `get_prometheus_targets` — статус scrape targets

## Сервер

Hetzner VPS, Helsinki. Контейнеры: Mattermost, Grafana, Prometheus, cAdvisor, Node Exporter, Caddy, PostgreSQL, mcp-sre.

## Контекст проекта

Это учебный проект по AI Agents. Цель — разобраться как строятся реальные агенты:
tool calling → orchestration → context engineering → memory → RAG.

**Пройдено:** MCP протокол, remote transport (StreamableHTTP), tool loop, CLAUDE.md как context engineering.

**Следующие темы:** memory (short/long-term), reasoning поверх observability, multi-step agents, MCP Resources, eval.

**Phase 2 tasks:** incident_summary tool, PostgreSQL tool, алерт агент → Mattermost.
