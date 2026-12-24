---
name: window
description: Use before you design, change or judge how the window of furb looks, such as a view, a card, a list, the input, the side, a color, the space, a sign or a word on the screen.
---

# The window: how it looks

People judge furb by its window and by nothing else, as a shop by its front. So a part that only works is half done. The bar is a screen that a person who knows the best programs of this kind wants to show to a friend.

`window-feel` says what a press, a key, a wait and a motion do. `window-judge` says how the work goes and how you see and judge it: load it with either. `window-widget` says how the code is written, and `design-window` what was decided.

## What good is

1. **Simple to look at, deep to use.** All power is there, one step away: under the pointer, behind a press, in a list that a sign opens. At rest the screen holds what he needs now. Take a part away until the next one would be missed, then make what is left perfect.
2. **One whole.** Begin with the whole screen, and judge the whole after each detail. A detail that is fine alone and unlike its neighbours is a fault. What is true at one place is true at each: the same edge, gap, sign, word and gesture for the same thing.
3. **Each detail is meant.** For each cell you can say why it has this place, this ink and this width. "It came out so" is a fault.
4. **It lives.** What runs shows that it runs, where it runs. A program is the heart of furb: what it calls, waits for and gets can be followed, opened and asked.
5. **It is furb.** Learn from others how finished a thing can be, and copy no screen. The living program is what no other has, so boldness goes there and all around it is calm. The look comes from what a program is: living code with its lines, a debugger that shows where it stands and what each name holds, a graph of what runs and who began it.

## The whole screen

Set these before any part, at 140 columns first, then at 60 and at 200. Most terminals are wide, so where the two pull apart the wide one decides, and at 60 it is enough that nothing breaks.

- **One frame.** The page has one left and one right edge, and every plate of the talk ends on both: his message, a program, a question, the input. Each row in a plate begins at the edge of its text and has its ground up to both edges, also in an error of several lines, with tabs or signs of a terminal. A plate inside prose, such as a block of code, stands two columns in on both sides. Such a block and a program that ran have one ground, the same inks and their numbers in the same column: only what came of a call and the lit line tell them apart. A side is a column of its own from the top to the foot, and takes its width from all of the page, never from the input alone. What stands beside the input begins and ends on its rows. The gap above the context is as high as the one above the input. Read the columns of each edge out of the screen: two that differ by one or by twenty are both faults.
- **His message and the input are one thing**: the same width, bar, air and ink. So he sees where his words will stand. Python that he ran himself stands on the same plate too, its result below, with no words such as `you ran` over it.
- **One left edge for text.** In each plate the words begin two columns after its edge, and the bar stands on the edge: its cell is the edge of the plate. Where rows have a sign, the sign takes that place and all words of the plate begin two columns on, also in the rows with none. The title of a list or a dialog and its filter begin in the column of the signs, and only the words of its rows stand two columns on.
- **What supports goes to the edges.** The top says where he is, the side who works and what fills the context, the foot what he can do now. Five to seven rows of 42 are such rows, and the rest is content.
- **What is new and what waits stands last**, just above the input. He never scrolls to see what happens now.
- **The width works.** Words, code, tables and diffs all use the width of the page, 160 columns at most: a narrower column of words beside free space was refused. The side has 34 columns, 40 from 140 on and 48 from 180 on. At each width no price, count or time in it is cut, and a name loses only its middle. From 110 columns on the context is always in sight, and who works too once there are two. Two empty halves beside a page that hides what he wants to know are a fault, and so is a page out of its middle with a hole beside it.
- **Air says what belongs together.** None stands between the acts of one turn. Programs with no words of the agent between them stand as one block on one ground. A plate has half a row inside at its top and its foot, in one ground, so two plates with no empty row between them show one row of paper, and that is their gap. Between a plate and prose stands one empty row, above and below alike. The air above a thing equals the air below it, and the left equals the right.

Open `density.png` in the folder of this skill before your first design: one session drawn three times, two of them refused and one taken. The taken one is a measure of frame, air and weights, and not of today's colors or words. What was refused was too loose at first and too tight after, so when you change density, draw both ends and take the middle.

## Color

When nothing moves, color is the face of furb. Shades of grey carry the screen, and one warm orange is its accent. Other hues are rare and quiet.

| Name in `theme()` | It says | Where |
|---|---|---|
| none, `bold` | what he reads | one bold thing in a row at most |
| `dim` | what goes with it | an agent, a count, a tip |
| `faint` | what he may miss | a time, a hint, a line number. Never the only place of what he must know |
| `accent`, `live` | here and now | what works and its ground, the chosen row, the bar of the input, which turns `warn` while a question has the keys. The name furb has it too, and nothing else |
| `you` | he himself | the bar and the name of his messages |
| `warn` | it waits for him | an open question, a limit |
| `bad` | it failed and needs him | `✗`, a refusal |
| `fill`, `quiet` | a plate of a person, a plate of work | a message, a program |
| `mark`, `pick`, `float` | the row of the keys, the row that enter takes, what stands over the rest | a view, a list, a menu |
| `plus`, `minus` | a line that came or went | a diff |

