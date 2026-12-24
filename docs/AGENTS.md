# docs: what a person can do with furb, and where it goes

The expert `stories` owns this folder. Load the skill `stories` before you change it. `stories.toml` is the one list of what is wanted, and `python3 check/stories.py` shows it with its state. Its head says the rest.

| You | Do |
|---|---|
| hear a person say what he wants or what is wrong, whoever you are | begin when it is yours. Then `ask(None, "<what it means, in one or two sentences>", "stories")`, unless a line says it already |
| look for work in your part | `python3 check/stories.py --open kits/claude`. The first line is the most wanted. Take those that need the same files together |
| have shown a line | give it its run in `stories.toml`, and tell `stories`. A flow of the window is a file of `check/flows/` |
| cannot make a line hold | say why and what can hold in its place, to `stories` |
| are asked where it stands | `python3 check/stories.py`, never from memory |

- The criteria in the root `AGENTS.md` judge the whole and only the owner moves them. A line names one as its run and does not say it again.
- How a part is made or judged stands in its skill or its `AGENTS.md`. How to work stands in `team` and `coordinate`. None of that is a story.
- Nothing here says who said it. What is true of one person or one machine stands in `AGENTS.local.md` beside this file, which git ignores.
- People who use furb have its window, `furb --help` and, once the repository opens, one `README.md`. A page more is written when somebody was stuck and the product itself could not have told him.

## Play it as a person works

- **With his settings and a real model**: clone the repository into `$FURB_EYES/NAME/room`, take its remote away, and copy the `furb.toml` of his session to `$FURB_EYES/NAME/home`. Then `check/eye.py up NAME 200x57`, and each `check/eye.py NAME STEP...` is one act of his. It asks his accounts, so one such session at a time.
- **On a long session with many agents**: `check/eye.py bed NAME SESSION ROOM` holds a real one still, to look at and to press on. It reads its whole log first, so wait for `more is on its way` to go.
- With `FURB_ROOT` and `FURB_BIN` at `target/ready` you play what landed, and nothing that is half written.
- Such a session has his home too: what it learns goes to `~/.agents` with a commit and a push. Turn the kit `learn` off in the `furb.toml` of the bed, unless that is what you play.
- `down` takes the bed with its `room`. Take out first what the agent made there, as patches.
- **A fault that you see becomes a flow that fails**, `check/flows/NAME.toml`, and lands with its line before the repair: the watch then says when it holds. Write it outside of the tree first and play it with `uv run -q --no-project check/eye.py flow PATH.toml out=FOLDER`, since the python3 of macOS is too old for it. In its stand-in:
  - What a program answers after he went back comes from `history`, since an agent that goes back takes the replies of its script again from there.
  - `/compact` asks twice before it ends, first for a `list[str]` and then for a dict: look at `asking.get().answer_type`, as `compacts.toml` does.
  - A row of the screen ends with its last word, so a pattern asks for no space after it.
