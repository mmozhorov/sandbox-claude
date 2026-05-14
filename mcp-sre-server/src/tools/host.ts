import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import si from "systeminformation";

export function registerHostTools(server: McpServer) {
  server.tool(
    "get_host_metrics",
    "Get CPU load, memory usage, and disk usage for the host server",
    {},
    async () => {
      const [load, mem, disk] = await Promise.all([
        si.currentLoad(),
        si.mem(),
        si.fsSize(),
      ]);

      const metrics = {
        cpu: {
          load_percent: load.currentLoad.toFixed(1) + "%",
          cores: load.cpus.length,
        },
        memory: {
          total_gb: (mem.total / 1e9).toFixed(2),
          used_gb: (mem.used / 1e9).toFixed(2),
          free_gb: (mem.free / 1e9).toFixed(2),
          percent: ((mem.used / mem.total) * 100).toFixed(1) + "%",
        },
        disks: disk.map((d) => ({
          mount: d.mount,
          size_gb: (d.size / 1e9).toFixed(1),
          used_gb: (d.used / 1e9).toFixed(1),
          use_percent: d.use.toFixed(1) + "%",
        })),
      };

      return {
        content: [{ type: "text" as const, text: JSON.stringify(metrics, null, 2) }],
      };
    }
  );
}
