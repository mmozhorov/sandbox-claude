import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";

const PROMETHEUS_URL =
  process.env.PROMETHEUS_URL ?? "http://prometheus:9090";

async function promFetch(path: string, params: Record<string, string>) {
  const url = `${PROMETHEUS_URL}${path}?${new URLSearchParams(params)}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Prometheus ${res.status}: ${await res.text()}`);
  return res.json() as Promise<any>;
}

export function registerPrometheusTools(server: McpServer) {
  server.tool(
    "query_prometheus",
    "Execute a PromQL instant query. Useful for CPU, memory, network, and container metrics from Node Exporter and cAdvisor.",
    {
      query: z
        .string()
        .describe(
          "PromQL expression, e.g. 'rate(container_cpu_usage_seconds_total{name=\"mattermost\"}[5m])'"
        ),
      time: z
        .string()
        .optional()
        .describe("Evaluation time (RFC3339 or Unix timestamp). Defaults to now."),
    },
    async ({ query, time }) => {
      const params: Record<string, string> = { query };
      if (time) params.time = time;
      const result = await promFetch("/api/v1/query", params);
      return {
        content: [{ type: "text" as const, text: JSON.stringify(result.data, null, 2) }],
      };
    }
  );

  server.tool(
    "query_prometheus_range",
    "Execute a PromQL range query to see metrics over time (for trend analysis)",
    {
      query: z.string().describe("PromQL expression"),
      start: z.string().describe("Start time (RFC3339 or Unix timestamp)"),
      end: z.string().describe("End time (RFC3339 or Unix timestamp)"),
      step: z.string().default("60").describe("Resolution step in seconds"),
    },
    async ({ query, start, end, step }) => {
      const result = await promFetch("/api/v1/query_range", {
        query,
        start,
        end,
        step,
      });
      return {
        content: [{ type: "text" as const, text: JSON.stringify(result.data, null, 2) }],
      };
    }
  );

  server.tool(
    "get_prometheus_targets",
    "List all Prometheus scrape targets and their health status",
    {},
    async () => {
      const result = await promFetch("/api/v1/targets", {});
      const targets = result.data.activeTargets.map((t: any) => ({
        job: t.labels.job,
        instance: t.labels.instance,
        health: t.health,
        last_scrape: t.lastScrape,
        last_error: t.lastError || null,
      }));
      return {
        content: [{ type: "text" as const, text: JSON.stringify(targets, null, 2) }],
      };
    }
  );
}
