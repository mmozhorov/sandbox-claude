import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { registerDockerTools } from "./tools/docker.js";
import { registerHostTools } from "./tools/host.js";
import { registerPrometheusTools } from "./tools/prometheus.js";
import { registerMemoryTools } from "./tools/memory.js";

const PORT = parseInt(process.env.PORT ?? "3100");
const SECRET = process.env.MCP_SECRET;

const app = express();
app.use(express.json());

function authMiddleware(
  req: express.Request,
  res: express.Response,
  next: express.NextFunction
) {
  if (!SECRET) return next();
  if (req.headers.authorization !== `Bearer ${SECRET}`) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }
  next();
}

function createServer(): McpServer {
  const server = new McpServer({ name: "sre-assistant", version: "1.0.0" });
  registerDockerTools(server);
  registerHostTools(server);
  registerPrometheusTools(server);
  registerMemoryTools(server);
  return server;
}

app.all("/mcp", authMiddleware, async (req, res) => {
  const server = createServer();
  const transport = new StreamableHTTPServerTransport({
    sessionIdGenerator: undefined,
  });
  await server.connect(transport);
  await transport.handleRequest(req, res, req.method === "POST" ? req.body : undefined);
  res.on("close", () => {
    transport.close();
    server.close();
  });
});

app.get("/health", (_req, res) => res.json({ status: "ok" }));

app.listen(PORT, () => console.log(`MCP SRE server listening on :${PORT}`));
