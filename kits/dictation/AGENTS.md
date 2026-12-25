# The kit dictation

Dictation is a program that the window starts beside it, where the microphone of the person is. A terminal that tells no release gets one press to begin and one to end. The sound goes to the memory and at once to the disk, so neither a kill, a lost network nor a full disk loses a word (90, to the disk alone 0: once it was full, all that he said after that was gone, and nothing told him). What the disk did not take is tried again with each piece of sound. The models of OpenRouter write it, and
`local` alone turns on the speech of this Mac (86, model names in its place 70): Whisper turbo (84, Qwen 64, Cohere 55, none 45), which loads
at a press and ends after a rest (85), since it would hold memory all day. Each wait for it has a bound and says what is missing. macOS can
forget how the model fits the Mac, as after its disk ran full: a start that takes seconds then took 11 minutes. So each start that lasts past
3 s is told to who speaks (90, only the first one 0, a model that never leaves the memory 30).

Whisper goes on in the way of the text before. So it reads the names of the work, then one sentence in French and English with the words of this
craft (90, the sentence first 84, a list of both 60). Over 24 clips of synthetic voices that took the wrong words from 20.8 % to 12.8 % and the
right terms from 41 % to 62 %, and to 16.0 % and 60 % with the names that the kit found by itself. A short list of what a model writes in the
place of a word of the craft mends more (82, a match by sound 60, the language model of macOS 30, since it translates unasked and invents).
macOS keeps one translation model for each strategy and can hold one of them alone, so the kit tries the exact one, then the other.

With no key a held bar still types its spaces, and a line under the input says what is missing, with a press that signs him in by `/openrouter_login` and one that opens `local`
(88, a line of the foot that always stands 45, since who never dictates would read it for ever, nothing until ctrl+space 20, since who holds the bar would read nothing). A hold in the first moment is answered once
hear.py knows what is missing.

The first hold dictates since the terminal is asked whether it tells the release of a key (90, to know it from the first key that goes up 0: that bar typed spaces, and to take fast repeats for a hold 70: it
hears 0.5 s late). A bar that is down since before furb could hear, as after a kill, begins with its next repeat, and the spaces that it typed go away then.
A bar is held once the terminal repeated it twice and 0.4 s went by (90, 0.25 s alone 0: on a busy machine each release came late, so the spaces that he typed were taken for a hold and went away). When a hold of under a second brought no word, the space comes back at its place (88, to leave it out 20: he types on and finds two words as one). The microphone opens at the second repeat, before the bar counts as held, some 0.3 s after the press on a Mac with a short delay (88, after 0.12 s with no repeat 0: who typed on the Mac and went on from his phone in the same window opened the microphone of the Mac by his first space, since the last sign before it had gone up).
A bar that nothing repeats is never held (92, held after 0.9 s 0: one window is typed in from a Mac and from a phone, whose keyboard tells no release and repeats nothing, so each space before a short pause began to listen, with the microphone of the Mac). It counts as up after 0.9 s, and a terminal that repeats nothing has ctrl+space.
Whether the keyboard in use tells releases is known from the last sign that he typed: while that one did not go up, a space only types, opens no microphone, and a second one is a second space (90, to ask the terminal alone 0: it says yes for the Mac and for the phone in the same window).
A release can be lost on a Mac too. So the next sign that he types ends a take that he did not see, and of one that he saw his words are written, or the space comes back when he said nothing (90, to wait for the release 0: such a take kept his message from going for four minutes, to open none before the bar counts as held 40, since that cuts more of the first word). Enter waits for words that he spoke 8 s and a fifth of their length, then the message goes without them and he reads so (86, for ever 0). Each state that holds his enter has an end that needs no event from outside.
While a view is open the bar goes to dictation first, and to the view only once it went up again (88, to type it there and take it back 40, since a view can act on it). The row of the take lies over the last
row of the view (86, the foot itself 0, since each view wraps it later than this kit), and says the last words, since the input is behind the view. A question of the window keeps its enter and esc.
A press on the language opens a list (84, the next of a few at each press 75, since nobody finds a language that is not among them), and what he said since the bar went down is written in it too.

What goes without its words, by esc or by enter, stays as one group for `/dictate back`, and the next one brings the group before it (90, the last take alone 0: of three that waited for the network two were gone).
How loud he speaks is told by the 40 loudest pieces (88, a share of all that was heard 0: it sank to the level of the room after minutes of silence, and each noise there was then sent to a model).

Keys, a chair or a quiet room are no words (90, to send nothing with no voice in it 0: a whisper has none either). `spoken` looks for the swing of a throat. Without it the model gets no text of before and no glossary, since it wrote those as his words, and what it describes in brackets is taken out.

`uv run -q --no-project --python 3.13 kits/dictation/try.py NAME` plays one case with no planted fault and no place, in 10 to 25 s. Look for what the foot says beside a list after the first message, since the first page has its own foot. For its faults name two cases, or none.
- `cargo xtask try` ends a command after 60 s, so play one case in it, and all of them in a copy of the tree. That copy is a `git clone --shared` with a furb in it, named by `FURB`, `FURB_BIN` and `FURB_ROOT`: from `git archive` each case ends at its first import, since the checks ask git for their place.
- One window is typed in from a Mac and from a phone. `keys()` types as a Mac, with the release of the last sign, and `w.type()` as a phone, with none. Play one after the other too, as `both`: a person was told that a space from a phone never opens the microphone, on a case that typed as a phone alone, and it did after a word from the Mac. What is open for less than a second is seen by `watched()` and not between two looks at the window: on a busy machine that missed it in one of two runs.
- A foot that the window has not drawn anew yet still says "dictates": under load `done()` went on before his words were heard. Wait first for what only the new state draws, as "let go".
- After a kill of the window hear.py hears on until the next one takes the sound, 10 s at most, so the words between the two are not lost.
- To hear what Claude Code writes of a recording, start it by `sandbox-exec` with `(deny file-map-executable (regex #"[.]node$"))`: then it takes `rec` of the `PATH`, which can be a stand-in that plays the file. Give it `--tools ""` and hold the key by spaces each 30 ms: with `tap` it sends the words to a model by itself, which then worked in the folder of a person. A gap in the spaces begins a second recording, so count the starts of `rec` and play such a one again.
- Where nobody ever dictated, hear.py says whether he can and ends, and the first press brings it back (88, it stands beside each window 0: 42 MB for who never speaks, to begin it at a held bar alone 60: the foot could not say whether it would work). `used` in its folder says that somebody did, and from then on it stands ready with each window, so no hold is slower.
