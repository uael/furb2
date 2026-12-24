# docs: what a person can do with furb, and where it goes

The expert `product` owns this folder. Load the skill `stories` before you change it. `stories.toml` is the one list of what is wanted, and `python3 xtask/check/stories.py` shows it with its state. Its head says the rest.

| You | Do |
|---|---|
| hear a person say what he wants or what is wrong, whoever you are | begin when it is yours. Then `ask(None, "<what it means, in one or two sentences>", "product")`, unless a line says it already |
| look for work in your part | `python3 xtask/check/stories.py --open kits/claude`. The first line is the most wanted. Take those that need the same files together |
| have shown a line | give it its run in `stories.toml`, and tell `product`. A flow of the window is a file of `xtask/check/flows/` |
| cannot make a line hold | say why and what can hold in its place, to `product` |
| are asked where it stands | `python3 xtask/check/stories.py`, never from memory |

- The criteria in the root `AGENTS.md` judge the whole and only the owner moves them. A line names one as its run and does not say it again.
- How a part is made or judged stands in its skill or its `AGENTS.md`. How to work stands in `team` and `coordinate`. None of that is a story.
- Whoever owns the list waits for nobody: while what is `now` waits on others, he begins the first line of his own folder in `next` or `later`. The first page had stood in `later` until a person asked who makes it.
- Nothing here says who said it. What is true of one person or one machine stands in `AGENTS.local.md` beside this file, which git ignores.
- People who use furb have its window, `furb --help` and, once the repository opens, one `README.md`. A page more is written when somebody was stuck and the product itself could not have told him.

## Play it as a person works

`eye.py` and `tour.py` stand in `xtask/check` and run by `uv run -q --no-project`. With no words they say theirs.

- **With his settings and a real model**: clone the repository into `$FURB_EYES/NAME/room`, take its remote away, and copy the `furb.toml` of his session to `$FURB_EYES/NAME/home`, with the kit `learn` off, since it writes into his real `~/.agents`. `eye.py up NAME 200x57` opens it. One at a time, since it asks his accounts. `down` takes the `room` too: take out first what the agent made there.
- **On the session that is open now**: `eye.py live` looks at it, and `tour.py FOLDER out=PLACE [PART]...` goes through each sign, command, key and view and holds back all that acts. A fault of a busy session shows in no session that a check makes. After a change of a list play `cargo xtask check tour`, since the tour reads the signs that the window draws. Look at an image before you send it.
- After the laws a bare agent judges the images of the tour, since of ten faults that one named no law sees eight. It reads no code, gets some ten images of one kind of view, and gives rows of `image | the words there | what he would ask | what would answer it`. Asked so on a build of the day before, it named by itself the rows and the waits that a person had to name. Give it what was named before, so that it says only what is new.
- **At each size at which he works**: a phone at 68x55 and a wide screen at 198x66 have faults that the other lacks. The tour had only ever played the phone, and the wide one was what he found bad. A program that reads the screen reads the side with it there: 14 of the first 33 faults at 198x66 were its own, so look at the image of the first fault of each law before you believe one. Of a picture that he sends let two bare judges of two makers name what is wrong, by region, 15 to 30 rows each. Go over their rows with the skill `window` in hand, since a third of them asks for what he refused before.
- `FURB_ROOT` and `FURB_BIN` at a copy of `target/ready` play what landed. Without the copy a landing takes that build away. Keep the copy out of `$FURB_EYES`: each `furb` in a folder there is read as the note of a bed, and then no tour and no eye begins.
- **A fault that you see becomes a flow that fails**, `xtask/check/flows/NAME.toml`, and lands with its line before the repair. Play it outside of the tree first: `eye.py flow PATH.toml out=FOLDER`. A press goes to the first place of its words, so name the neighbor too, as `press=Python +⌃R`. An `until=` also finds its words in the program on the screen: a script writes them in two parts, as `say("Two " + "doors")`. The last program of a script runs again at each later reply, so a question or a word in it comes twice: end the script with `---` and `pass`. A finished program folds into one row, so press that row first, and then the line in it. Look once at the image of each stand-in: a control held for hours on a script that had stopped at its first line. A flow keeps off each kit whose program reaches outside, so one that needs such a kit proves nothing.
- A tour stands behind the work of all others and gets little of a busy machine: at a load above the number of cores a list can take 5 s and a key 4 s there, so a verdict on time comes from a quiet moment alone.
- What reads the screen is tried on a screen that was kept, as `text=1` of `eye.py` prints it, before it is played whole: each try of the whole waited minutes for its place.
- What a person types or presses has a flow too: a run through the socket says nothing of the window.
- Play a question to furb twice, while it thinks and while it writes.

## Take in much at once

- The best model reads what a person said, and whole. A cheaper one left out half of the points and said nothing of it.
- Before you call a line right, search his other words for one that says the opposite.
- Code compares the rows of a reader with his input: none left out, no empty field, each quoted phrase found. **A point has its place once code finds its line in a text that landed.**
- A second reader is a model of another maker and sees no first verdict. Plant wrong places, one in fifteen, and count those that he names. A third one judges what he finds. Say before the first round what ends the reading.
- One line, one claim. Who seeks the run of a line finds the faults of the product.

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

**The bet.** A model that writes programs and keeps them needs fewer replies, and its rules are code that it can read. When real tasks show otherwise, `cheaper` and `self-aware` fall first, and then the design moves.

**The road.** First one person leaves what he used before and lives here. Then it is a joy to use, and somebody new sees why within two minutes. Then more people and more places. A second person in a room that loses work is no gain.

**What it will not be.** A chat with tools beside it. A window with a switch for each taste: it has one good way, and he can make another. A thing that needs a guide.

## What people expect here

Learned from corrections, each more than once. Ask these of each line and each story that you play.

- **Nothing stands still in silence.** It says what it waits for, since when, and what he can do, where he looks.
- **What is new stands where he looks**, and what waits for him stands last.
- **His words are safe.** A draft, a message and a session are never lost, sent twice or overwritten, whatever breaks.
- **The same session goes on.** A new one with a summary is no answer to one that broke.
- **He says it once.** To be asked again, or to see an old fault come back, costs more trust than the fault.
- **Simple to look at, deep to use.** Crowded is a fault, and so is power that he cannot find.
- **A number is shown as what it means**: a bar with its color, folded too, then the parts that fill it, then each part itself.
- **What is on the screen is about what he looks at.** With another agent chosen, the context, the cost and the model are those of that one.
- **What he sees he can press**, and by a key and a command too. What a kit adds opens its settings there.
- **It acts by itself when it can know**, and tells him after. It asks when only he can know, with choices and room for his own words.
- **Finished beats many.** "Works, with small things to polish" is not done.
- **Fast is part of right.** A key in the next frame, a change of the window in a second, a feature in minutes.
