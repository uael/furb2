# The kit dictation

Dictation is a program that the window starts beside it, where the microphone of the person is. The sound goes to the memory and at once to the disk, so neither a kill, a lost network nor a full disk loses a word (90, to the disk alone 0: once it was full, all that he said after that was gone). The models of OpenRouter write it, and `local` alone turns on the speech of this Mac (86, model names in its place 70): Whisper turbo (84, Qwen 64, Cohere 55), which loads at a press and ends after a rest (85), since it would hold memory all day. macOS can forget how the model fits the Mac, and a start of seconds then took 11 minutes: each one past 3 s is told to who speaks (90).

Whisper goes on in the way of the text before. So it reads the names of the work, then one sentence in French and English with the words of this craft (90, the sentence first 84, a list of both 60): over 24 clips the wrong words went from 20.8 % to 12.8 %. A short list of what a model writes in the place of a word of the craft mends more (82, a match by sound 60, the language model of macOS 30, since it translates unasked and invents). macOS can hold one translation model alone, so the kit tries the exact strategy, then the other.

With no key a held bar still types its spaces, and a line under the input says what is missing, with a press that signs him in and one that opens `local` (88, a line of the foot that always stands 45, nothing until ctrl+space 20).

## When a bar is held

- The terminal is asked whether it tells the release of a key (90, to know it from the first key that goes up 0: that bar typed spaces). One that tells none gets ctrl+space, one press to begin and one to end.
- Held means that the terminal repeated it twice and 0.4 s went by (90, 0.25 s alone 0: on a busy machine each release came late). When a hold brought no word, the space comes back behind the word before it (88, only after one of under a second 40: a busy machine hears each release late). The microphone opens at the second repeat, before the bar counts as held (88, after 0.12 s with no repeat 0: a space from his phone opened the microphone of the Mac).
- A bar that nothing repeats is never held (92, after 0.9 s 0: a phone in the same window tells no release and repeats nothing). While the last sign that he typed did not go up, a space only types (90, to ask the terminal alone 0: it says yes for the Mac and for the phone).
- A release can be lost. So the next sign that he types ends a take that he did not see, and of one that he saw his words are written, or the space comes back (90, to wait for the release 0: such a take kept his message from going for four minutes).
- Enter waits for words that he spoke, and the message goes by itself once they stand (90, a second enter 40), unless he presses anything else before. After 8 s and a fifth of their length a second enter sends it without them and he reads so (86, for ever 0). Each state that holds his enter has an end that needs no event from outside.
- While a view is open the bar goes to dictation first, and to the view only once it went up again (88, to type it there and take it back 40). The row of the take lies over the last row of the view (86, the foot itself 0), and says the last words, since the input is behind the view. A question of the window keeps its enter and esc.
- What goes without its words, by esc or by enter, stays as one group for `/dictate back`, and the next one brings the group before it (90, the last take alone 0).
- How loud he speaks is told by the 40 loudest pieces (88, a share of all that was heard 0: it sank to the level of the room). Keys, a chair or a quiet room are no words (90, to send nothing with no voice in it 0: a whisper has none either): `spoken` looks for the swing of a throat, and without it the model gets no text of before and no glossary, since it wrote those as his words.
- Where nobody ever dictated, hear.py says whether he can and ends, and the first press brings it back (88, it stands beside each window 0: 42 MB for who never speaks).

## Play it

`uv run -q --no-project --python 3.13 kits/dictation/try.py NAME` plays one case with no planted fault and no place, in 10 to 25 s. For its faults name two cases, or none.
- Play all in a `git clone --shared` with a furb in it, named by `FURB`, `FURB_BIN` and `FURB_ROOT`: from `git archive` each case ends at its first import.
- `keys()` types as a Mac, with the release of the last sign, and `w.type()` as a phone, with none. Play one after the other too, as `both`: he types from both in one window.
- What is open for less than a second is seen by `watched()` and not between two looks. A foot that is not drawn anew still says "dictates": wait first for what only the new state draws, as "let go". `heard` stands in "no voice was heard" too.
- After a kill of the window hear.py hears on until the next one takes the sound, 10 s at most.
- To hear what Claude Code writes of a recording, start it by `sandbox-exec` with `(deny file-map-executable (regex #"[.]node$"))`: then it takes `rec` of the `PATH`, which can be a stand-in that plays the file. Give it `--tools ""` and hold the key by spaces each 30 ms: with `tap` it sends the words to a model by itself. A gap in the spaces begins a second recording, so count the starts of `rec`.
