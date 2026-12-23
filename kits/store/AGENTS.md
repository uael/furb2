# The kit store: kits from elsewhere

A number behind a way is its weight, and the skill `design` says how one is taken back.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| A kit of a stranger | `/install owner/repo` clones its repository into the home of furb, links its folder into `kits/` and turns it on in the open session | 90. A copy of the folder (55): nobody can say which commit runs, or what you changed in it. A registry (30): one more service, for what git does |
| Its version | The commit of the clone runs until `/upgrade`, and a version that you named stays | 92. The newest at each start (15): code that nobody asked for runs with your rights |
| Your change in a clone | `/upgrade` leaves it alone and says so, and `/uninstall` keeps the clone | 95. Throw it away (0) |
| The name of a kit that comes with furb | The installed one takes its place, and `/install` says so | 82. Refuse it (50): a stranger could then not replace what is built in |
| Trust | `/install` says that the program of the kit runs with your rights. A sandbox for it waits, as the skill `design` says of what stays out | 75 |

## What an agent makes for its session

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| A def for itself | It is bound, and `remember(land)` keeps its signature and its use in what the agent reads | 90 |
| The same for others | `make_kit("tools", [land])` writes a kit into `.furb/kits/tools` of the folder of this session, where furb looks first, off by default and turned on by the settings of this session alone. So it has all that a kit has: verbs, commands, hooks, settings, and with `window=` a part of the window | 90. In `.furb/kits` of the project (40): two sessions there wrote over the kit of each other. Defs in a store of the session (55): a second mechanism beside kits, and none for the window |
| What a shared def is | One text, which each agent runs in a module of its own. A new text reaches each of them, and who read what its verbs take reads what changed | 92. One object (0): each agent is a sandbox of its own |
| For some agents | `to=["judge"]`: it stays off, and each of these loads it | 88 |
| Its end | `on=False` turns it off and leaves the text in the folder | 85. It deletes the text (40): nothing else holds it |
