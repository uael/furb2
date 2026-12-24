<!-- Made by xtask/check/pages.py from the program. Change the text there, and run it with --write. -->

# Commands

## In the window

Type `/` and a few letters, or press Ctrl+P and search. An agent can do each of these too.

| Command | What it does | Kit |
|---|---|---|
| `/add_provider` | Add a provider of models | openai |
| `/agents` | See the agents and their work | agents |
| `/away` | Work and ask me nothing | choose |
| `/bring_back` | Open a session in a pane | rex |
| `/btw` | Ask something aside | agents |
| `/budget` | Set a budget | ceiling |
| `/changes` | Review and comment on the changes | git |
| `/claude_accounts` | See or switch the Claude accounts | claude |
| `/claude_login` | Sign in to Claude | claude |
| `/clear` | Begin anew. `/clear back` brings the past again, `/clear stop` also ends what runs |  |
| `/close_pane` | Close this pane of Rex. The session goes on, and so does all that runs in it | rex |
| `/codex_login` | Sign in to ChatGPT | codex |
| `/compact` | Compact the context | compact |
| `/config` | Show every setting and change it in its place, or change one: /config key value |  |
| `/context` | Show or fold what fills the context of this agent |  |
| `/copies` | See where sessions are copied | copies |
| `/copy` | Copy the last thing that an agent said. A drag of the mouse copies any part |  |
| `/cost` | See the tokens that were used | agents |
| `/decisions` | Look at what was decided, and take another way | choose |
| `/dictate` | Dictate, and choose how: with no word it opens the settings | dictation |
| `/discussions` | See what is said at lines | discussions |
| `/find` | Find a text in this session, back in time. ctrl+f does the same |  |
| `/goal` | Work until a command ends well | wishes |
| `/help` | See what you can do here, with its key, and find the rest by a few letters |  |
| `/image` | Put an image into the message: that of the clipboard, or the file at a path on this machine | sight |
| `/install` | Add a kit from a repository | store |
| `/invite` | Invite a guest | invite |
| `/issues` | Take work from the issues | git |
| `/later` | Put a question off | choose |
| `/login` | Sign in to a provider of models, or see where you are signed in |  |
| `/mcp` | List MCP servers and sign in | mcp |
| `/members` | Say who takes part, who is here, since when each other one is gone, and what each may do |  |
| `/models` | List the models | agents |
| `/openrouter_login` | Sign in to OpenRouter | openai |
| `/pause` | Pause the agent | agents |
| `/plan` | Think first and change nothing | plan |
| `/read_only` | Let the agent change no file | guard |
| `/recap` | See what happened since a moment | agents |
| `/refresh` | Begin this window anew at once, with your message and your place as they are. f7 does the same |  |
| `/rename` | Rename an agent | agents |
| `/rename_session` | Rename this session | naming |
| `/restart` | Begin the program of this session again, as when it does not answer. Its agents go on where they were |  |
| `/resume` | Go on after a pause | agents |
| `/rewind` | Go back to an earlier moment | rewind |
| `/schedule` | See or plan what begins later | schedule |
| `/sessions` | Go on in another session of this machine, in this window |  |
| `/skills` | List or search the skills | skills |
| `/spending` | See what all sessions cost | spending |
| `/stop` | End what runs: one call by its name, all that an agent does, or everything |  |
| `/trend` | See whether the agent gets better | learn |
| `/unsay` | Take back your last message | rewind |
| `/voice` | Talk with it from a phone | voice |
| `/wishes` | See what was asked for | wishes |

## In a shell

`furb` alone opens the window on the session of this folder. `furb <machine>:<folder>` opens it on another machine, by ssh.

| Command | What it does |
|---|---|
| `furb ask` | Ask the session of this folder, and print its answer. What comes by a pipe follows the text |
| `furb say` | Say something in the session of this folder, or give it a command and print what came of it |
| `furb watch` | Print each entry of the session of this folder as it comes, as one line of JSON |
| `furb log` | Print all that the model of an agent read and wrote, or what one of its calls gave |
| `furb stop` | Stop all that goes on in the session of this folder |
| `furb restart` | End the daemon of the session of this folder when it hangs, and let the session go on. Nothing is lost |
| `furb rollback` | Open the session of this folder with the furb that worked before this one, when a new one does not. Nothing is lost |
| `furb config` | Tell each setting with its value and its source, or one of them, or change one |
| `furb run` | Give one task to a session of its own, print its answer and leave nothing running. What comes by a pipe follows the text |
| `furb sessions` | List the sessions of this machine. `furb --in <session> [<command>]` reaches one by its id or its name, from any folder |
| `furb move` | Go on in this folder with a session whose own folder is gone, as after a move to another disk. A new name on the same disk needs no word |

[Drive furb from a script or from another agent](drive.md) shows them at work.
