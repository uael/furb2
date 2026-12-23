# The kit acp: other agents in furb, and furb in an editor

`acp.py` makes a model of another agent, and `editor.py` makes furb an agent of an editor. A number behind a way is its weight, and the skill `design` says how one is taken back.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| An image that a person pastes in the editor | `kits/sight/see.py` puts it where the programs that ask a model find it, and the ask holds its line `[image ..]`. Without that program the editor hears that furb takes none | 88. The image as a file and a word to look at it (45): a reply more, and a kit that is off by default |
| The effort of the model | A choice of its own beside the model, of the category `thought_level`, from the efforts that the provider names | 90. Each model once for each effort in one list (35): five times as many rows |
| How full the context is | `usage_update` at each change of what the daemon says of the agent | 88. With a price too (50): what a subscription covers has none |
| A session that the editor deletes | Its agent goes with its log, as by `/end` with `delete`. `main` stays, since people come in there | 84. Hidden from the list alone (55): he believes that it is gone |
| A title that a person sets, and the options before a session begins | Not offered: the protocol lets an editor see that by what `initialize` names | 60 for a title in a file of its own: no part of furb shows one |

- The official documents answer with Markdown: `page("https://agentclientprotocol.com/protocol/v1/prompt-turn.md")`, and `llms.txt` there lists them all. `/updates` says what became stable since you looked.
- A real agent with no key and no cost: `opencode acp` offers models that end in `-free`, so `acp/opencode/opencode/deepseek-v4.1-flash-free` plays `acp.py` whole in 5 s, with a file that it writes and a second ask in the same session. The list of its models moves: a name that is gone tells those that there are.
- A real client with no window: `npx -y acpx@latest --agent "python3 kits/acp/editor.py" ...`, and `try_editor.py --tck` for the official kit.
