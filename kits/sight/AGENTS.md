# The kit sight: images

`see.py` makes an image light and keeps it by its digest. `paste.py` takes one where the person sits, the window carries it, and `look.py` keeps it where the session runs, which can be another machine. `agent.py` holds the reply while the image of a message is on that way.

| Question | Decision | Weight, and the strongest other |
|---|---|---|
| How an image stands in his message | `![name](<state>/furb/images/<64 hex>.jpeg.png)` at its place between his words, which the programs of claude, openai and codex send as an image right behind it | 88. A row of its own (60): "make this one like that one" loses which is which. A line `[image <digest>.png]`, as `view_image()` prints (60): the window then needs a second form |
| The name there | The path of the file, when the same file stands on the machine of the session too, else its name: the agent can then move or crop it. The window shows the last part of it | 84. `image-1.png` alone (50): "put this into docs" then fails |
| When he sends it | At once, whatever is still under way. The window gives the name before the image exists, and the reply of the agent waits until it stands there, 30 s at most, or until `<name>.why` says why none comes. Then the agent answers without it, knows that it still comes, and wakes with it within half an hour | 88. The window keeps his message until the image is there (60): what he says next goes before it, and a window that he closes takes his words along. `enter` waits (0): he pressed it and nothing left |
| When he sees it | From the first line of `paste.py`: a PNG as it is, and for another kind a small one, before anything is made light | 90. Once it is light (20): 1.4 s on a busy machine |
| Who names the kind | The bytes, as the programs that ask a model read them, since the name is older than the image | 85. Always a real jpeg (55): the letters of a screenshot get soft |
| How it stands in his draft | As the chip of `crates/furb-window/widgets/chips.py`, to which this kit gives the kept file in place of the dropped one, and small above the input where the terminal can draw | 86. A chip of this kit (40): two forms for one thing |
| A picture that no paste brought, as in a message that came back | It is left alone: its path is one of the machine of the session | 90 |
| A path that stands on no disk here | `look.py` seeks it where the session runs, and keeps the image. When it is nowhere, the chip becomes the path again and a line says so at once | 90. The chip stays (30): he sent a picture that nobody had, and heard it only by a press |
| What a terminal draws | `<name>.jpeg.png`, a PNG, since it draws nothing else. The model gets `<name>.jpeg` beside it | 85 |
| How it goes to the session | `do("send", {"look": name, ..})` and not `look()`, whose key holds all of `said` | 90 |
| What an agent looked at | Small below its program while that one is open, 24 columns each, as many as fit in one row and the count of the rest | 80. Also below a folded one (55): an agent that takes forty screenshots fills the room with them. Its path alone (20): he judges the words of the agent without what it saw |
| Its PNG | Made by `look.py` once a window shows it, since `see.py` keeps the one kind that the model gets | 84. Beside each look (50): 0.2 to 0.7 s for a picture that mostly nobody opens |
| On for each agent | Yes, since a person pastes with no word before. What a model reads at its start is one line | 84. Off (30): the window then takes no image |

- `paste.py` keeps what the clipboard held at the paste as `<name>.raw`, before it makes anything light. A window that begins it anew takes that and no other clipboard, and on the machine of the session the agent makes it light itself after 10 s. On 24 December a picture came 211 s after its message, taken from the clipboard of a later paste, and the agent told that it was lost.
- `sips --cropOffset 0 0` cuts the middle, since it takes 0 0 for none given.
- The pattern `IMAGE` stands in the programs of claude, openai and codex alike, since each runs alone: change all three together.
- `sips` goes before ImageMagick: at a load of 50 it took 0.2 to 0.7 s for a picture of a phone, and `magick` 0.7 to 1.05 s. Each start of `osascript` costs 0.1 to 0.6 s, so one asks for all that the clipboard holds.
- A program that ends with no word, as when the kits of a session change, begins again three times before the picture becomes its path.
- A clipboard of another name shows the real way with no touch on that of the person: `paste.mac(folder, "furb-try")`, filled by `NSPasteboard.pasteboardWithName` in `osascript -l JavaScript`.
- A wait counts the seconds of the clock, for all images of a message together. It counted its rounds, each with a program of its own: at a load of 200 half a minute took four, and the limit that ended it was told as an image that is lost.
- A window runs eight programs of kits at once, those of all kits together, and refuses the next one: with 24 pictures dropped one or two were told as failed and were gone. Only a `why` with `over` comes from `look.py` and ends a picture, and any other answer is asked again.
- What bounds a list of pictures leaves out what is on its way: of thirty dropped at once the first nine were never taken, and nothing said so. Eight are made light at a time.
- A name loses its brackets, since `]` ends it.
- Not proven by a check: a real clipboard (`try.py` has a stand-in for `osascript` and `wl-paste`, and that of macOS was played by hand), a terminal that sends nothing for a paste with an image alone, for which `ctrl+v` is there, and 1 MB through a slow `ssh`.
- A flow of `eye.py` keeps off this kit, since its programs reach outside, so `/view_image` is no command there: prove it by a scenario of `check.py`, such as `window:sees`.
- A film stands as at most 64 frames that `film.py` keeps as PNG (86; the animation of the terminal itself 60: it needs a new door in Rust, and not each terminal has it). It plays twice and again below the pointer (84; for ever 30: each frame draws the whole page). ffmpeg goes first, then macOS, then ImageMagick for a GIF.
- In `osascript -l JavaScript` `$.AVURLAsset` and `$.AVAssetImageGenerator` are undefined also after `ObjC.import('AVFoundation')`: `$.NSClassFromString('AVURLAsset')` gives them, and a `CGSize` is `{width, height}`. 64 frames took 25 s at a load of 260.
