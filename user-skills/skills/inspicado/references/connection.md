# Connection

Use a connected Inspicado MCP server when available. The endpoint is:

```text
https://inspicado.com/api/mcp
```

Transport: Streamable HTTP. The public catalog is read-only. Do not request a user's
password, database credentials or media-storage keys to perform public research. Connection
and client permissions belong to the host; a skill's presence does not establish a connection.

The catalog requires an Inspicado account. Complete OAuth in the browser when the
client requests sign-in. A 401 means the client needs authorization. For a 403 with
`verification_required`, open [Verify your visit](https://inspicado.com/verify)
with the connected account, finish the check and retry the original request.
A successful check applies to other MCP clients connected to that account.

If the user requests setup, these are the supported configurations. Preserve unrelated
servers and settings. Run or write only the chosen client's configuration.

## Codex

```sh
codex mcp add inspicado --url https://inspicado.com/api/mcp
```

## Claude Code

```sh
claude mcp add inspicado --transport http https://inspicado.com/api/mcp
```

## Cursor

Merge this server into the user's `mcp.json`:

```json
{
  "mcpServers": {
    "inspicado": { "url": "https://inspicado.com/api/mcp" }
  }
}
```

For clients with a custom connector interface, use the endpoint as the server URL.
The current client documentation controls where that setting belongs. Setup details
are also available at https://inspicado.com/mcp.

After connection, discover tools and call `get_capabilities`. A reachable homepage is
not proof that the MCP transport works. Do not replace an unavailable public connection
with a private staging origin, application database or another service.
