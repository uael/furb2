# The kit acp: other agents in furb, and furb in an editor

`acp.py` makes a model of another agent, and `editor.py` makes furb an agent of an editor.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| An image that a person pastes in the editor | `kits/sight/see.py` puts it where the programs that ask a model find it, and the ask holds its line `[image ..]`. Without that program the editor hears that furb takes none | 88. The image as a file and a word to look at it (45): a reply more, and a kit that is off by default |
| The effort of the model | A choice of its own beside the model, of the category `thought_level`, from the efforts that the provider names | 90. Each model once for each effort in one list (35): five times as many rows |
| How full the context is | `usage_update` at each change of what the daemon says of the agent | 88. With a price too (50): what a subscription covers has none |
| A session that the editor deletes | Its agent goes with its log, as by `/end` with `delete`, the first one of the folder too, but the last one that lives is refused | 84. Hidden from the list alone (55): he believes that it is gone |
| An agent that is paused, or that misses something outside, such as a model | It is told once as a message, with the command that ends it, and the request ends, since many editors send nothing while one is open. That command goes to the agent that waits, and its request then ends with the work. What only bounds the work, as a plan, stands among the thoughts | 87. A question with one answer (40): a form that nobody can fill in, since what is missing ends it. The request stays open (30): he cannot type the command |
| A title that a person sets, and the options before a session begins | Not offered: the protocol lets an editor see that by what `initialize` names | 60 for a title in a file of its own: no part of furb shows one |

- The official documents answer with Markdown: `page("https://agentclientprotocol.com/protocol/v1/prompt-turn.md")`, and `llms.txt` there lists them all. `/updates` says what became stable since you looked.
- A real agent with no key and no cost: `opencode acp` offers models that end in `-free`, so `acp/opencode/opencode/deepseek-v4.1-flash-free` plays `acp.py` whole in 5 s, with a file that it writes and a second ask in the same session. The list of its models moves: a name that is gone tells those that there are.
- A real client with no window: `npx -y acpx@latest --agent "python3 kits/acp/editor.py" ...`, and `try_editor.py --tck` for the official kit.
- `try_editor.py` takes no `FURB`: it seeks the program below `FURB_ROOT`, as `editor.py` does. So a draft plays at GitHub by `--cloud -- 'FURB_ROOT="$PWD/target/ready" python3 -B kits/acp/try_editor.py'`. Without it each case ends with `no answer to 2 came`, which reads as a fault of the kit.
- The editor waits for the line that ends each look, so the daemon tells the past of an agent that is not there too, as empty: a silent return there let an editor wait for ever.
- What an agent does at its start, `setup` with its programs and its answer, stands in the log like work of the person: `entry()` leaves it out by the author of the call. Without that each session of an editor began with the word `null`, as `two` in `try_editor.py` shows.