- **One hue, one meaning, on the whole screen.** Write down each hue that you see and all that it says. Two meanings are a fault, and so is one state in two hues.
- **No green.** What is done asks for nothing, so it is a `dim` sign. An added line is a cool blue green beside the red of a removed one. Names of files and code in prose are told by their ground or a soft ink, never by a loud hue: a page of prose with ten colored words has no center.
- **No bright white for a page of text.** Body text is one step softer than what is chosen or under the pointer.
- Code has inks of its own inside its block, for words, calls, texts and numbers: clear and never washed out, and none louder than the accent. They count as one group, and none is green. The bar of the context has one too, each kind quieter than the accent.
- Red is for what failed and needs him. A command that ended with 1 while the work goes on says so in `dim`, and no sign of success stands over it.
- A sign or a word says each state too. Look at the screen in grey: when you cannot tell what matters, its weights are wrong, and no color repairs that.
- Write a name of `theme()` and no color of your own, so that a person can change all of them, on dark and on light paper. The paper is that of his terminal. There is one look, made and judged on dark paper first, and no list of themes.

## Signs and plates

- One sign for one state everywhere, one cell and one space: a spinner for a line of a program or a command that runs, a light over the word for all else that works, `?` in `warn` for what needs him, `‖` for paused, `✗` in `bad` for failed, `●` in the ink of text for what ended for him and is not seen yet, `◆` in the same ink for an agent that said something to him that he has not read. Both go once he saw it, and what one agent did for another bears neither. What rests has none, and what went well none or a `dim` one. An agent at work has no sign: what it does glows, as thought and each wait do.
- A list of several kinds, as files, folders, agents and persons, gives each kind an ink for the whole name beside its sign, and signs whose outlines differ. Four bare readers told a folder from a file at 25 to 48 of 100 by grey signs, and at 82 to 87 with the names in their inks. All four held `▤` beside `≡` for nearly one sign, so a folder has `▰`.
- What ended well is quiet. A stop that he asked for is no failure, and a failure that the next try repaired is grey.
- A plate parts better than a frame, and nothing parts better than one empty row. A plate inside a plate parts nothing. The buttons of a card stand inside its plate, never on a row below it. The bar of a plate is a thin line that touches the plate and is as high as it: `▕` at the right edge of the cell before it, on the paper of the page. `┃` stands in the middle of its cell, so the page showed between, and a person named that gap four times. No sign is such a line half a row high, so a plate with a bar has whole rows of air, and one without has half rows.
- A switch or a chip has two columns of its own ground on each side of its word.
- Numbers stand at the right in a column of one width. Times are `9s`, `1m 05s`, `2h 10m`, and under a second there is no time at all. Counts have commas from 1,000 on.
- On the screen keys are drawn as his system writes them, such as `⌃P` on a Mac, but `enter` and `shift+enter` as words, since few fonts draw their signs well: the key in ink, its word in `dim`. These skills write `ctrl+p`, as the code does.

## Words

- Use the words that he would say. A name of a function, a type, a file or an id of furb is none. An error is told as what happened, whose fault it is (the program of the agent, furb, a kit, or something outside such as the provider), what is kept and what he can do.
- The tense is true for each act alone: `Changed 1 file, runs the tests`, and the accent is on what runs.
- A fact stands once on the screen. What steers may repeat a name: the agent stands at the top, in the side and at the input, since a press does another thing at each. Of the agent on the page the side says its name, its sign and its time, and the page says the rest. A count that is wrong for a second is worse than none.
- One word for one act, from its button to its notice. A title has one or two words, a hint begins with a verb, and nothing ends in "!".
- An empty view says what comes there and what brings it. A view with nothing to say is not drawn.

## What he expects at each place

