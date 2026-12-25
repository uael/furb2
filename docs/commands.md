<!-- Made by xtask/check/pages.py from the program. Change the text there, and run it with --write. -->

# Commands

## In the window

Type `/` and a few letters, or press Ctrl+P and search. An agent can do each of these too.

| Command | What it does | Kit |
|---|---|---|
| `/add_provider` | Add a provider of models. By its name at models.dev | openai |
| `/agents` | See the agents and their work. Who works, who waits and for what, with the model of each | agents |
| `/away` | Work and ask me nothing. The best answer is taken for you and kept on a list for your return | choose |
| `/bring_back` | Open a session in a pane. By its name, its id or how that begins | rex |
| `/btw` | Ask something aside. A copy of the agent answers, and the work goes on | agents |
| `/budget` | Set a budget. How much may be spent from now on, in dollars or in tokens | spending |
| `/changes` | Review the changes. What the folder has that no commit has yet. What you write at a line goes to the agent | git |
| `/claude_accounts` | See or switch the Claude accounts. What each has left and when it opens again. A name puts that one first | claude |
| `/claude_login` | Sign in to Claude. On a page of your browser. A new name adds an account | claude |
| `/clear` | Begin anew. `/clear back` brings the past again, `/clear stop` also ends what runs |  |
| `/close_pane` | Close this pane of Rex. The session goes on, and so does all that runs in it | rex |
| `/codex_login` | Sign in to ChatGPT | codex |
| `/compact` | Compact the context. The agent chooses what stays of its past, and the rest goes | compact |
| `/config` | Show every setting and change it in its place, or change one: /config key value | theme |
| `/context` | See what fills the context. f4 does the same | compact |
| `/copies` | See where sessions are copied | copies |
| `/copy` | Copy the last thing that an agent said. A drag of the mouse copies any part, and /copy again takes what was copied last |  |
| `/cost` | See the tokens that were used. What each agent used on each model | agents |
| `/decisions` | Look at what was decided, and take another way | choose |
| `/demo` | Watch one real piece of work, with each step in plain words and no account needed | starters |
| `/dictate` | Dictate, and choose how: with no word it opens the settings | dictation |
| `/discussions` | See what is said at lines. What is still open at a line, a file or a command | discussions |
| `/doctor` | See what does not work here, and repair it by one press | starters |
| `/find` | Find a text in this session, back in time. ctrl+f does the same |  |
| `/goal` | Work until a command ends well. Each time the agent comes to rest the command runs, until it succeeds | wishes |
| `/graph` | See all agents as one graph: who began whom, who asks whom, and what runs in each | agents |
| `/group` | Put the session or the agent that you look at into a group by its name. With no name it leaves its group | projects |
| `/help` | See what you can do here, with its key, and find the rest by a few letters |  |
| `/history` | Search what you sent, in all sessions of this project, and put it into the input again. ctrl+r does the same | projects |
| `/image` | Put an image into the message: that of the clipboard, or the file at a path on this machine | sight |
| `/import` | Bring a project from Claude Code, Codex, Cursor or another program. Each change is shown before it is written, and undo takes them back. session goes on with one of Claude Code | starters |
| `/improve_work` | Improve how the work is done. An agent finds why things take many tries, changes what causes it, and goes on by itself each day | learn |
| `/install` | Add a kit from a repository. By owner/repo or any address of git, and it is on at once | store |
| `/invite` | Invite a guest. By his name on GitHub or his public key through ssh, or by his login at Tailscale | invite |
| `/issues` | Take work from the issues. Each one that is yours or that you marked with 👍 gets an agent on a branch of its own | git |
| `/keys` | Show what each key does, find one by its words, and press it | shortcuts |
| `/kits` | See what furb can do here, each power as a kit, turn it on or off, and add those of others | store |
| `/later` | Put a question off. It stays open, and you are not asked again until you take it up | choose |
| `/login` | Sign in to a provider of models, or see where you are signed in |  |
| `/machines` | Choose another machine, on which a new session begins, or go back to this one | projects |
| `/mcp` | List MCP servers and sign in. What each server gives the agent, and a page to sign in where one asks for it | mcp |
| `/members` | Say who takes part, who is here, since when each other one is gone, and what each may do | invite |
| `/models` | List the models. Those that can answer now, with the efforts of each | agents |
| `/openrouter_login` | Sign in to OpenRouter. On a page of your browser, for the models of all makers | openai |
| `/pause` | Pause the agent. It and those that it began ask no model until /resume or your next word | agents |
| `/pin` | Keep the session or the agent that you look at at the top of its list. /pin no lets it go from there | projects |
| `/plan` | Think first and change nothing. The agent only thinks and answers until /plan no | plan |
| `/publish` | Give a kit to others. It becomes a repository at GitHub, after a look for keys and private paths | store |
| `/queue` | Leave a message for later. The agent gets it once nothing runs any more | shortcuts |
| `/quote` | Quote points of the last answer, in your message with room for your words below each | shortcuts |
| `/read_only` | Let the agent change no file. It only reads and looks until /read_only no | guard |
| `/recap` | See what happened since a moment. What was done, what is in work and what waits for you | agents |
| `/refresh` | Refresh this window, with your message and your place as they are. f7 does the same |  |
| `/rename` | Rename an agent. It stays the same agent, with its past and its work | agents |
| `/rename_session` | Rename this session. Its older name still finds it | projects |
| `/repair_furb` | See how furb repairs itself | improve |
| `/restart` | Restart this session, as when it does not answer. Its agents go on where they were |  |
| `/resume` | Go on after a pause. The paused agent works again, and so do those that it began | agents |
| `/rewind` | Go back to an earlier moment | rewind |
| `/schedule` | See or plan what begins later. The agent wakes at that time, once or again and again | schedule |
| `/sessions` | Go on in another session of this machine, in this window | projects |
| `/skills` | List or search the skills. Which are on, or all that is said of those that a word finds | skills |
| `/spending` | See what all sessions cost. Today or in the last days, at list price | spending |
| `/stop` | End what runs: one call by its name, all that an agent does, or everything |  |
| `/tailnet` | Open sessions from other devices. A phone or another machine comes through Tailscale. on signs this machine in, end refuses one device | tailnet |
| `/task` | Put a task on the list | tasks |
| `/tasks` | See the tasks. What waits for you, what is open and what is done | tasks |
| `/theme` | Choose the colors of the window. Each set shows on the page as you move to it, enter keeps it and esc goes back | theme |
| `/trend` | See whether the work gets better. Rounds until a thing is taken, how often it came back, repairs, and what each commit cost the agent | learn |
| `/unsay` | Take back your last message. As long as no reply has begun on it, nobody reads it | rewind |
| `/voice` | Talk with it from a phone. The camera of the phone opens the page by a code | voice |
| `/wishes` | See what was asked for. What is open, who has it, and what holds always | wishes |

## In a shell

`furb` alone opens the window on the session of this folder. `furb <machine>:<folder>` opens it on another machine, by ssh.

| Command | What it does |
|---|---|
| `furb ask` | Ask the session of this folder, and print its answer. What comes by a pipe follows the text |
| `furb say` | Say something in the session of this folder, or give it a command and print what came of it. With no words here it takes those of a pipe |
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
