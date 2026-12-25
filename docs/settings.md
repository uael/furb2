<!-- Made by xtask/check/pages.py from the program. Change the text there, and run it with --write. -->

# Settings and kits

furb works with no setting at all. What you set stands in `~/.config/furb/furb.toml`, and what a project shares in `.furb/furb.toml` of its folder.

You can say it to furb in your own words, open the form with `/config` or F6, run `furb config <key> <value>`, or edit the file. It counts at once, with no restart. `furb config` tells each setting, its value, and the file and the line that gives it.

## For all of furb

| Setting | What it does | At the start |
|---|---|---|
| `cheap` | The models for small work, such as ["haiku/low", "codex/gpt-6-luna"]. Where a model is named, cheap stands for the first of them that answers now, with its effort. By default the one that each provider names | `["haiku", "codex/gpt-6-luna/low"]` |
| `close` | How many minutes the process of a session stays once nothing runs in it, no window looks on, no timer is set and no question waits for you. Nothing is lost: your next word or window begins it again. -1 lets it stay | `10.0` |
| `memory` | How much of the memory of the machine, in percent, one command may hold with all that it started, before furb ends it. A third of that while the machine is critically short | `50.0` |
| `model` | The model that answers in a session, such as "opus" or "opus/high" | `"sonnet"` |
| `order` | The kits that come before the others, such as when two of them answer for one model | `[]` |
| `project` | What you alone want in one project, by its folder, such as [project."~/src/name"]. It stands in your own file alone |  |
| `strong` | The models for hard work, such as ["opus/xhigh"]. Where a model is named, strong stands for the first of them that answers now, with its effort. By default the one that each provider names | `["opus/high", "codex/gpt-6.3-astra/high"]` |
| `trust` | What you said yes to of all that this folder brings, each with its digest. Say yes, all or no | `[]` |

## Kits

A kit is one power of furb: a folder with a little Python in it. You can turn each one off, change it, or put your own in its place: [write a kit](../kits/README.md).

