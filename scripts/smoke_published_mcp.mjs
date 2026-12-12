#!/usr/bin/env node
/**
 * Cold-install smoke test for the PUBLISHED npm MCP server (`ashby-location-filter`).
 * Installs from npm via `npx -y --package=ashby-location-filter ashby-location-filter-mcp`
 * and verifies JSON-RPC 2.0 `initialize` + `tools/list` over stdio.
 */
import { spawn } from "node:child_process";
import readline from "node:readline";

const child = spawn(
  "npx",
  ["-y", "--package=ashby-location-filter", "ashby-location-filter-mcp"],
  { stdio: ["pipe", "pipe", "pipe"] }
);

let stderrBuf = "";
child.stderr.on("data", (chunk) => { stderrBuf += chunk.toString(); });

const rl = readline.createInterface({ input: child.stdout });
const seen = new Map();

const timer = setTimeout(() => {
  child.kill("SIGKILL");
  console.error("FAIL: MCP smoke timed out.\n", stderrBuf.slice(-1500));
  process.exit(1);
}, 90_000);

rl.on("line", (line) => {
  const trimmed = line.trim();
  if (!trimmed.startsWith("{")) return;
  try {
    const msg = JSON.parse(trimmed);
    if (msg.id !== undefined) seen.set(msg.id, msg);
  } catch {
    // ignore non-JSON diagnostic lines
  }
  if (seen.has(1) && seen.has(2)) {
    clearTimeout(timer);
    const tools = seen.get(2)?.result?.tools || [];
    child.kill("SIGTERM");
    if (!Array.isArray(tools) || tools.length < 1) {
      console.error("FAIL: tools/list returned no tools:", JSON.stringify(seen.get(2)));
      process.exit(1);
    }
    console.log(`PASS: ashby-location-filter-mcp answered initialize + tools/list (${tools.length} tools).`);
    process.exit(0);
  }
});

child.on("exit", (code) => {
  if (!seen.has(2)) {
    clearTimeout(timer);
    console.error(`FAIL: MCP server exited early with code ${code}.\n`, stderrBuf.slice(-1500));
    process.exit(1);
  }
});

const reqs = [
  {
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "published-mcp-smoke", version: "1.0.0" },
    },
  },
  { jsonrpc: "2.0", method: "notifications/initialized" },
  { jsonrpc: "2.0", id: 2, method: "tools/list" },
];
for (const r of reqs) {
  child.stdin.write(JSON.stringify(r) + "\n");
}
