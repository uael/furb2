# The kit mcp: servers of MCP

A number behind a way is its weight, and the skill `design` says how one is taken back.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Tools of MCP | `await mcp("name")` gives a server whose tools are functions, and an agent reads what they take when it asks | 90. Each tool in the text of each agent (20): thousands of tokens before the first word |
| Servers that an editor names | `kits/acp/editor.py` gives them to kits/mcp for the agent of that session and its copies. They stand in a file of the session that only you can read, and the first reply waits up to 30 s for them and reads how many tools each has | 90. In the setting of the project (30): each other agent gets them, and the log holds their secrets. No wait (45): the first reply does not know them. Their tools in full (20), as for all of MCP |
| Servers of the plugins of Claude Code | Those of each plugin that is on, by the same files that Claude Code reads, with what a project turns on or off for itself. They come last, so a name of yours is never taken | 88. A setting that names them again (50): each update moves the folder of a plugin |
| Servers of Codex | Those of `config.toml` in `~/.codex` and in the folder of the project, and of its plugins that are on, but for those that need the runtime of Codex. They come after those of Claude Code. A Python before 3.11 reads TOML by what its pip brings, and the list of servers says when there is none | 86. Only what `.mcp.json` names (40): he writes each server a second time. A reader of TOML of our own (45): some hundred lines for a Python that ends. The agent reads the file (10): the log would hold its secrets |
| A server whose code changed, or that hangs | `mcp(name, anew=True)`, or `/mcp name anew=yes`, ends its process with all that it started, begins it again and lists its tools. A call that waited there hears why it has no result. It holds for the folder of who asks, since each folder has a process of its own | 90. A verb of its own (45): one more text for what is rare. Watch its files (40): nobody knows which ones a server reads. `pkill` by the agent (15): it ends those of others too |
| A sign-in to a server | `mcp(name, sign_in=True)`, or `/mcp name sign_in=yes`, opens the browser of a person. furb registers there, keeps the token in a file that he alone can read, and makes the next one itself | 88. `npx mcp-remote` as the command (60): it wants Node, and a table for each server. The browser at the first refusal (35): an agent opens pages while nobody looks |

The server of figma answers 403 to a program that it does not know.
- A real server with no key that gives an image, links, a resource, structured content and a run with progress: `npx -y @modelcontextprotocol/server-everything`, with `get-tiny-image`, `get-resource-links`, `get-structured-content`, `get-resource-reference` and `trigger-long-running-operation`. deepwiki and context7 answer at an address with no key.
- The program looks for `.mcp.json` and `.codex/config.toml` in each folder above, so `try.py` has its folders in /tmp: below a home it read the servers of the person.
