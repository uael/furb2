---
name: window-judge
description: Use before you begin a change of the window of furb, and before you say that one looks, moves or works right, for screenshots, films, hover, flicker, flows, an attempt to break it, a comparison with another program, or a verdict on an image.
---

# The window: how you work and how you judge

`window` and `window-feel` say what is right. Here is how you get there, and how you know. Code and a dump of text tell nothing of how it looks: only an image does.

## The loop

The best window of furb came in six hours from one maker with one goal: each screen makes sense at first sight, and each detail is finished. He drew each screen by its name in seconds and saw what he had made, and the owner used each push minutes later. Several makers, a list of features as the goal and a change of direction each made it worse. So one maker holds the whole screen, and:

Before the loop:
- **Search outside first**: what published skills of designers and testers say, such as those on skills.sh, and those that this machine has already, as `skills("design")` finds them, how other programs solve it, and papers on the question. Take facts and never a text.
- **Work in the window that landed last.** What you meet there yourself comes first in your next change.
- **What was made without these skills is judged anew**, and goes away whole when that is better than a repair. But what people already use stays as it is, unless a person wished the change or a run showed the fault: no small change of a key, a word or an act comes along with other work. Many small ones together spoiled the use of the whole.
- **The way from a save to a verdict is part of the work.** `eye.py` says the seconds of each call: when they grow, repair that before you go on.

1. **Say the goal in one sentence**, from the side of who looks: "He waits, and wants to know which command holds him up." Then his stories: as a person I can ..., and I see ... . Take each verb of the thing: open, change, stop, go back, and each state.
2. **Look at what stands there**, first in the size in which people have it open, often a pane of some 66 columns and 55 rows beside others, and then in a wide one: a panel judged at 160 columns alone was poor where it was used. Take a session as people have one: long, with several agents, failures and questions, with programs of 30 lines and more that hold loops, conditions and functions, and with several folders of many sessions each. A tidy demo hides what is wrong. Look at how two good programs solve the same moment, and say what you take and what you do better. Give each screen and state that you touch a name, so that one command draws it again.
3. **Draw the whole screen by hand** as rows of text, at 140 and at 60 columns, in each state, before any code. Most designs die here for the price of ten lines. Take two or three that differ in kind, weigh them, and build one. When a new look can go more than one good way, he chooses before one is built whole: one question with two or three images of real screens, and how each one works. Before a large redesign one at least has a form that no other harness has, and the one that is taken shows one such thing on its main screen. No switch between variants stays in the code.
4. **Build it whole and rough**, then see it within seconds.
5. **Look, write, repair.** Open the image. Write down each fault before you repair the first. Repair all in one go and look again, by `diff=` where a part changed. First what the whole says, then the parts, then the cells. Go on while a round still finds a fault. Beside the images of a round stands each line of `cargo xtask stories --open window` on the look, with yes or no and its place. A round is one look at all that changed since the last one. When two rounds make it no better, measure how long one takes, and set the images of the last ones beside what was asked and beside another program: is it slow, or does it go the wrong way?
6. **Then move**: play the flow and leave the path. Take one film of many acts in a row and look at it in depth, since a fault often stands between two acts. A film of one act alone is for a motion that you are making.
7. **Then one idea more**, as `window-feel` asks.
8. **Let another judge it**: an agent that did not build it gets the images, the films, these three skills and the words of who asked, as they were said, and not your opinion. It answers first whether each of those words can be seen in the images: a change that looks good and does another thing than was asked is refused. Whoever built a thing sees what he meant.

**A round on the look waits for no check and no build of the repository.** While you and the person still change how a thing looks, a round is a save, what it shows him, and his word, and you go on at once. The scenario that holds the look is written once, when he has accepted it: one written before is written again at each round, and holds him up each time.
**Tell a poor execution from a wrong idea**: did the person refuse what it is, or how it does it, such as slow, badly spaced, hidden at first or chosen by accident? The second gets one short round of polish by one maker, who measures and repairs each fault that was named, and no new design.
**A question about a thing that is there says that it did not work for him.** "Is it `@`, to pick a file?" was read as a wish for a hint, and a row that explained the signs went into the input: he refused it at once. The list behind `@` showed 29 agents and no file. So do first what he did, in his session and at his size, and repair what you meet. An explanation on the screen is the last way and never the first.

