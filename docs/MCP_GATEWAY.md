
# ChatGPT MCP Gateway

The MCP gateway exposes typed desktop-control tools over the Streamable HTTP transport at /mcp. It calls the private relay API; the relay controller credential stays on the server.

## Environment

- CHATGPT_RC_RELAY_API_URL: private relay API base URL.
- CHATGPT_RC_CONTROLLER_TOKEN: relay controller secret.
- CHATGPT_RC_MCP_ACCESS_TOKEN: separate secret used to protect the MCP endpoint.

Run:

~~~bash
uvicorn chatgpt_remote_control.mcp_gateway:app --host 127.0.0.1 --port 8767
~~~

Publish only behind HTTPS. Configure the ChatGPT MCP connection using the public HTTPS URL ending in /mcp and the MCP access credential, if the selected ChatGPT connection method supports bearer-token authentication. Availability of custom MCP connections depends on the ChatGPT product, plan, and workspace settings.

Tools include device listing, session start/stop, screenshot capture, mouse movement/click/scroll, keyboard press/hotkey, and text input.

This is an initial bearer-token gateway, not a complete OAuth authorization server. Before public multi-user use, implement OAuth, per-user device ownership, per-device permission grants, audit events, credential rotation/revocation, and rate limits.
