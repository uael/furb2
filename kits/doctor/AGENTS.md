# The kit doctor: what does not work here

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| The form | The list of ctrl+p with one group, each fault as a row: what, the command of its repair, why. enter repairs, tab is the second way, and the list stays | 90. A page of its own with buttons (55): other keys for the same acts. A report as text (25): it repairs nothing |
| Who knows what can be wrong | The doctor asks what each session has: the models, the settings, the texts of kits, the machine. A kit adds its own by `@wrap("checks")`: `{"name", "why", "says", "run"}` for a fault, where `run` is the command, or `does` a function, and `{"name"}` for what works | 92. The doctor asks each kit that it knows (20): it would name them all |
| A setting that furb does not know | It becomes a comment, by `mend_setting`, which parses the file before and after and refuses when anything else would change | 88. Take it out (60): his value is lost. Rename it (45): nobody knows to what, but for a word that is near |
| A setting with a wrong value | `/config KEY default` | 85 |
| A kit that does not run | enter turns it off, tab writes the ask to repair it into his message | 80. An agent at once (55): it costs, and he did not see what it will do |
| A provider that he does not use | No fault. A model counts once an agent asks it or he set it | 88. Each one that is not signed in (15): a red list for who has one account |
| No model is asked | Each check is code, since a person comes here when no model answers | 95 |

- `look.py` runs on the machine of the session. On macOS `git` without its tools opens a window of Apple when it is called, so `xcode-select -p` is asked first.
- What an agent refused of a kit is known from `untaken` in the log. The same text is told once, so the time of the file says whether it changed since.
- To see its states: `eye.py words NAME a.py` keeps a window open, which reads the settings and the kits below `/tmp/furb-eyes/NAME` again as you change them, so a wrong setting, a model that no kit has or a broken kit stands there in seconds. An open list goes on with the older `window.py`: press esc before you look at a change of it.
- A kit that breaks at a reload is blamed on each kit that changed at the same moment. The last `File "NAME"` of the trace names the one whose fault it is.