First make it right to use, smooth, beautiful and simple. What guards it against rare harm comes after that, and never in its place.
A fault that somebody tells you is one example of its kind. Look for the others yourself: the list is your work and never his.

## Commands

`xtask/check/eye.py` is the one door. It needs no build and no model, says its verdict as text first, and tells all its steps with no word after it.

```
eye="uv run -q --no-project xtask/check/eye.py"
$eye a.py 'keys=go<enter>' 'until=It is done' count=1 png=now.png
```

`a.py` holds the programs that answer in place of a model, with `---` between two replies. The next one runs only when the one before printed something after its last `say()`: one that ends with `say()` rests, and `until=` then waits a minute for words that never come. In its place, `$eye words NAME a.py` keeps a window open, and `$eye bed NAME SESSION ROOM` opens a copy of a real session: then `$eye NAME STEP...` goes on from where it stands. `down NAME` takes the copy away too, so open it anew by `bed`, some 5 minutes for a long session. A tree older than the furb of `target/ready` opens no window: merge main into it first.

`$eye live NAME SESSION ROOM 66x55` opens one more window on a session that goes on now, with your widgets, in seconds: look there at a change before you say that it is right, since a copy has no agent at work. It has a draft and a view of its own, and refuses each step that would reach an agent or a person.

| You ask | You write |
|---|---|
| How does it look? | `png=O.png`, and `zoom=24 area=0,30,120,40 png=O.png` for a part at double size: its left, top, right and bottom cell |
| Which edges, inks, contrasts and gaps does it have? | `count=1` |
| What did my change do? | `diff=1` after the save, `diff=O.png` to see it before and after |
| What takes a press, and what does it do? | `map=1`, then `$eye each a.py STEP...` |
| What happens between two states? | `film=1` before the steps that you film, `film=O.png` to see the motion |
| How does each state look, where do I look closer? | `panel=NAME` after each, then `panels=O.png`. `sheet=O.png` for each width and both papers |
| Can he reach his goal, and by odd ways too? | `$eye flow NAME`, `$eye odd NAME`. A flow is a file of `xtask/check/flows/` |
| What breaks when he leaves the path? | `$eye chaos 1-20 out=FOLDER`. It gives the shortest steps that break each law |
| Where may another program be better? | `$eye beside O.png furb opencode STEP...`. It draws both itself, so the verdict needs what a terminal showed |

A law that it prints as broken is a fault. That it prints none says nothing about beauty: for that open an image.

## What you look at

The aim is a window in which nobody finds a fault, and no saving is worth one. One image of full quality shows more than several poor ones, above all in small details. So save by asking better, and never by seeing worse.

Measured with nine faults of one cell or one hue, and on four real screens:

| Size | What a judge sees |
|---|---|
| full, a cell of 9 by 18 pixels | nearly every fault |
| half | words, order and weight. It misses bars that are too short and seams, and names wrong hues for thin signs |
| a third | loud colors. Every edge that is off by one cell is lost |

- **Full size is the default.** Each image that a verdict rests on has it.
- **A detail gets a crop at double size**: a bar, a seam, a sign, a hue, the end of a row. It costs less than a whole screen and shows more. At `zoom=24` at most 100 columns fit.
- **A smaller image only finds where to look**, such as an overview of many states. It never ends in "good": what matters there is seen again at full size, and so is each fault that it suggests.
- **An image that is too wide loses detail without a word.** furb shrinks one with a side of more than 1,568 pixels, which is a screen of 174 columns. Take a wider one in parts with `area=`, and read a sheet or a film that is wider as an overview.

An image costs its width times its height in pixels, divided by 784, in tokens: 1,000 for 120x40, 2,400 for 200x57, 300 to 600 for a crop. Each later reply reads it again for a tenth.

**Think before you capture.** What the change touches chooses the flows, the frames and which features share one capture. No list of shots fits each change, so write the doubts, in a line each:
1. What can be wrong in what I changed? What else is drawn by the same part, and could be worse now?
2. Which of these does a number or a text settle, better than an eye? `count=1` tells edges, inks, contrasts and gaps, `text=1` the words, `map=1` and `each` what a press does, `film=1` which rows moved and how late a frame came. Read these first. A doubt that comes back each time becomes a check.
3. Which one rich scene shows most of the rest together, in place of four poor ones? A long name, an open question, a command that runs and a thing under the pointer fit in one frame. Ask of it: if this fault were there, would I see it here, at this size?
4. Which detail needs its own crop? Each bar, sign, edge and hue that the change touches.
5. What must stand alone? The balance of the whole, the first and the empty screen, and a motion: a crowded scene hides them.
6. Then say the plan in one line, such as "three doubts, one scene, two crops, 1,800 tokens". It is a plan and no limit: when a doubt on quality is left, look again. At the end compare, and leave out next time what told you nothing.

