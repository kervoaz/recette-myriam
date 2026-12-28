import { loadRepoState, authorizePin } from "./_lib/github.js";
import { createToolSession, GEMINI_FUNCTION_DECLARATIONS } from "./_lib/tools.js";

/**
 * MCP Streamable HTTP endpoint (JSON-RPC 2.0 over POST /api/mcp).
 * Ready for future connection to Gemini Custom Apps / Claude / ChatGPT MCP clients.
 * Authenticate via `Authorization: Bearer <EDIT_PIN>`.
 * Jamais dans l'adresse : elle finit dans les journaux.
 */
function toJsonSchemaType(t) {
  return String(t || "string").toLowerCase();
}

function convertSchema(paramObj) {
  if (!paramObj) return { type: "object", properties: {} };
  const props = {};
  for (const [k, v] of Object.entries(paramObj.properties || {})) {
    const out = {
      type: toJsonSchemaType(v.type),
      description: v.description || "",
    };
    if (v.items) {
      out.items = { type: toJsonSchemaType(v.items.type) };
    }
    props[k] = out;
  }
  return {
    type: "object",
    properties: props,
    ...(paramObj.required ? { required: paramObj.required } : {}),
  };
}

export default async function handler(req, res) {
  if (req.method === "GET") {
    return res.status(200).json({
      name: "carnet-recettes-myriam-mcp",
      version: "2.0.0",
      protocol: "mcp-streamable-http",
      status: "ready",
    });
  }

  if (req.method !== "POST") {
    res.setHeader("Allow", "GET, POST");
    return res.status(405).json({ error: "Method Not Allowed" });
  }

  const authHeader = req.headers.authorization || "";
  const bearer = authHeader.startsWith("Bearer ") ? authHeader.slice(7).trim() : "";
  const pin = bearer || req.headers["x-edit-pin"] || "";
  const pinCheck = authorizePin(req, pin);
  if (!pinCheck.ok) {
    return res.status(pinCheck.status).json({
      jsonrpc: "2.0",
      error: { code: -32001, message: pinCheck.body.error },
      id: null,
    });
  }

  const rpc = typeof req.body === "string" ? JSON.parse(req.body || "{}") : req.body || {};
  const { id = null, method, params = {} } = rpc;

  try {
    if (method === "initialize") {
      return res.status(200).json({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: "2025-03-26",
          capabilities: { tools: {} },
          serverInfo: {
            name: "carnet-recettes-myriam",
            version: "2.0.0",
          },
        },
      });
    }

    if (method === "notifications/initialized") {
      return res.status(202).end();
    }

    if (method === "tools/list") {
      const tools = GEMINI_FUNCTION_DECLARATIONS.map((fn) => ({
        name: fn.name,
        description: fn.description,
        inputSchema: convertSchema(fn.parameters),
      }));
      return res.status(200).json({
        jsonrpc: "2.0",
        id,
        result: { tools },
      });
    }

    if (method === "tools/call") {
      const state = await loadRepoState();
      const toolSession = createToolSession(state, null, {
        apiKey: process.env.GEMINI_API_KEY || "",
        model: process.env.GEMINI_MODEL || "gemini-flash-latest",
      });
      const output = await toolSession.executeTool(params.name, params.arguments || {});
      const commitInfo = await toolSession.flushCommitIfNeeded();
      return res.status(200).json({
        jsonrpc: "2.0",
        id,
        result: {
          content: [
            {
              type: "text",
              text: JSON.stringify({ ...output, commit: commitInfo }, null, 2),
            },
          ],
        },
      });
    }

    return res.status(200).json({
      jsonrpc: "2.0",
      id,
      error: { code: -32601, message: `Method not found: ${method}` },
    });
  } catch (err) {
    return res.status(200).json({
      jsonrpc: "2.0",
      id,
      error: { code: -32000, message: err.message },
    });
  }
}
