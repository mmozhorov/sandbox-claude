import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import Database from "better-sqlite3";
import { z } from "zod";
import path from "path";

const DB_PATH = process.env.LESSONS_DB_PATH ?? "/data/lessons.db";

let db: Database.Database | null = null;

function getDb(): Database.Database {
  if (!db) {
    db = new Database(DB_PATH);
    db.exec(`
      CREATE TABLE IF NOT EXISTS lessons (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        date     TEXT    NOT NULL DEFAULT (date('now')),
        topic    TEXT    NOT NULL,
        summary  TEXT    NOT NULL,
        built    TEXT,
        insights TEXT    DEFAULT '[]',
        next     TEXT    DEFAULT '[]'
      )
    `);
  }
  return db;
}

export function registerMemoryTools(server: McpServer) {
  server.tool(
    "save_lesson",
    "Save a lesson about AI agents to the learning journal. Call this at the end of a learning session.",
    {
      topic: z.string().describe("Lesson topic, e.g. 'MCP Transport', 'Memory'"),
      summary: z.string().describe("What was learned in 2-3 sentences"),
      built: z.string().optional().describe("What was built hands-on during this lesson"),
      insights: z
        .array(z.string())
        .default([])
        .describe("Key insights and non-obvious things learned"),
      next: z
        .array(z.string())
        .default([])
        .describe("Topics planned for next sessions"),
    },
    async ({ topic, summary, built, insights, next }) => {
      const stmt = getDb().prepare(`
        INSERT INTO lessons (topic, summary, built, insights, next)
        VALUES (?, ?, ?, ?, ?)
      `);
      const result = stmt.run(
        topic,
        summary,
        built ?? null,
        JSON.stringify(insights),
        JSON.stringify(next)
      );
      return {
        content: [
          {
            type: "text" as const,
            text: `Lesson saved (id=${result.lastInsertRowid}): "${topic}"`,
          },
        ],
      };
    }
  );

  server.tool(
    "get_lessons",
    "Retrieve lessons from the learning journal. Use at the start of a session to recall past progress.",
    {
      topic: z
        .string()
        .optional()
        .describe("Filter by topic substring (case-insensitive)"),
      limit: z.number().default(10).describe("Max number of lessons to return"),
    },
    async ({ topic, limit }) => {
      let rows: any[];
      if (topic) {
        rows = getDb()
          .prepare(`SELECT * FROM lessons WHERE topic LIKE ? ORDER BY date DESC, id DESC LIMIT ?`)
          .all(`%${topic}%`, limit);
      } else {
        rows = getDb()
          .prepare(`SELECT * FROM lessons ORDER BY date DESC, id DESC LIMIT ?`)
          .all(limit);
      }

      if (rows.length === 0) {
        return { content: [{ type: "text" as const, text: "No lessons found." }] };
      }

      const text = rows
        .map((r) => {
          const insights: string[] = JSON.parse(r.insights ?? "[]");
          const next: string[] = JSON.parse(r.next ?? "[]");
          const lines = [
            `## [${r.id}] ${r.topic} — ${r.date}`,
            r.summary,
            r.built ? `**Built:** ${r.built}` : null,
            insights.length ? `**Insights:** ${insights.join(" | ")}` : null,
            next.length ? `**Next:** ${next.join(", ")}` : null,
          ];
          return lines.filter(Boolean).join("\n");
        })
        .join("\n\n---\n\n");

      return { content: [{ type: "text" as const, text }] };
    }
  );
}
