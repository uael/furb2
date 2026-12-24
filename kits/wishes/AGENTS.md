# The kit wishes: what a person wants

Nobody should have to ask twice. The kit `wishes`
keeps each thing that a person asked for, in his words, until a proof ends it. The core knows nothing of it.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the list stands | A file of the folder, `.furb/wishes/list.toml`, which git ignores | 85. The sandbox of one agent (70): it goes with its session, and no other agent or window reads it |
| Two write at once | Each write names the text that it was made from, and is made again on a newer one | 88. A lock (40): an undone step or a copy holds it for ever |
| What may stand there | Only words that a person said, which the kit finds in what the agent read. A person is free | 90. What the agent makes of them (35): his meaning goes with his words |
| What he said elsewhere, as by voice | `wish(words, source="notes.txt")` takes words that stand in that file, and the list keeps its name | 84. Only what he said in this session (55): he would have to say the rest again |
| What ends a wish | A command with exit 0, kept with what it printed, or the word of who wished it | 92. The word of the agent (10): this is what made him repeat |
| What takes it back | His words, or his own `/drop` | 90. A reason of the agent (20) |
| A message that an agent passed over | It is told once, with the next turn that something else asks for | 88. A reply of its own when the agent comes to rest (30): 1.3 s and its tokens after each plain answer. A second model that sorts each message (25): it costs a reply each time |
| An agent that rests with open wishes | It is asked once for each state of the list, and `kits.wishes.push` turns that off | 82. Until all are done (30): a wish that waits on a person costs replies without end |
| `goal(command)`, which goes on until it holds | An open wish with `until`: the command runs once after each turn that ends in rest, wakes the agent with why it fails, and exit 0 alone ends it, over a restart too. It is the one exception to the row above, since a person ordered it | 90. A small model that reads the talk and says whether it is met, as `/goal` of others (45): it believes an agent that says so, and costs a request each round. A kit of its own (40): a second list of what is open |
| A goal that does not move | After five rounds whose output differs in numbers alone a person is asked, and the engine asks him when the agent did nothing new | 84. A bound on rounds or time (50): it stops work that goes well, as in a night |
| How far a goal is | Below its wish in `/wishes`: its rounds, when the last one was, what its command wrote last, and what its agent waits for when it stands still. The agent tells it as one open call with the state `goal`, new at each round | 86. A line in the talk for each round (30): it repeats what the talk shows. A row of the file (40): each round writes the list, and every agent reads it again |
| What is no goal | A command that ends well already or cannot run is refused, and `prove()` of the agent takes no other command | 90. Take it (15): the first is done before anything was done, and the second never |
| A stop while a goal is open | It rests until somebody speaks, and `/drop wish3` ends it | 85. The stop ends the goal (50): who stops one wrong step would have to say the goal again |
| A new session in the folder | It is told what is open, what holds always and that more was done, and waits for a word | 80. It goes on by itself (40): opening a window would spend |
| Worktrees | All of a repository have the list of its main folder, and each agent goes on with what was asked in its own | 86. A list for each worktree (45): what he asked in one is unknown in the next |
| What holds in all his projects | `rule1` in `$FURB_HOME/wishes/rules.toml`, only when he says that it holds everywhere | 84. Each rule everywhere (30): a rule of one project binds another |
| All that he said of one thing | Each message is a file in `.furb/wishes/said`, and `messages("wish3")` gives them whole, also from sessions that are gone | 88. The words on the list alone (50): what stood around them is lost |
| Who proves a wish that he did not hear | An agent, once it read `messages()` of it | 82. Any agent at once (40): it proves the few words that it knows |
| Who is a person | A name with `@`, but for `@furb`, which is furb itself | 95. Each name with `@` (0): a notice of furb became a wish |
| How he hears that one ended | One line in the talk at that moment, in his words, with what he can try now, who did it and when. What ended while he was away or while the window was closed stands together, once, as he comes back, above what still runs. It asks no model | 88. Only a mark at his old message (30): it stands far above what he reads, and he asked whether ends are told at all. A message of the agent (45): it costs a reply, comes twice or never, and says what the agent believes. A notice that goes (35): who was away misses it |
| What he can try | The third word of `prove()`, one sentence. An agent that leaves it out is refused, a person is not | 84. As it likes (60): the line then says that something ended, and he has to ask what. Made from the command (20): `test -f a.txt` says nothing to him |
| New or seen | `●` in the ink of text, and `✓` in `dim` once it stood for 2 s in a window that has the focus. The place is kept, so a restart tells nothing again | 86. `✓` at once (70): what is new looks as what is old |
| Several at once | What is open again first, then the newest, four with their words and then `9 more`, which opens the list | 84. All of them (40): they push away what runs. A number alone (25): he asked what ended, and not how many |
| What he ended or dropped himself | His `/prove` tells nothing. What he takes back has one quiet row | 85. A line as for each other (45): he said it a moment ago |
| Who is told | The page of who did it, and that of the first agent | 84. The first agent alone (60): he looks at the page of who works |
| The limit of a proof | 120 s first, since who waits for a place goes first with that, and once more with 600 s only when that limit ended it | 86. 600 s at once (50): each proof waits behind each short command. 120 s alone (0): a long proof is failed for its length |
| What the window shows beside that | In the head of his message how much of it is done, dropped or a rule. In the foot their number, which opens the list. A name such as `wish3` only on the chosen row of `/wishes` | 88. A line over the input with the words of one (20): it stood between the talk and his own words all day, and a person called it ugly. All of it at each place (20): one request stood there four times |
| Who has an open wish | Each agent whose open ask names it, or holds his words for it: the kit writes these agents beside it as `with` and takes them away at their answer. Else who put it on the list | 88. A holder that an agent writes by hand (40): it is forgotten when work is handed on, and stays when the work has ended. An expert for each file (20): a wish seldom names one |
| An answer with no proof | The wish is that of who gave it away again, and he is told | 86. It counts as done (0): what was only passed on was lost this way. It stays with who answered (35): his ask is over, so he rests |
| Work that begins later | `assign_wish(id, to, after)`, with an agent who lives and an event. `later` is refused | 82. A date (40): work starts when other work has landed, and nobody knows the hour |
| A wish that nobody works on | The first agent is told once for each reason: who had it rests, or ended. It looks at most each ten minutes, and never before somebody spoke in the session | 84. Each agent is told (25): all of them pay, and two take it. Only the window shows it (45): he then has to push the work |
| Two agents hear nearly the same | The second one is refused, with the line that stands there, and says `of="wish3"` or `of="new"`. Words are near when three quarters of them stand in the same order | 80. Both stand there (30): one is done and the other stays open. The kit joins them itself (35): two wishes can differ by one word |
| One wish with three points | Three wishes, each with its holder and its proof | 85. Parts below a wish (50): a second form for the same thing, and the wish is done when nobody can say of which part |
| Its name | `wishes`, with `wish`, `prove`, `drop` and `reopen` | 80. `tasks` (45): asyncio has that word, and a task is what an agent makes of a wish |

- `prove()` with no name runs each kept proof again, and a wish whose proof fails is open again.
- The exit code is read from the `Out`, never from a refusal: `bash()` raises nothing for a search that finds nothing or a pipe that was cut, and `test -f a.txt` once proved a file that was not there.
- A wish that is over is told with each text that was added to it, cut to its first words. Without them a new session left out half of what he had asked.
- A file that a person broke by hand is never written over, and the agent and the window say what is wrong in it.
- A part `hides` of the window says which acts are housekeeping of a kit, so its own files are no work that a person must look at.
- How to do the task that comes with it, such as `Do it alone.`, is no rule. With `such as how to work` alone in what an agent reads, opus at high made one of it that held always in 2 of 4 runs of one real message, and in none of 10 with the words that stand there now. The same words behind a small task showed nothing: 0 of 6.
- `xtask/check/ready.py sonnet wishes` shows it on a real model, and `xtask/check/window.py wishes` in the window through a lost session.