**When to look.**
- In furb `await kit("sight")`, then `await see(path)` puts an image before you. `read()` refuses one.
- Changes of words, inks and gaps wait for each other, and one look takes them all. What others stand on, such as the frame, the theme, a plate or the input, gets a look at once, before you build on it.
- After a repair look at the part again, at full size, and at the whole once more at the end.
- Open the image of a film when its lines say a fault, and always when you made or changed a motion.
- Write what you saw in words, so that you need not open the same image twice. When many images stand before long work, give them to a judge of its own that answers in words.
- Before you say "ready", you saw the whole view and each detail that the change touched, at full size or more. Stop when no doubt on quality is left, or when only a person can settle it.

**A small change**: times get a column of their own at the right of each act. Doubts: do they all end in one column, does a long command push one away, do they pull more than the results, is their ink the right one? One scene holds a long command, a failed one and one that runs. `count=1` and `text=1` answer the first two. The whole at full size answers the third for 1,000 tokens, and a crop of the right half of the block at double size the last for 300.
**A new view with motion**: a list of commands that opens one. The numbers and `film=1` come first. Then at full size: the full view and the empty one, 1,000 each, and 60 columns, 300. Then a crop at double size of the chosen row and of the head, and the film as it opens, since the motion is new. That is some 4,000 tokens, and a repair adds its crop.
**Bad, by waste**: ten states at two widths and on two papers, one image each. Most show the same plate again, and what is wrong in it was plain in the first of the 40.
**Bad, by thrift**: the ten states on one small sheet, and the word "good". The bar that ends half a row too early is on it, and nobody can see it.

## Judge an image

Look at each image for long. Do this in this order and write each answer down, since an answer with no place in the image is an opinion.

**First where the eye goes.** Name the three things that pull most, by size, contrast and hue: the largest bright area, the loudest color, the boldest text. Then write what he must know at this moment. A thing that pulls and does not matter now is a fault, and so is one that matters and does not pull.

**Then measure.** For each plate, box and block write its left and its right column and its first and last row. For each hue write all that it says. For each fact write where else it stands.

**Then answer.** Each answer is yes or no with the place and what should stand there. It is no when any part of the question is no, and also when the image shows the thing and leaves you in doubt. `not seen` is only for what no still image of this screen can show, and names what would. A question about a part that this screen does not have, as the input in a view without one, is yes. A fault counts once, at the first question that it breaks, and the later ones are answered without it. Judge what stands there and do not excuse it by a cause that you guess.

| | Question | Weight |
|---|---|---|
| S1 | Does each of the three things that pull most matter at this moment? | A |
| S2 | Do all plates and lit rows of the page share both edges, his message and the input too? Does a side begin and end with what stands beside it, and is each bar as high as its plate? | A |
| S3 | Does he see with no scroll what runs, what it waits for and since when, and whether he must act? Does what works look alive at the first look, by a spinner and a lit row or a light on its word, and what rests look at rest? | A |
| S4 | Is each word one that he would say, and true at this moment, also in the foot? Is there no name, error, path or id from the inside? | A |
| S5 | Has he here all that he needs to choose or to act: nothing of it cut, covered or left out, and the thing that `enter` takes lit? For an agent that is not on the page, one row in `warn` that leads to its question is enough | A |
| S6 | Can he see and change where he types who reads him, the model, the effort and the mode? | B |
| S7 | Has each hue outside of code one meaning? Is there no green, one accent, and prose without colored words all over? | B |
| S8 | Does each fact and each state stand once, with its one sign, but for the names that `window` lets repeat? | B |
| S9 | Is the air equal: above and below, left and right, the same gap for the same relation? | B |
| S10 | Do signs, text and numbers each stand in one column all the way down? | B |
| S11 | Is what supports quieter than his words and the answer, also in grey, and still readable? Tips, times, results, and programs that ended support. The contrast is 3 to 1 at least for a time, a hint, a thought and a word that only goes with another, and 4.5 to 1 for all else, such as a folder, a limit or a state | B |
| S12 | From 110 columns on, does the width show the context as a share with its bar, and who works when there are two? Is the page neither tight nor loose, as in `density.png`? | B |
| S13 | A view, a list, a dialog: is it the same product as the main page, with its edges, top, foot, words and way back? | B |
| S14 | With the same moment of another program beside it, both as a real terminal showed them: does this one win, and by which detail? Judge use, feel, taste, coherence, ease and beauty, each by itself. A tie is a no. With no such image: `not seen` | A |
| S15 | Is it beautiful: would he show this very screen to a friend with nothing explained, and can somebody who never saw it say what each thing is? | A |

