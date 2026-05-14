import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import Docker from "dockerode";
import { z } from "zod";

const docker = new Docker({ socketPath: "/var/run/docker.sock" });

export function registerDockerTools(server: McpServer) {
  server.tool(
    "list_containers",
    "List all Docker containers with name, image, state, and restart count",
    {},
    async () => {
      const containers = await docker.listContainers({ all: true });
      const rows = await Promise.all(
        containers.map(async (c) => {
          const info = await docker.getContainer(c.Id).inspect();
          return {
            name: c.Names[0].replace("/", ""),
            image: c.Image,
            state: c.State,
            status: c.Status,
            restart_count: info.RestartCount,
          };
        })
      );
      return { content: [{ type: "text" as const, text: JSON.stringify(rows, null, 2) }] };
    }
  );

  server.tool(
    "get_logs",
    "Get logs from a Docker container",
    {
      container: z.string().describe("Container name or ID"),
      lines: z.number().default(100).describe("Number of lines"),
      since: z
        .string()
        .optional()
        .describe("Show logs since this time (e.g. '1h', '30m', or RFC3339)"),
    },
    async ({ container, lines, since }) => {
      const c = docker.getContainer(container);
      const opts: Docker.ContainerLogsOptions & { follow: false } = {
        stdout: true,
        stderr: true,
        tail: lines,
        timestamps: true,
        follow: false,
        ...(since ? { since } : {}),
      };

      const raw = await c.logs(opts);
      const text = raw
        .toString("utf8")
        .split("\n")
        .map((line) => line.slice(8))
        .filter(Boolean)
        .join("\n");

      return { content: [{ type: "text" as const, text }] };
    }
  );

  server.tool(
    "get_container_stats",
    "Get live CPU and memory usage for a container",
    { container: z.string().describe("Container name or ID") },
    async ({ container }) => {
      const stats = (await docker
        .getContainer(container)
        .stats({ stream: false })) as any;

      const cpuDelta =
        stats.cpu_stats.cpu_usage.total_usage -
        stats.precpu_stats.cpu_usage.total_usage;
      const sysDelta =
        stats.cpu_stats.system_cpu_usage -
        stats.precpu_stats.system_cpu_usage;
      const cpuPercent =
        sysDelta > 0
          ? (cpuDelta / sysDelta) * (stats.cpu_stats.online_cpus ?? 1) * 100
          : 0;

      const memUsage = stats.memory_stats.usage ?? 0;
      const memLimit = stats.memory_stats.limit ?? 1;

      return {
        content: [
          {
            type: "text" as const,
            text: JSON.stringify(
              {
                container,
                cpu_percent: cpuPercent.toFixed(2) + "%",
                memory_usage_mb: (memUsage / 1024 / 1024).toFixed(1),
                memory_limit_mb: (memLimit / 1024 / 1024).toFixed(1),
                memory_percent: ((memUsage / memLimit) * 100).toFixed(2) + "%",
              },
              null,
              2
            ),
          },
        ],
      };
    }
  );

  server.tool(
    "get_restarts",
    "List containers that have restarted at least N times",
    {
      min_restarts: z
        .number()
        .default(1)
        .describe("Minimum restart count to include"),
    },
    async ({ min_restarts }) => {
      const containers = await docker.listContainers({ all: true });
      const rows = await Promise.all(
        containers.map(async (c) => {
          const info = await docker.getContainer(c.Id).inspect();
          return {
            name: c.Names[0].replace("/", ""),
            state: c.State,
            restart_count: info.RestartCount,
            exit_code: info.State.ExitCode,
            started_at: info.State.StartedAt,
            finished_at: info.State.FinishedAt,
          };
        })
      );
      const filtered = rows.filter((r) => r.restart_count >= min_restarts);
      return {
        content: [{ type: "text" as const, text: JSON.stringify(filtered, null, 2) }],
      };
    }
  );
}