| Kit | What it gives | At the start |
|---|---|---|
| [acp](#acp) | Other agents as models, such as acp/codex or acp/opencode/&lt;its model>: each works in the folder of the session with its own tools, and answers you. | on |
| adopt | Reads how a project was used with Claude Code, Codex, Cursor or another program, and proposes what furb can take over: you see each change before it is written, and take it back when you like. | on |
| [afar](#afar) | The sessions of your other machines stand in the list beside those of this one. Name them in the setting: each is asked by ssh, as `furb <machine>:<folder>` does, and one that sleeps is said to be away. | on |
| [agents](#agents) | Agents beside yours, fresh or a copy of you. | on |
| ansi | What a command wrote keeps the parts that it colored once you open it, in the quiet colors of furb, on dark and on light paper. | on |
| bang | An exclamation mark before a command runs it in the folder at once, as !git status. You see what it wrote, and the agent knows it. | on |
| bindings | In a program that you open, the pointer on a name says its type, what it holds and how it was bound. A press opens its parts, with the way to the line that bound it, and alt+left leads back. | on |
| bookmark | When you come back to the window after a while, a quiet row stands above the first thing that came since you left, and an agent whose words you did not read bears a mark. | on |
| browser | A real browser for your agents: they open a page, read, click and fill it, and look at it. It needs Chrome and Node. | off |
| [choose](#choose) | A choice between options: what each one does, a preview, one or several answers, and room for other words. | on |
| [claude](#claude) | Claude, through the program Claude Code and your subscription, or a key of the API. | on |
| [codex](#codex) | The models of OpenAI, through your subscription of ChatGPT. | on |
| [compact](#compact) | Compacts the context when it grows too long. The agent chooses what stays. | on |
| [copies](#copies) | Copies each session to a second disk or another machine while it works, so that one lost disk loses at most some minutes. | off |
| [demo](#demo) | /demo plays one real piece of work of a model again, in a small project of its own: the agents, the commands and the tests run on your machine, and no account is needed. | on |
| [dictation](#dictation) | Hold the space bar and speak: your words stand in the input as you say them, in the language that you choose. | on |
| discussions | What is said about a line of a file, a file or a call stays there, for all to read and to answer in the window. | on |
| doctor | /doctor finds what does not work here, such as an account, a setting that nobody reads or a full disk, and repairs it by one press. | on |
| emoji | A sign by its name in the input, as :rocket. Type a colon and two letters, and choose. | on |
| excerpts | By /quote the points of the last answer stand in a list. Those that you tick come into your message as quotes, with room below each for your words. | on |
| followups | By alt+enter a message waits until the agent has done its work, and the arrow up takes it back into the input. | on |
| gauge | Shows how full the context of an agent is and what fills it, and opens each part of what it reads in the place of the talk. | on |
| [git](#git) | The changes of the work as a diff that you read and comment on in the window, a commit and a pull request. | on |
| graph | /graph draws the whole session: who began whom, who asks whom, and what runs in each agent, to open, pause or stop there. | on |
| [guard](#guard) | Lets you have a say in what commands do: rules that hold one until you say yes, or refuse it, files that none opens, folders outside of which none writes, and agents that read and run but change no file. | off |
| [headroom](#headroom) | Keeps this computer usable while many sessions work on it: the project that you name goes first, others get what is left over, the heaviest command stands still while memory is short, and the window says which agent and which command fills the processors. | off |
| improve | Shows the loop in which furb repairs its own faults, with each try and what the judge says, and starts or stops it. | off |
| invite | Others come in from their own machines through ssh, each with a key of his own. | on |
| [learn](#learn) | Saves what the work taught before the context is compacted, so that each task makes the next one easier, and makes the slowest step cheaper. | on |
| [mcp](#mcp) | Servers of the Model Context Protocol: each tool of one is a function. | off |
| [memory](#memory) | Gives each agent the instructions of the folders that it works in, from AGENTS.md or CLAUDE.md. | on |
| musings | While a model thinks you read how much it thought and its last words, and a click opens all of it. | on |
| [naming](#naming) | Names a session by what you first ask there, and lets you give it another name. | on |
| occasions | A program that you open says what made the model be asked, and which messages and requests were still open. | on |
| [openai](#openai) | Any model of OpenRouter with your key there, each model that Ollama, LM Studio or llama.cpp has on this machine, and those of each other service that speaks as OpenAI does. Of Groq, Mistral, Gemini and some twenty more a key in the environment is enough. | on |
| [patience](#patience) | Asks an agent that waits long on what runs whether that is right, so that no work stands still in silence. | on |
| plan | By ctrl+t or /plan the agent that you talk to only thinks and answers: no file changes and no command runs until you take it back. | on |
| preferences | Shows every setting on one page, with its value and where it comes from, and changes it in its place. | on |
| projects | The side lists your sessions under their projects, with the branch and the state of each. A right click on a session or an agent renames, groups, pauses or stops it, or keeps it at the top. | on |
| provenance | Says when the name of a model stands for another version than before, and when a model made up a result that never came. | on |
| reader | A press on a link to a text, such as Markdown, code or a log, opens it whole in the window, at the line that the link names. A key opens it in its own program | on |
| rewind | Rewinds an agent to before a message, with the files as they were, or starts a copy from there. | on |
| [rex](#rex) | Panes of Rex, the terminal: ctrl+o opens an agent beside your window, and agents open a server, an editor or a diff that you see and type in. | off |
| roaming | What you began to write in one window of a session stands in your next one within a second, with what you put aside. Nobody else reads it. | on |
| schedule | Begins work at a time, once or again and again: each weekday at 9, every 20 minutes, or in an hour. | on |
| shortcuts | /keys shows what each key does. alt+pageup and alt+pagedown go from message to message, and ctrl+l opens what the last command wrote. | on |
| sight | Images: a screenshot, a photo or a drawing, as you see it. | on |
| [skills](#skills) | Offers your skills to each agent, which loads one when a task needs it. | on |
| [spending](#spending) | What the replies of all sessions cost, today and in the last seven days, who uses up each limit, and a budget at whose end an agent stands still until you say yes. | on |
| starters | The first page of a session offers what stands open in the folder, such as changes with no commit. A click or ↓ puts one into the input, where you change it before you send it. | on |
| store | Brings kits from repositories, updates them and takes them away. | on |
| tailnet | Reach the sessions of this machine from your phone and your other machines, through your own Tailscale network. Nothing of it runs until you turn it on, and no port of this machine opens. | on |
| tasks | A short list of what people asked for. A proof ends each task, and /goal works until a command ends well. | off |
| [team](#team) | Several agents work in one folder at once: each part has an expert, heavy commands take turns, and what was slow is told. | off |
| [theme](#theme) | /theme shows sets of colors, each on the page as you move through them. Every one is for dark and light terminals, and a kit or your furb.toml can add more. | on |
| transcript | /export copies all that was said in a view as Markdown, with who said what and each program. | on |
| upstream | The list of your projects also has your repositories on GitHub. Enter fetches one into the folder that its row names, and you go on in a new session there. It needs the program gh, signed in. | on |
| visuals | An answer can hold a chart, a table that you sort by a press on its head, and buttons. What you press goes to the agent as your answer | on |
| [voice](#voice) | Talk with a session from your phone: a page in your Tailscale network hears you, and one voice answers while the work goes on. | off |
| [web](#web) | The web: a search, and a page, a PDF or what is said in a video as Markdown. It needs no key. | on |
| [wishes](#wishes) | A list of what is wanted, in the words of whoever wants it, which ends each wish only by a proof. | on |

### acp

| Setting | What it does | At the start |
|---|---|---|
| `kits.acp.agents` | More agents than claude, codex, copilot, cursor, gemini, goose, kimi, opencode and qwen, or another command for one of them. Each is a program that speaks the Agent Client Protocol | `[]` |
| `kits.acp.permit` | Whether such an agent gets what it asks leave for. An agent of furb runs its commands without asking too | `true` |
| `kits.acp.quiet` | After how much silence of the agent you are told | `60` |
| `kits.acp.stall` | After how much silence of the agent it is ended, and asked again. A long command of its own can be silent | `3600` |

### afar

| Setting | What it does | At the start |
|---|---|---|
| `kits.afar.machines` | The machines whose sessions stand in your list too, each by the name that ssh knows, such as ["mini"]. Your key opens them with no question, and furb ran there once | `[]` |

### agents

| Setting | What it does | At the start |
|---|---|---|
| `kits.agents.clean` | After how many days without use an agent that rests ends, and what an agent that ended left on the disk goes: its scratch folder, the output of its commands and the spare copies of its log. Its log stays, so its words can still be read. -1 keeps all | `7` |
| `kits.agents.deep` | How many agents may stand one below the other, each begun by the one above it, so that a chain in which each begins the next one ends. What a person begins stands at the top. 0 sets no bound | `5` |
| `kits.agents.first_programs` | Programs that the main agent of a new session runs as its own first replies, before anybody speaks to it, such as a def that it should have or a command whose output it should know | `[]` |
| `kits.agents.most` | How many agents that one agent began for its own work may owe it an answer at once. One more is refused, and consult() waits for a place. What a person begins does not count. 0 sets no bound | `6` |
| `kits.agents.rest` | How many minutes after its last answer an agent that another agent began goes to rest: it leaves the list and the memory of this computer. Nothing of it is lost, and a word, an ask or a copy finds it as it was. The first agent of a session, one that a person began or talks with, and an expert stay. -1 lets each stay | `0` |
| `kits.agents.scratch` | How many GB the scratch folder of an agent may hold. The agent reads once a day that it holds more, and a day later what nobody touched since goes, the oldest first, until it holds less. -1 sets no bound | `2` |

### choose

| Setting | What it does | At the start |
|---|---|---|
| `kits.choose.lead` | An answer that weighs 70 or more is taken at once, with no question to you, when it leads the next one by so many points. You see that it was taken, and /decisions takes another way. What only you may allow is asked all the same. 0 asks you each time | `20` |

### claude

| Setting | What it does | At the start |
|---|---|---|
| `kits.claude.accounts` | Your accounts of Claude. With none, the login of Claude Code serves. Each has a name, and a token, a folder or a key. A key in ANTHROPIC_API_KEY serves by itself where nobody is signed in to Claude. For the work below one folder alone, write another list into your furb.toml under [project."~/work".kits.claude], such as accounts = [{ name = "team", token = { file = "~/team.token" } }] | `[]` |
| `kits.claude.command` | The program Claude Code, with words that go before its flags | `["claude"]` |
| `kits.claude.credits` | Whether Claude may go on with credits that you pay, once the limit of an account is reached | `false` |
| `kits.claude.fallback` | The model that goes on while every account of Claude is at its limit, such as openrouter/deepseek/deepseek-v4.1-flash. It can have a fallback of its own, in the settings of its provider, so several stand in a row. The first of them that is open again comes back by itself. With none, the work waits for the reset |  |
| `kits.claude.keep` | How many times an agent at rest reads its past once more, so that Claude keeps it 4 minutes longer each time. That costs a twentieth of the input, and to write the past again after a rest 25 times as much. With 0 never. Beside a reply that takes longer than those 5 minutes it is read as often as that needs | `2` |
| `kits.claude.order` | Which account answers: with list always the first of the list that is free, so a new list moves an open conversation too. With reset the one whose rest is lost first, as its week or a free reset ends, and a conversation stays with the account that has it in its cache | `"reset"` |
| `kits.claude.quiet` | After how much silence of Claude you are told | `30` |
| `kits.claude.refused` | The model that gives a reply in place of one that a safety check of Claude stopped, such as codex/gpt-6.3-astra. The same words would be stopped again, so it gives this one, and then the model before goes on. With none you are asked what now |  |
| `kits.claude.stall` | After how much silence of Claude it is asked again | `600` |
| `kits.claude.thoughts` | Whether you read a summary of each thought. Each reply then begins about a second later. Haiku gives it while it thinks, and Opus and Sonnet only once the thought has ended. How long a thought is by now shows without it | `false` |

### codex

| Setting | What it does | At the start |
|---|---|---|
| `kits.codex.fallback` | The model that goes on while ChatGPT is at its limit, such as openrouter/deepseek/deepseek-v4.1-flash. It can have a fallback of its own, in the settings of its provider, so several stand in a row. The first of them that is open again comes back by itself. With none, the work waits for the reset |  |
| `kits.codex.login` | The file of your sign-in, which /codex_login makes. ~/.codex/auth.json takes that of the program codex | `{ file = "~/.config/furb/auth/codex.json" }` |
| `kits.codex.quiet` | After how much silence of the model you are told | `30` |
| `kits.codex.stall` | After how much silence of the model it is asked again | `600` |

### compact

| Setting | What it does | At the start |
|---|---|---|
| `kits.compact.keep` | How many tokens may stay after a compaction, with the instructions that each request begins with. When skills and agent files alone pass it, 20,000 more of the work may stay word for word, as far as start allows | `50000` |
| `kits.compact.limit` | At how many tokens the context is compacted, or at 0.6 of what the model can read when that is less | `250000` |
| `kits.compact.limits` | The same for some models alone, such as { name = "opus*", limit = 300000 }. The longest name that fits the model counts, and for each other model the number above | `[]` |
| `kits.compact.rest` | From how many tokens on the context of an agent at rest is compacted before its cache ends, since its next request would write all of it again | `150000` |
| `kits.compact.start` | How many tokens the first request after a compaction may hold, or 0.6 of those before compaction when that is less. When it would hold more, less of the work stays, and then the heaviest skills are turned off. An agent whose skills and agent files pass it while it works is told | `90000` |

### copies

| Setting | What it does | At the start |
|---|---|---|
| `kits.copies.minutes` | While an agent works its log is copied so often, whole each time, and once more after it came to rest. At rest nothing is copied | `10` |
| `kits.copies.to` | A folder on another disk, such as /Volumes/Disk/furb, or one on another machine that ssh reaches with no question, such as home:furb. It must be there already. With none nothing is copied |  |

### demo

| Setting | What it does | At the start |
|---|---|---|
| `kits.demo.runs` | Set by /demo in the session that it begins, and nowhere else | `[]` |

### dictation

| Setting | What it does | At the start |
|---|---|---|
| `kits.dictation.final` | The model of OpenRouter that writes the exact words | `"elevenlabs/scribe-v2"` |
| `kits.dictation.language` | The language that your words are written in, whichever you speak. Empty keeps the one that you speak | `"English"` |
| `kits.dictation.live` | The fast one that guesses while you speak. Empty shows no words before the release | `"microsoft/mai-transcribe-2.5"` |
| `kits.dictation.local` | Hear you on this Mac alone, with no key and no network: Whisper writes the words and macOS translates them. The first time it builds its program and gets 632 MB. It keeps hesitations, which the models of OpenRouter take out | `false` |
| `kits.dictation.microphone` | A WAV file of 16 kHz that plays in place of the microphone, for a check |  |
| `kits.dictation.translator` | The model that writes the words in your language, as you would have typed them. Empty leaves them as spoken | `"google/gemini-3.5-flash-lite"` |
| `kits.dictation.words` | Your own words, each with what is heard in its place, such as ["kubectl: cubectl, cube cuttle", "furb: firm"] | `[]` |

### git

| Setting | What it does | At the start |
|---|---|---|
| `kits.git.issues` | How many issues of a repository have an agent at once, after /issues yes | `3` |

### guard

| Setting | What it does | At the start |
|---|---|---|
| `kits.guard.keeps` | What no agent opens or changes, by a look, a write or a command, such as [".env*", "~/.ssh"]. With ~ or / in front it is that one place, else a name in every folder, and * is any text. What you hand over by @ is read. For commands macOS holds it, and elsewhere none runs then | `[]` |
| `kits.guard.others` | What happens to a command that no rule means | `"run"` |
| `kits.guard.rules` | The first rule whose words stand in a command says what happens. It stops a mistake, and no program that hides what it does: writes does that | see `furb config` |
| `kits.guard.writes` | Folders in which commands may write, beside that of the work, its repository and the temporary ones, such as ["~/.cargo"], or ["."] for no more than these. macOS then holds each command to it. With none, a command writes where you can | `[]` |

### headroom

| Setting | What it does | At the start |
|---|---|---|
| `kits.headroom.first` | Folders whose commands go before those of all others on this machine, the first one before the next, such as ["~/src/shop"]. While the processor is full the others get the slow cores, and while memory is short they stand still first. With none, all are alike | `[]` |
| `kits.headroom.reserve` | The share of the memory in percent that commands leave free for what you do yourself | `25` |

### learn

| Setting | What it does | At the start |
|---|---|---|
| `kits.learn.minutes` | After how many minutes of work with no compaction an agent is asked to make its slowest step cheaper. Each compaction asks it too. With 0 it is never asked. An agent at rest is not asked | `60` |
| `kits.learn.skill` | The skill that says how lessons are written, if you have one of that name. It is on for this question alone | `"learn"` |

### mcp

| Setting | What it does | At the start |
|---|---|---|
| `kits.mcp.off` | The names of servers that no agent uses here, wherever they are named. /mcp turns one off and on | `[]` |
| `kits.mcp.servers` | Your servers. Those of .mcp.json in the project, of Claude Code, of Codex and of their plugins come after them, and need no line here | `[]` |

### memory

| Setting | What it does | At the start |
|---|---|---|
| `kits.memory.also` | More files with instructions, such as those that a project holds for another program, each by its path from the folder of the project, as ".cursorrules" or ".github/copilot-instructions.md" | `[]` |
| `kits.memory.without` | Instructions that no agent reads, such as those for another program, each by its path or the end of it, as "CLAUDE.local.md" | `[]` |

### naming

| Setting | What it does | At the start |
|---|---|---|
| `kits.naming.model` | The model that reads your first words and names the session once. `cheap` is the first of your models for simple tasks that answers | `"cheap"` |

### openai

| Setting | What it does | At the start |
|---|---|---|
| `kits.openai.at_once` | How many requests each server of models on this machine takes at once, for all sessions together, so that a reply stays fast. The others wait their turn, the first come first. 0 leaves it to the server | `0` |
| `kits.openai.fallback` | The model that goes on while a service is at its limit, such as local/qwen3:8b. It can have a fallback of its own, in the settings of its provider, so several stand in a row. The first of them that is open again comes back by itself. With none, the work waits for the reset |  |
| `kits.openai.hosts` | The hosts of OpenRouter that may run a model, first choice first, such as ["deepinfra/fp8"]. With none, OpenRouter chooses | `[]` |
| `kits.openai.local` | The ports of this machine at which a server of models is looked for: that of Ollama, that of LM Studio and the two of llama.cpp. A model that is found there is named local/ and its name, such as local/qwen3:8b. An empty list looks nowhere | `[11434, 1234, 8080, 9931]` |
| `kits.openai.quiet` | After how much silence of the model you are told | `30` |
| `kits.openai.services` | Services that speak as OpenAI does. A model of one is named by its name first, such as desk/qwen3. One with the name of a service that furb knows, such as groq, goes before that, with its key where you say. One named openrouter says where your key of OpenRouter stands, which is else the variable OPENROUTER_API_KEY. /openrouter_login signs you in there and writes it | `[]` |
| `kits.openai.stall` | After how much silence of the model it is asked again | `600` |

### patience

| Setting | What it does | At the start |
|---|---|---|
| `kits.patience.look` | After how many minutes an agent reads what a command that it waits for wrote so far, once for each command, so that it works on meanwhile. 0 never tells | `1` |
| `kits.patience.minutes` | After how many minutes of waiting an agent is asked. Each answer that brings nothing new doubles it, up to eight times | `15` |

### rex

| Setting | What it does | At the start |
|---|---|---|
| `kits.rex.agents` | The agents whose pane opens by itself beside your window once they live, such as ["window", "kits"]. One that you close stays closed: ctrl+o in its view, or /beside with its name, opens it again | `[]` |

### skills

| Setting | What it does | At the start |
|---|---|---|
| `kits.skills.without` | Skills that no agent is offered, each by its name. * stands for any part of a name, as in "old-*". A project can have its own list | `[]` |

### spending

| Setting | What it does | At the start |
|---|---|---|
| `kits.spending.budget_tokens` | How many tokens that came from no cache each agent may spend before a person is asked, or 0 for no bound | `0` |
| `kits.spending.budget_usd` | How many dollars each agent may spend at list price before a person is asked, or 0 for no bound | `0` |

### team

| Setting | What it does | At the start |
|---|---|---|
| `kits.team.elsewhere` | A program that runs a heavy command on another machine, with the command as its last word, before it waits for a place here. Its exit code 69 means that nothing ran there, so it runs here, and 75 that the link broke on the way. {seconds} stands for the time limit, for a program that counts it from the end of a wait there. It names your machine, so it belongs into your own file |  |
| `kits.team.elsewhere_for` | A regular expression for the heavy commands that may run there. Leave out what lands or commits, needs a sign-in or a model, looks at this machine, or builds what is then used here |  |
| `kits.team.experts` | Who is the expert of which part, such as { name = "store", owns = ["src/store"], skills = ["sqlite"] }. An expert begins the first time that somebody needs him, and lives on | `[]` |
| `kits.team.heavy` | A regular expression for the commands that load the machine, such as "^cargo (build\|test)". One of them waits for a place, and its time limit counts from its start |  |
| `kits.team.land` | The command that brings a change to where all use it. The title and the paths follow it, such as "cargo xtask land". With none a change is committed, by its paths alone |  |
| `kits.team.next` | The command that lists what is open in a part, the most wanted first, one line for each. {part} stands for each path of an expert. One who rested five minutes with nothing left runs it and takes the next work himself. With none he waits to be asked |  |
| `kits.team.places` | How many of those run at once, for all agents of this repository. While a quarter of the processor is free, twice as many, but 1 stays one at a time | `4` |

### theme

| Setting | What it does | At the start |
|---|---|---|
| `kits.theme.colors` | The theme of each window: furb, catppuccin, gruvbox, nord, rose-pine, tokyo-night, two-hues, mono, or one that a kit or you add. /theme shows them on the page before you choose. Each follows the paper of your terminal, dark or light, and is made to be read there. two-hues keeps blue and orange apart from each other for eyes that mix up red and green | `"furb"` |
| `kits.theme.motion` | Whether words of work glow and signs of work turn. With still nothing moves by itself, and the words and the seconds say what works. | `"full"` |
| `kits.theme.own` | Colors of yours, laid over each set and seen as you save, such as ["accent=#ff8800", "you=#9ab8f0/#2c5fb3"], where the second one is for light paper. The names are ink, accent, you, good, bad, warn, keyword, string, number, call, rose and link | `[]` |
| `kits.theme.themes` | Themes that you add to the list of /theme, such as { name = "Dawn", colors = ["accent=#ff8800/#b04a00"] }. A color that you leave out comes from the others or from furb | `[]` |

### voice

| Setting | What it does | At the start |
|---|---|---|
| `kits.voice.hearing` | The model of OpenRouter that writes down what you say. Its key is that of openrouter in kits.openai.services, else the variable OPENROUTER_API_KEY | `"elevenlabs/scribe-v2"` |
| `kits.voice.model` | The model that answers you. What counts is how soon its first sentence is there: it hands each longer work to the main agent | `"opus/low"` |
| `kits.voice.port` | The port of the page, on this machine and in your Tailscale network | `7790` |
| `kits.voice.url` | Another address than that of OpenRouter for the two models of speech, such as that of a stand-in |  |

### web

| Setting | What it does | At the start |
|---|---|---|
| `kits.web.reader` | Whether the servers of the search, search.parallel.ai and then mcp.exa.ai, are asked for a public page that its site shows to no program, that is a PDF or a video, or that a browser must draw. They are told the address, never one of your network or one that holds a key | `true` |

### wishes

| Setting | What it does | At the start |
|---|---|---|
| `kits.wishes.push` | Whether an agent that comes to rest goes on by itself with what is still open, once for each state of the list | `true` |
| `kits.wishes.tries` | Whether a fresh model reads each wish and tells who works on it what you will do with it first, so that it is tried on the real thing before you do. It costs one short question for each wish | `true` |
| `kits.wishes.uses` | A command that prints the commit that you use, such as `git -C /srv/site rev-parse HEAD`. What is done then says whether you have it by now |  |