| Place | What stands there |
|---|---|
| The top | the session, its folder, and the agent that he looks at. Where no side stands also how many agents there are, with a light over that number while others work. Each is a thing to press. Tokens and prices stand with the context |
| His message | his words on a plate with his bar, the time at the right, and a mark that tells three states apart: sent, received by the session, read by the agent. One that is not read yet says what the agent waits for. What one agent tells another bears the same marks. Pasted images and files stand in the text as small colored chips |
| A program | one living block. While it works: its own lines with their numbers, the running one lit with its spinner in the place of the number, what came of a call at the end of its line in words that mean something alone, and below it the last rows that it writes. Code is laid out as a formatter does it, at 100 columns at most, so a long call is read whole. A long text in it is a string from its first sign on: closed one row with its first words and how much more there is, opened as the words of the talk. The row of what runs says in plain words what it does and for what, also one that comes again and again, and never code that is cut after some signs. What waits or runs is in sight with no scroll. A longer program is a window of seven rows that rolls: first line 1 or a sign that more stands above, the running line last but one, and last a sign that more follows. A press on a sign opens the rest. At rest: one row, in the plain words that its agent wrote over the steps, or else what it did. A press brings the code with each output. Opened it says which model wrote it, with how much thought. What furb does for itself does not show |
| Thought | one muted row below the block that shows the last words while it thinks, and opens on a press as Markdown, each part on a line of its own, the same for each maker of a model. It says how many tokens the thought has by now, and `thinks` alone while nothing else is known |
| Prose | All of the Markdown that GitHub draws, as good as on a page: tables, lists and lists inside of lists, boxes of tasks, struck text, footnotes, quotes, the five kinds of notes and warnings, code, links |
| A question | what is asked, with all that he needs to decide, the choices as rows with what each one does, and last his own words. It stands once: while it is open, its program has one quiet row that says that it waits |
| The input | five rows at rest: half a row of air, his words, an empty row, the row of its buttons, half a row of air. That row begins with a switch that shows both words, Prompt and Python, with its key and the chosen one lit, then who reads it, the model and its effort. Each opens its choices there. Each agent has a draft of its own |
| The foot | at its left what the agent of the page does now or for whom it waits, with the time, and after its end `Done 8s`. Then what the keys do at this moment, as buttons. At its right, in `faint`, one number that he may want, such as his open wishes, and a limit only from 80 % on. Between the talk and the input stands nothing but a question: a list of agents (0) and the open wishes (0) stood there, moved the input and said what the top and the side say. With a list open it says how to choose, take and close |
| The side | its titles in `dim`. The first agent, always at the top. Then who needs him, who works, who only waits and for what, who rests, and at the end `Finished 9`, closed, with those that ended and that he saw. Those that he began himself look different from those that an agent began, with no pointer on them. Then the accounts, each with its bar and when it opens again, in the order in which they are asked, and nowhere else. Then the context. A quiet list: one row for each |
| The context | its share, in `warn` from 60 % and in `bad` from 85 %, and a colored bar, also when it is folded, and the price. The bar always stands in its place: before the first answer, after a cut or with a model of unknown size it says in words what is not known yet. A mark on it shows where the agent makes its past shorter by itself, and the pointer on the mark says so. A press opens it: the tokens used of the whole, then a row for each part under a word that he would use, such as messages, files of the agent, tools, instructions and what is free, each with its color, its tokens and its share, so that the rows add up. A press on a part shows that part |
| A second view | the same page, with other content: the same edges, top, foot, keys and way back |

No timeline stands in the window. A chat with one agent has no list of agents.

## Bad beside good

One thing is strong, and nothing says the same twice. Bad, then good:

```
Commands (3 total)                                          Status: 1 running
[1] [BASH] main | python3 -m unittest -v test_calc | FAILED (exit code: 1) | 6.0s
[2] [BASH] main | sleep 30; wc -l *.csv            | RUNNING               | 30s
```
```
Commands  3  1 runs                                                    3 of 3
  python3 -m unittest -v test_calc                         2 tests fail    6s
⠹ sleep 30; wc -l *.csv                                                   30s
```

The input as a line of text, then as the place where he steers. Each word of the last row is a button:

```
  Message main
  enter send   shift+enter new line   / commands   @ files   $ skills
```
```
▎ Message main
▎
▎ Prompt  Python ⌃R   to main   opus  high
  ⌃P all commands   ⌃F find
```

A fault told from the inside, then to a person:

```
● foot of limits failed: AttributeError: 'types.SimpleNamespace' object has no attribute 'offset' at line 13
```
```
✗ The limits of the accounts do not show: their kit has a fault.     what happened   turn it off
```

What is cut is what he can guess: a path at its front, since its end names the file, a command at its end. A path below his home begins with `~` everywhere, and a file of an agent bears its true path. The answers of a question, a price and the reason of a failure are never cut, and what is cut shows whole under the pointer. How much is hidden stands at the end of the same row, as `…+12`, and never on a row of its own. A cut falls between two words where one ends near, each cut row ends at the edge of the others with its count reckoned in, and its mark has a line below it, so it looks like a thing to press.

```
crates/furb-window/src/win…        bad
…/furb-window/src/draw.rs          good
```

## Sources
Facts taken in our own words, with no text copied.
- [gfargo/tui-design-skill](https://github.com/gfargo/tui-design-skill), MIT: count what makes a screen busy: borders, marks that stand on every row, the signals for one state.
