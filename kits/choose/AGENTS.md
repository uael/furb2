# The kit choose: a choice put to people

A number behind a way is its weight, and the skill `design` says how one is taken back.

The kit `choose` does it, through the doors of any kit. It makes no new call: a choice is an ask to people, so the log, the room, the rights and
the first right answer are those of each ask.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the answers stand | In the type, as `Literal[...] \| str`. Any client can offer them, also one without the kit, and his own words always pass | 85. In the text, as Markdown that the window parses (45) |
| Where the look of each stands | What it does, its preview, what is recommended and the deadline go beside the type, in the place of the first replies | 85. A new kind of call (30), which Rust would have to know |
| Several questions | Several calls, awaited together. The window shows all that is open as one card with a tab for each | 90. One call with a list (60): a second form for the same thing |
| The name | `choose` | 84. `question` (60), a word that the core needs for other things |
| When the card takes keys | Only after tab or a click. A person who types a message never answers by accident | 95. As soon as it shows (0): it takes keys that he types |
| How the answers are compared | Each has its weight of 100 at the right of its row, and what speaks for and against it. One without a weight among others is refused | 88. The weight in the words (60): he seeks it in each row, and no client can read it. Below the answer that he stands on alone (40): he compares from memory |
| What is recommended | Each choice names the most correct answer as `best`, the heaviest one when that is left out. One with none is refused, but for several with `best=[]` | 86. Left to who asks (50): he gives his weighing to a person who asked for an answer |
| What a digit does | It moves, and enter sends. A second click on the same answer sends too | 85. It sends at once (60): a slip cannot be taken back |
| When an answer goes out | One by one, so the agent goes on with the first at once | 85. All at the end (60) |
| Nobody answers | The agent waits. With `within`, its recommendation holds after that time, and both sides are told | 80. Always a time limit (30) |
| An answer with several parts, such as `{"ok": bool, "why": str}` | One part after another in the same card, with those already given above it. Backspace goes back | 88. All parts at once (70): more keys to learn, and a second form of the card |
| What moves when the card takes the keys | Nothing: the card and the input keep their height, so two presses at one place choose and answer | 90. A line of help that comes and goes (30): the second press met another choice |
| How high the card is while he moves over the answers | As high as the tallest preview needs, half of the window at most, whichever stands | 86. As high as the one that stands (40): the answers below it move away under the second press. Always half (55): empty rows for a preview of one line |
| A question or a preview that is longer than its place | It shows the lines that fit, says which of how many, and `pagedown` or the wheel reads on, the question first. The answers always stand in sight | 88. The whole of it, cut at the screen (0): a change of 60 lines hid each answer. A view of its own (60): he reads in one place and answers in another |
| A window too low for the answers and what they rest on, such as 24 rows | The answers stand, and `pagedown` puts the text in their place. `enter` leads back and answers nothing | 85. A preview of two lines beside the answers (45): the last answers were cut, and nobody reads two lines at a time |
| How an image comes to him | A row `![](shot.png)` of any Markdown that the window draws, so also in the question and in `say()` | 88. A field of its own in `choose()` (50): a second form, and none in a message |
| Another person was faster | The card stays until he goes on, and says who answered what. The words that he typed become his message | 88. The card goes (20): his next keys land in the message |

Beside the type stands `[{"looks": {answer: [said, preview]}, "best", "weights", "until"}]`. `kits/voice/room.py` reads the pairs of `looks` too, and `kits/guard` makes them, so a new fact of an answer gets a key of its own there and no third place in the pair.