**The verdict follows from the answers**, so two judges reach the same one:
- a "no" with weight A: **not ready**;
- three or more "no" with weight B: **not ready**;
- one or two "no" with weight B: **nearly**, with the list;
- none: **show it to the owner**, once what is `not seen` was seen too.

A judge who calls everything good judges nothing: give him, unnamed, a window that was refused among the images, and take no verdict of one who lets it pass.

Say the verdict first. Then the faults, the heaviest first, one for each cause, each with its place, what stands there, what should stand there, and the smallest change that gives it. Then what is good and must stay. Then what nobody looked at. Never soften it: "works, with small things to polish" has hidden each bad window so far.
When two judges differ on an answer, the question was read in two ways: look at the place together with a measure, and sharpen the question here.

## Judge a film

Two good images hide what happened between them. Film from before the input until all rests, and look at the frames that differ, with their times.

| | Question | Weight |
|---|---|---|
| F1 | Does something answer in the frame after the input, 50 ms at most for a click or a single key? | A |
| F2 | Does each row stay, but the ones that he moved and the text that comes at the end? | A |
| F3 | Is no frame empty, half drawn or neither the state before nor the one after? | A |
| F4 | Does the thing under the pointer stay, light up as a whole, and go dark when he leaves? | A |
| F5 | Does what works show it all the time, and stand still when it ends? | A |
| F6 | Is each motion in the table of `window-feel`, with its measure, soft at both ends? | B |
| F7 | Does a loader show only for work that takes longer than 300 ms, and name the work? | B |
| F8 | Does what follows the hand hold the numbers below? | A |

**A fast action is judged by its worst frames, never by the mean.** One frame of 50 ms among a hundred good ones is the one that he feels. So play some 100 turns of the wheel at 120 a second, up and down, then a held page key and typing, in a long session and on the largest screen. Take the time at which each frame ends, by its `\x1b[?2026l`, and how far the text went in it:

| What | Good | Why |
|---|---|---|
| from an input to the frame that shows it | the time that `window-feel` gives, at the median and at the slowest | a later one misses the next picture of the display |
| between two frames that move | 8.3 ms, and none above 16.7 ms | above it a picture is shown twice, and the eye sees a stop |
| rows of one step | the same in 95 of 100 steps, never more than twice the usual | the eye follows a line only when it knows where the next one lands |
| movement after the last input | one frame | more is a queue, and the text goes on without the hand |
| frames that change nothing | none | each one costs a whole step and takes the time of a real one |
| rows written | those of the text, none of the head, the side or the input | what is written again can flicker |

- First look at how far the text went. A scroll that stands at its end gives perfect times.
- Take the times of a short and a long session side by side. When the long one is slower, something runs over the whole past at each step.
- A display of 60 Hz hides half of this, and a busy machine makes it worse. Say which display and which load, and do the slow case twice before you name a cause.
- A synced frame, mode 2026, shows whole or not at all, so it prevents a torn picture and makes nothing faster.

## Judge a flow

1. Write what a person wants to get done, in his words. Play it from the first screen to the end, on the real program. Read the steps and their times first, and look at the steps where he may hesitate.
2. Before each step write what he expects to happen. What surprised you is a fault, also when it worked.
3. Count the steps and the seconds in which nothing changed on the screen. Take one step out.
4. Give it to an agent that has never seen the window, with the goal alone. Where it stops to think, the window did not say enough. After each round one with a high effort does real work in several talks, until it names no fault of look or motion and each is at least as good as in opencode.
5. Give two verdicts: is it right, and is it good? What works with friction is a fault.

## Leave the path

People follow no flow. Draw the states as a graph: at each state, all that he can press, type and turn. Walk its edges, the odd ones first, and tick what you saw:

- an act in the middle of another: change the model while it answers, stop while a list is open, scroll while text comes, answer a question while another opens;
- the same press twice, a press beside it, a press on what just moved, a press and then a drag away;
- `esc` at each depth, back and forward, a view opened from a view;
- a resize, a narrow window, a light paper, a wheel over each part;
- a draft in the input through all of it;
- a link that is lost, a session that ends, a window that is closed and opened again;
- worst real data: a name of 80 letters, a path of 200, one item, a thousand, a sign of two columns, a command that writes 10 MB, an empty answer.

One act that works alone proves nothing on two together. Keep each walk that broke as a scenario, so that nobody walks it by hand again.

## Beside others

Put the same moment of another program beside yours. The comparison has fifteen named moments at least, each of several steps: the first screen, a long answer, six commands at once, a question, a failure, the changes of a file, the list of commands, a picker, the settings, an image, the input, a view that a kit adds, the history, a completion, and a session on another machine. For each one the two best images of the others are kept, and ours must beat both.

- **Who is in it.** The programs of a terminal: opencode 2 first, for its greys, its calm, its finish and its light on what works, then Crush for how much air stands between things, Claude Code for how it shows work and asks, Codex for its narrow form, Pi for commands and their output. The best graphical programs for agents, such as Codex, T3 Code and Qoder, with captures of their own at the same moments. And two older windows of furb, whose images stand where `crates/furb-window/widgets/AGENTS.local.md` says, each view of ours beside its own. The first is a measure for its finish alone, its small motions, answers and details: it was too complicated and is no model as a whole. The one before this, brought up to date, was pretty: each view of ours is plainly better than its own, also where that one was at its best.
- **The input** stands beside those of opencode, Claude Code, Codex and Cursor too, at rest, with a long draft, with chips and with a list open: it wins each pair.
- **Before you draw a view**, map what the best graphical program for the same act can do, such as Figma or those above for several providers, settings, sessions and a review. Go through its acts, and say for each whether the window has it and answers as well. "It is only a terminal" excuses a poorer one only after a try that failed. Take the level and never the look.
- **The small motions of the first window** stand on a list, each motion and each answer to the pointer with a film of it. The new window has each one as good or better, or the list says why not.
- **Compare what a terminal showed and never a drawing.** An image counts when a real terminal drew the real program at work, at the size, font and moment of ours. A dump of text, or an image that our own code draws from cells as `beside` does, only says where to look. One flow of ours and one of each other program is also played live in the terminal in which people here work: its keys, its mouse and its look. For what moves, such as a scroll, a reply that streams, a menu that opens, a spinner or a new size, take frames of both with their times. `xtask/check/real.py OUT furb opencode claude pi STEP...` gives both: a real Ghostty shows each program at work, with an image or a film of the steps that you name.
- **Nothing of it reaches the person at that machine.** No test, capture or try brings a window to the front or takes his keyboard or his pointer, not for a moment, and none opens a heap of windows. The first start of `real.py` takes the front for a moment, so it refuses until nobody touched the machine for five minutes: leave its one window open for the next run.

Open each pair at full size. For each say who wins, by which detail, and what you do about it.

## Before you say that it is right

- Each state, paper and width that you name was looked at, by an eye or by the number that settles it. Say which.
- The verdict "right" rests on images of a real terminal, by `xtask/check/real.py`. Those that `eye.py` draws from cells serve the loop.
- Who asked for the change gets one pair for each change, before and after, cut to the part that changed, and a film where something moves. The whole screen comes only when the part alone does not show it.
- You saw the fault once with the same steps before the repair. A window that froze before a person is kept open, and a `sample` of it is read before anybody ends it. Else the steps may never have reached it.
- What a script cannot show, such as the feel of a real mouse and the font of a real terminal, you tried once in one, or you say that nobody did.
- `xtask/check/window.py` holds what a rule can hold. A new rule that a program can count goes there and not into a text.
- Only the owner accepts how it looks, on images of a real session. A part that he likes or uses changes or goes only after he saw it before and after, in the window where he works. While he is away the change can land, with its pair of images and the way back on the list that he reads first. Show him what passed, whole and in few images, and never a thing that he must repair for you. Then open the newest furb for him in a pane, on his own session and with no command to type, so that he tries it with his own hands. Look at that very window first: he is called only once a capture of it shows the new thing, so it never opens empty, old or half done.
