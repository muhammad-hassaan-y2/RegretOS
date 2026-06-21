#!/usr/bin/env node

const DEFAULT_URL = "http://127.0.0.1:8011/paperclip/heartbeat";

function parseArgs(argv) {
  const args = { action: "health", data: {} };
  for (const item of argv) {
    if (item.startsWith("--action=")) {
      args.action = item.slice("--action=".length);
    } else if (item.startsWith("--url=")) {
      args.url = item.slice("--url=".length);
    } else if (item.startsWith("--data=")) {
      args.data = JSON.parse(item.slice("--data=".length));
    } else if (item.startsWith("--agent=")) {
      args.agent = item.slice("--agent=".length);
    }
  }
  return args;
}

async function readStdin() {
  if (process.stdin.isTTY) {
    return "";
  }
  const chunks = [];
  for await (const chunk of process.stdin) {
    chunks.push(Buffer.from(chunk));
  }
  return Buffer.concat(chunks).toString("utf8").trim();
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const raw = await readStdin();
  let stdinPayload = {};
  if (raw) {
    try {
      stdinPayload = JSON.parse(raw);
    } catch {
      stdinPayload = { raw_input: raw };
    }
  }

  const url = args.url || process.env.REGRET_OS_PAPERCLIP_URL || DEFAULT_URL;
  const action = stdinPayload.action || args.action;
  const data = {
    ...args.data,
    ...(stdinPayload.data || {}),
    paperclip_runtime: {
      agent: args.agent || "regret-os-orchestrator",
      source: "paperclip_process_adapter",
      received_keys: Object.keys(stdinPayload),
    },
  };

  const headers = { "Content-Type": "application/json" };
  const apiKey = process.env.PAPERCLIP_API_KEY || process.env.REGRET_OS_PAPERCLIP_API_KEY;
  if (apiKey) {
    headers.Authorization = `Bearer ${apiKey}`;
  }

  const response = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify({
      action,
      data,
      event_id: stdinPayload.event_id || stdinPayload.id,
    }),
  });

  const text = await response.text();
  if (!response.ok) {
    console.error(text || `Regret OS Paperclip bridge failed with ${response.status}`);
    process.exit(1);
  }
  process.stdout.write(text);
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : String(error));
  process.exit(1);
});
