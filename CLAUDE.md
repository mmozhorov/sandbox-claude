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

**Пройдено:** MCP протокол, remote transport (StreamableHTTP), tool loop, CLAUDE.md как context engineering, memory (4 типа + Learning Journal).

**Следующие темы:** reasoning поверх observability, multi-step agents, MCP Resources, RAG, eval.

**Phase 2 tasks:** incident_summary tool, PostgreSQL tool, алерт агент → Mattermost.

## Learning Journal (Google Drive)

Уроки хранятся в Google Drive папке **"AI Agent Learning Journal"**  
Folder ID: `1AU1Lcjc98JiHuSBv9WnNz-u7rANNd1Pc`

Используй Google Drive MCP tools (`mcp__claude_ai_Google_Drive__*`).

**Прочитать уроки** — в начале сессии:
1. `search_files` с query: `'1AU1Lcjc98JiHuSBv9WnNz-u7rANNd1Pc' in parents`
2. `download_file_content` для каждого файла

**Сохранить урок** — в конце сессии:
1. Определи номер следующего урока (счётчик из имён файлов в папке)
2. `create_file` с параметрами:
   - `title`: `NNN_YYYY-MM-DD_Topic.json` (NNN = трёхзначный номер)
   - `parentId`: `1AU1Lcjc98JiHuSBv9WnNz-u7rANNd1Pc`
   - `contentMimeType`: `application/json`
   - `disableConversionToGoogleType`: `true`
   - `textContent`: JSON с полями `id`, `date`, `topic`, `summary`, `built`, `insights[]`, `next[]`
