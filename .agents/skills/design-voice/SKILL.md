---
name: design-voice
description: Use before you change or judge kits/voice or kits/dictation: when a person has finished to speak, what he heard, a lost connection, the models of speech, or the words that are misheard.
---
# Decisions: live talk and dictation

How a decision is taken stands in `design`.

## Live talk

The kit `voice` lets a person talk with a session from his phone. The core and the other kits know nothing of it: its server is one more client of the
socket, so what is said stands in the log like what is typed.

| Question | Answer | Weight |
|---|---|---|
| Who answers | An agent of its own on a fast model, `voice`, which hands work to `main` by an ask that it does not await | 88. The main agent (40): he waits while it works |
| What runs the server | A `bash` of that agent, begun by a hook, and again after each end but an exit 0. `kits.voice.on` is the one switch, and all of it goes with the kit | 90. A process of its own (60) outlives the kit |
| How a word of his enters | As a message to the room of `voice`, with what he did not hear in `about` | 88. An ask for each piece (55) answers one thought twice |
| When his turn ends | At once, after 0.8 s of quiet, when the model Smart Turn finds by his voice that he finished (over 0.97) and his words do not stop in the middle of a phrase. Else after 1.8 s, or 2.5 s when either says that he goes on. It runs on this machine, and until it is loaded the quiet and the words decide | 88. The quiet and the words alone (75) wait one second more each time. The model alone (45) cut 5 of 98 French pauses. `heard.jsonl` keeps what it found for each of his pauses, to set the bound on them |
| What he heard | What played by the clock. The phone has the sound long before that | 86. What the phone acknowledged (30) loses what he cut |
| Where words stand before the log has them | On the disk of the phone, then in one SQLite file of the session. A sound becomes a message in one transaction | 88. Files (60) |
| When a sound of work comes | Only after the daemon answered just then that an agent thinks or works for him | 92. A timer (5) sounds also when all stands still |
| What that sound is | A recording of a hand that types, in runs with a rest between them | 90. A plain tone (0): it was refused, since it says nothing of work |
| How the voice plays | As a media stream through an `<audio>`, since WebKit takes only that out of what the microphone hears | 86. Straight from Web Audio (40): the phone can hear the voice and take it for him |
| How the phone reaches it | `tailscale serve` in the foreground, so nothing of it stays. Only the login that owns the machine may speak | 88. A setting of Tailscale that stays (40) |
| How he finds the page | `/voice` writes its address and a code for the camera, as text, so any window and any terminal shows it | 90. A part of the window (55): more code for the same text |
| What becomes of a lost connection | The page keeps each packet until the server has it, and sends it again. The server keeps the phone only as long as its connection, so an answer that nobody can hear waits in the log for his next call | 90. A phone that counts as there until 12 s of silence (30) reads the answer to nobody |
| When the machine starts again | The page answers once furb is opened | 80. A service of the system that opens it (0): ruled out |
| What another agent asks him | The server gives it to `voice` once, as a message about `question`, while he is in a call, with what `choose()` says of each answer. `voice` says it in his language, and gives his answer back to the server, which takes none before he spoke | 84. The text of the question read aloud as it stands (60): it can hold code, and another language. A hook of the agent that asks (55): it cannot know whether he is there |

`kits/voice/try.py` proves this with stand-ins, its `page` in two browsers and its `real` with a real model, and it pays nothing for speech. What it
cannot show needs his yes, since each call of speech is paid, and his phone: that he is understood in a car, that the voice comes soon enough, that an
iPhone gives its microphone back after a call and a lock, and that Tailscale serves the page. After such a talk, `voice/heard.jsonl` in the folder of
the session holds each piece with its `turn` and the quiet before it: set `FINISHED` in `voice.py` on that, and never on a feeling.

## Dictation

Dictation is a kit on that door. The release of a key ends what a held space bar began, and a terminal that tells no release gets one press
to begin and one to end. The sound goes to the disk first, so a kill or a lost network loses no word. The models of OpenRouter write it, and
`local` alone turns on the speech of this Mac (86, model names in its place 70): Whisper turbo (84, Qwen 64, Cohere 55, none 45), which loads
at a press and ends after a rest (85), since it would hold memory all day. Each wait for it has a bound and says what is missing. macOS can
forget how the model fits the Mac, as after its disk ran full: a start that takes seconds then took 11 minutes. So each start that lasts past
3 s is told to who speaks (90, only the first one 0, a model that never leaves the memory 30).

Whisper goes on in the way of the text before. So it reads the names of the work, then one sentence in French and English with the words of this
craft (90, the sentence first 84, a list of both 60). Over 24 clips of synthetic voices that took the wrong words from 20.8 % to 12.8 % and the
right terms from 41 % to 62 %, and to 16.0 % and 60 % with the names that the kit found by itself. A short list of what a model writes in the
place of a word of the craft mends more (82, a match by sound 60, the language model of macOS 30, since it translates unasked and invents).
macOS keeps one translation model for each strategy and can hold one of them alone, so the kit tries the exact one, then the other.