- A flow presses what he reads there, such as a result, and never the second place of a word: `exit 1#2` broke when a row was cut, with no fault in the window.
- What a person said is read by the best model alone, and whole. A cheaper one that read two parts again left out 17 of 75 messages and half of the points, and it said nothing of it.
- An old word of his can say the opposite of a line that holds. The line on a pause had its run and stood as done, and he had said months before that his message wakes a paused agent. So search his older words for each act before you call its line right.
- A run that goes through the socket says nothing of the window. `/clear` held in each case there, and in the window it was no command, with no row in its list: so a line on what a person types or presses has a flow too.
- Give each point of a large reading a name of its own, and let the check compare the rows of a reader with his input. Two pieces of one message had one name: 669 of 4,840 points were lost in the list, and the check asked readers for a repair that they could not make.
- A reader of many points writes his verdicts by the place that holds them, one row for each place with the points under it, and code makes the row of each point, looks for each quoted phrase and names each point that is left out. 229 verdicts then fit in one reply. A quote taken from memory is often cut by the end of a line, and that check says which. Others move texts while he reads: in one hour nine quotes of five finished batches stood nowhere any more, when the measures of the criteria went to a file of their own. So the check of every finished batch runs again with each new one, and a quote names what must hold and not its measure.
- **A point has its place once code finds its line in a text that landed**, and not when it was judged, sent or marked as done. Of 391 lines that were judged, 36 stood in no list, no skill and no message: a batch was marked whole when its heaviest rows had gone out. So compare each judged line with the list, the skills and the open asks before a report. A blind second look at 60 points is what found it: of the points that a first reader called placed, 41 of 42 were.
- Before a second reader is believed, plant wrong places among the right ones, about one in fifteen, and count how many he names: 56 of 59 here. He reads the words and the place and never the first verdict, and is a model of another maker. Of 541 points that a first reader had called placed, one in six had lost a part and one in four stood elsewhere than he said.
- Who seeks the run of a line that has none finds the faults of the product: of 49 such lines one held, and a loop that held up a whole session came out of it. Let him search the scenes that stand first, then play what he writes twice, and land the red flow with its line.
- Before a file of rows goes to a reader, let code count the rows with an empty field. One went out with the words of the person missing in all 60, since they were sought by a field that the rows did not have.
- A run goes into the list first and is played after it, so nothing waits half done in the file: until the play ends well the line shows as not shown. The file that waited minutes for its play was landed by another change, and another edit was refused for it.
- One line, one claim. A line that joined "he takes back a message" and "the next task waits in sight" hid that only the first one was built.
- Ask while it thinks and while it writes, and read the clock: only a reply that writes already ends before the question is read.

## Where furb goes

**What it is.** A room in which people and models work on the same thing. Each reply of a model is a program that runs at once and whose names live on, so it does in one reply what others do in ten, and he can look into it while it runs.

**Who it is for, in this order.** Somebody who builds software all day and lives in his terminal. Then his team in the same room. Then those who make something of their own from it.

**What must be true of it one day.**
1. He opens it in the morning and never looks for another harness.
2. A session lives for months: it survives each crash, each limit and each new furb, and knows what it was taught.
3. He says what he wants, goes away, and comes back to finished work that he can check in a minute.
4. What he misses, furb makes for him while he watches.
5. It is made in itself, by agents who find its faults before he does.
6. It costs less than any other for the same work, with any model.

**The bet.** A model that writes programs and keeps them needs fewer replies, and its rules are code that it can read. So a smaller model here solves as many real tasks as a stronger one in its own harness. When real tasks show otherwise, `cheaper` and `self-aware` fall first, and then the design moves.

**The road.** First one person leaves what he used before and lives here. Then it is a joy to use, and somebody new sees why within two minutes. Then more people and more places. Each step stands on the one before: a second person in a room that loses work is no gain.

**What it will not be.** A chat with tools beside it. A window with a switch for each taste: it has one good way, and he can make another. A thing that needs a guide.

## What people expect here

Learned from corrections, each more than once. Ask these of each line and each story that you play.

- **Nothing stands still in silence.** With no sign of life for some seconds he takes it for broken. It says what it waits for, since when, and what he can do, where he looks.
- **What is new stands where he looks**, and what waits for him stands last. He does not scroll to see what happens.
- **His words are safe.** A draft, a message and a session are never lost, sent twice or overwritten, whatever breaks.
- **The same session goes on.** A new one with a summary is no answer to one that broke.
- **He says it once.** To be asked again, or to see an old fault come back, costs more trust than the fault.
- **Simple to look at, deep to use.** Crowded is a fault, and so is power that he cannot find. The detail comes with a press.
- **A number is shown as what it means**: a bar with its color, folded too, then the parts that fill it, then each part itself. Bare totals are no answer.
- **What is on the screen is about what he looks at.** With another agent chosen, the context, the cost and the model are those of that one.
- **What he sees he can press**, and by a key and a command too. What a kit adds opens its settings there.
- **It acts by itself when it can know**, and tells him after. It asks when only he can know, with choices and room for his own words.
- **Finished beats many.** One way that is whole is worth more than three that nearly are, and "works, with small things to polish" is not done.
- **Fast is part of right.** A key in the next frame, a change of the window in a second, a feature in minutes.
