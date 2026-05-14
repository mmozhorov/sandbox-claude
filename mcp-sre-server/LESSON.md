# Урок: Remote MCP Server для SRE

### Что мы построили

Remote MCP Server — Node.js сервис на VPS, который даёт Claude структурированный доступ к серверу через HTTPS. Claude вызывает tools, tools выполняют реальные действия, результат возвращается Claude для анализа.

```
Ты → Claude (думает) → MCP tool → VPS (Docker/Prometheus) → ответ
```

---

### Стек

- `@modelcontextprotocol/sdk` — MCP сервер (StreamableHTTP транспорт)
- `dockerode` — Docker API через unix socket
- `systeminformation` — CPU/RAM/disk через /proc
- `express` — HTTP сервер
- `zod` — валидация параметров tools
- Caddy — HTTPS reverse proxy
- Docker Compose — деплой

---

### 8 tools

| Tool | Источник данных |
|---|---|
| `list_containers` | Docker API — docker ps + inspect |
| `get_logs` | Docker API — docker logs |
| `get_container_stats` | Docker API — CPU/memory дельта |
| `get_restarts` | Docker API — RestartCount |
| `get_host_metrics` | /proc через systeminformation |
| `query_prometheus` | Prometheus HTTP API /api/v1/query |
| `query_prometheus_range` | Prometheus HTTP API /api/v1/query_range |
| `get_prometheus_targets` | Prometheus HTTP API /api/v1/targets |

---

### Ключевые концепции

**MCP vs SSH** — MCP даёт контролируемый контракт: только разрешённые операции. SSH даёт полный доступ. MCP лучше для агентов и автоматизации.

**Tool calling** — Claude сам решает какой tool вызвать и с какими параметрами, на основе описания (description) каждого tool на английском.

**Context engineering** — CLAUDE.md управляет поведением Claude: какие tools использовать, что знать о проекте.

**StreamableHTTP vs SSE** — старый транспорт SSE (отдельные /sse и /messages endpoints) не поддерживается Claude Code. Новый StreamableHTTP — один endpoint /mcp, Claude Code его понимает.

---

### Пройденные темы AI Agents

- [x] MCP протокол — что такое, remote vs local
- [x] Tool calling — как Claude решает что вызвать
- [x] Context engineering — CLAUDE.md
- [x] Orchestration — Claude как оркестратор
- [x] Transport layer — SSE vs StreamableHTTP

---

### Следующие темы

- **Tool loop** — как агент итерирует через несколько вызовов
- [x] **Memory** — short-term (контекст), long-term (PostgreSQL), episodic
- **Reasoning поверх observability** — structured prompts для анализа метрик
- **Multi-step agents** — агент который сам планирует последовательность
- **MCP Resources** — не только tools, но и данные
- **Eval** — как проверять что агент работает правильно

---

## Урок: Memory в AI Agents

### Четыре типа памяти

| Тип | Где живёт | Пример |
|---|---|---|
| **In-context** | Окно контекста LLM | Текущий разговор |
| **External storage** | БД, файлы, S3 | История уроков в PostgreSQL |
| **Episodic** | Конкретные прошлые события | "В прошлый раз разбирали transport" |
| **Semantic** | Факты и знания о системе | Базовые уровни CPU нашего VPS |

Большинство production агентов комбинируют: **in-context** для текущей задачи + **external storage** как долгосрочная память.

---

### Проблема без памяти

Каждая сессия начинается с нуля. Агент не знает:
- что уже изучено
- что решалось раньше
- какой контекст проекта

Решение — **персистентная memory**: агент сохраняет важное в БД и достаёт при следующей сессии.

---

### Learning Journal — пример

Конкретный пример: дневник обучения AI Agents на этом VPS.

**Схема таблицы:**
```sql
CREATE TABLE lessons (
  id       SERIAL PRIMARY KEY,
  date     DATE     DEFAULT CURRENT_DATE,
  topic    TEXT,       -- "MCP Transport"
  summary  TEXT,       -- что изучили
  built    TEXT,       -- что построили
  insights TEXT[],     -- ключевые инсайты
  next     TEXT[]      -- что дальше
);
```

**Два MCP tool:**
- `save_lesson` — сохранить урок в конце сессии
- `get_lessons` — достать историю в начале сессии

**Сценарий с памятью:**
```
Начало сессии:
  Claude → get_lessons() → видит что пройдено
  Claude: "Ты знаешь MCP + tool calling. Сегодня — memory."

Конец сессии:
  Claude → save_lesson(topic, summary, insights, next)
  → записано в PostgreSQL
```

---

### Ключевые концепции

**Memory как tool** — агент сам решает когда читать и писать память. Не автоматически — именно через tool calling, так же как и другие инструменты.

**Write vs Read** — запись в конце сессии (эпилог), чтение в начале (пролог). Это паттерн **episodic memory**.

**PostgreSQL vs Vector DB** — для структурированных записей хватает обычного SQL. Vector DB нужен когда ищешь по смыслу ("найди похожие инциденты") — это **RAG**, следующая тема.

---

### Phase 2 tasks

- `incident_summary` — Claude анализирует логи + метрики, выдаёт отчёт
- `get_journald_logs` — логи systemd сервисов
- PostgreSQL tool — состояние БД Mattermost
- Алерт агент — мониторит метрики, пишет в Mattermost при аномалии
- RAG — семантический поиск по прошлым инцидентам
