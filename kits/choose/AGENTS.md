# The kit choose: a choice put to people

It makes no new call: a choice is an ask to people, so the log, the room, the rights and the first right answer are those of each ask.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| Where the answers stand | In the type, as `Literal[...] \| str`, so any client offers them and his own words pass | 85. Markdown that the window parses (45) |
| Where the look of each stands | Beside the type: `[{"looks": {answer: [said, preview]}, "best", "weights", "until"}]` | 85. A new kind of call (30) |
| Several questions | Several calls, one card with a tab for each. A question keeps its number while it is open, also when it comes `again` | 90. One call with a list (60) |
| When the card takes keys | A second after it shows, and only while the input is empty and nothing else has the keys: enter and the arrows answer, and a letter begins a message. With a draft only after tab or a click. `esc` puts it aside | 90. Only after tab or a click (70): nobody saw which key answers. At once with any input (0): it takes what he types |
| How the answers are compared | Each has its weight of 100 at its row, as `weight 80`, and what speaks for and against it, the heaviest first. One without a weight among others is refused | 88. The weight in the words (60) |
| What is recommended | `best`, else the heaviest. None is refused, but for several with `best=[]` | 86 |
| One answer leads by far | At 70 or more and `lead` points before the next one it is taken at once, with no card. Its row says by how much, and `/decisions` takes another way. `his=True` asks all the same, to spend or to delete, and is refused while he is away. A step that only his hand can do is taken too, and asked for by `ask()`: with the words `what only he may allow` two bare readers of two put a setting of the system before him again | 88. A refusal that names the leader (60): the agent asks once more for what is settled, and pays a reply. The words of the docstring alone (20): they stood there, and an agent asked at 90 against 35. |
| What a digit does | It moves, and enter or a second click sends, one answer at a time | 85. It sends at once (60): a slip stays |
| Nobody answers | The agent waits. With `within` its best holds after that time, both are told, and the head of the card says what and when | 80. Always a limit (30) |
| An answer with several parts | One part after another in the same card. Backspace goes back | 88. All at once (70) |
| What moves in the card | Nothing: it is as high as the tallest preview needs, half of the window at most, so a second press meets the same answer | 90 |
| A view is open, such as `/wishes` or `/config` | The card is one row over the free rows that `middle("")` leaves, a click opens it whole, and the view keeps its keys, its foot and its height. So `takes` stands first in `dialogs`, and last only once he clicked | 88. The whole card below the view (30): each view counts its rows by `me.height`, so its chosen row stood off the screen |
| What does not fit | The answers stay in sight, and `pagedown` reads the rest on. Below some 24 rows it puts the text in their place | 88. Cut at the screen (0) |
| He answered, and the program still waits for something slow beside it | After 3 s the agent is asked with his answer beside that program, once. It is not when the program went on, or when he has a second question of it before him | 88. A line in the window that says what it waits for (60): he reads why nothing happens, and nothing happens. Words to the agent never to wait for both at once (35): one install in the same `gather` held the answer of a person for minutes |
| Another person was faster | The card stays until he goes on. What he typed becomes his message | 88 |
| He answers with a question | Nothing is chosen: the program ends with his words, and `again('answer')` puts the same choice again with both below it | 82. His words as the value (30) |
| He refuses one | ctrl+c in the card with nothing typed. The agent waits for his words | 84 |
| He puts one off | `/later`, or ctrl+l: one open call to people with the state `put off` and `leaves`, which `questions()` of the window reads | 84. In his window alone (50): the agent asks again |
| One message for several | `1 red, 2 blue`, and the foot says before what it answers. At least one is an answer that is offered, and a blank in front keeps it a message | 86. Any list with numbers (0): a list of wishes would answer |
| A person who goes away | `/away`: `choose()` gives its best at once and the log keeps the choice. A plain question is refused with the call that works, and what a kit must ask stays open. It ends by `/away no`, or after 5 s of rest when it came with a task, and the kit lists what was taken, of many the 8 whose weights were closest | 86. A rule for the agent (40): it still asks |
| Why something was decided | `/decisions`, from the logs of the session, with each way and its weight. A second press on another way sends that to its agent as his message | 86. The ended answer changes (20): what was built on it stays |

- `kits/voice/room.py` reads the pairs of `looks`, and `kits/guard` makes them: a new fact of an answer gets a key of its own and no third place in the pair.
- A press shows before the agent has said it: after `/later on=no ask12` the call with `leaves` still names it for a moment. So the question that has the keys counts as open, and `waiting()` and `onward()` read `asked_here()`, not `questions()`. Else the card fell to the next question, which only a restart on a busy machine showed.
- A card with the keys takes each key that edits, `edited()`: one that fell through deleted words of the message below, which stands there as a dim line. The input itself edits his answer, with the message laid aside, since a kit reaches no function of `widgets.py`: a `NameError` there stood in one dim row, and the key did nothing. What he typed for a question that closed goes where the core puts a refused answer, by the same event.
- In a scene a card takes the keys by itself a second after it came, when the input is empty. A `tab` then goes to the next question: wait for `enter answer`, and press `tab` only with a draft. After `esc` a draft has `enter send` in the foot, and no `/ commands`.
- `look.py` tells a time that ran out from a question that its agent took back by the open call with `leaves`: what stood there when its time passed was never taken for him. `try.py` plays it on real logs.
- An image comes as a row `![](shot.png)` of any Markdown, so also in the question and in `say()`. Those of the previews of one question have one height and stand on the same rows, whatever the shape of each, `evened()`: a person compares them.
