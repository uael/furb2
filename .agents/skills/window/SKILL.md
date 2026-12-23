---
name: window
description: Use before you design, change or judge what a person sees and does in the window, such as a widget, a color, a word, a key, the mouse or a motion.
---

# The window

Answer the first list before you write a widget, and the second before anyone sees it. An answer of "no" is a fault, whatever the checks say.

## A strict designer asks

What stands there:
1. What must he know or do here, in one sentence? That one thing is strong, and the eye lands on it first. All else is quiet.
2. What does he lose when this mark, label, count or line goes? Nothing: take it out. A fact stands once, and a block that would be empty is not drawn.
3. Does he see, where he looks and with no scroll, what runs, what it waits for, since when, and whether he must act?
4. Would he say it so? No name from the inside, no source where he expects text, one name for an act from its button to its notice. A refusal says what to do next and keeps what he typed.
5. Does each color mean one thing, with a sign or a word beside it? Red is what failed and needs him, so a command that ends with 1 and an expected answer are not red.
6. What is cut? Never what he needs to choose or to act. "2 more" above free rows is a fault.
7. Is the air equal: above and below the input, on both sides of a plate, more between groups than inside one? Does what he types start in the column of its hint?
8. Does it hold with none, one, many and too many, with a long name and a sign of two columns, at 60, 120 and 200 columns, on dark and on light paper? While it loads, waits, fails, is refused and is stopped? With none, it names the first useful thing to do.
9. Is it the same product? A view, a list and a dialog are made of the same parts as the main one, with the same keys, presses, back and close.

What he does:
10. Does all that takes a press light under the pointer on its whole plate, and nothing else? Each act goes by the mouse and by a key.
11. Does the second button offer the acts of the thing under it? A menu that is the same everywhere is none.
12. Does what is under the pointer stay there? Only he moves it. The second press at one place never meets another thing.
13. Can he look with no effect? A press that changes a setting, stops work or spends says so before, and leaves a way back.
14. Does a key of a draft stay in the draft, when a question or a list opens by itself?

What moves:
15. Has each part its last size from its first frame? What is written, runs and is done is one block that changes in its place, so the rows above it go one way.
16. Does each key and press show in the next frame, and each work of more than a second its progress? Nothing else moves: no loop, no fade, no pulse for beauty.

## A strict tester does

1. He writes what a person wants to get done, then does it from the first screen to the end, on the real program, a real model and a real repository, with the revision written down. A widget alone in a scripted room hides what stands around it.
2. He judges a still on its image, for a dump of text shows no color, no air and no plate. He judges motion on each frame, from before the input until all rests: two good images hide a jump between them.
3. At each step he leaves by another way: esc, a press beside it, the same press twice, a resize, the wheel, another view, a draft in the input, a window or a daemon that ends. Each also while text streams.
4. He varies one thing at a time, and points at each row, the gaps between them and the first and last column. He looks at the whole screen, not at the part that changed.
5. He copies what he selected and reads it. He selects, then scrolls.
6. He doubts what passes with ease. A run that never reached the thing proves nothing, so he plants the fault once and sees it.
7. He runs a fault twice before he tells it, then on the revision before: is it new?
8. He gives two verdicts, whether it is right and whether it is good. What works with friction is a fault.
9. He tells each fault with its steps, its image, what should stand there and how often it came, the worst first and one for each cause. Then what is good and must stay, and what nobody judged.

`check/window.py` holds what a rule can hold. Pixels, the gaps between rows and the font are those of a real terminal. The owner accepts what he sees there, on a real session.

## How to work on it

- `check/eye.py` keeps a window open on a copy of a real session, and draws it a second after each save of `window/*.py`. Begin each change with that image, on a session that a person judged, and judge the whole screen before the part.
- A scripted room shows one state in seconds: `eye.py words`. Look at it while it is written, while it runs and once it is done, as three images.
- Then `check/window.py <names>` for the scenarios that your change touches, with `FURB_BIN` as the newest program: no build. Only Rust needs one.
- `check/motion.py` counts rows that jump, cells that flash and keys that show late. When it tells one, look at the frames around that second first: once in two the text of the test repeats itself, or the machine is full.
- A kit owns its card. Tell its owner what the window promises, and change no card of a kit yourself.
