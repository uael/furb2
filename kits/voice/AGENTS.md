# The kit voice: live talk from a phone

A number behind a way is its weight, and the skill `design` says how one is taken back.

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
| Whose voice it is | One person from the first word to the last: warm, a woman, with no accent in the language that he speaks. Marie of Voxtral for French, the first of `VOICES`, and only his choice on the page changes it. When she cannot speak she is asked again, and no other voice steps in | 92. She was chosen by ear, as perfect. `coral` of OpenAI (0): refused by ear. All of `VOICES` speak French, so who speaks another language needs a native voice there, chosen by ear too |
| How the phone reaches it | `tailscale serve` in the foreground, so nothing of it stays. Only the login that owns the machine may speak | 88. A setting of Tailscale that stays (40) |
| How he finds the page | `/voice` writes its address and a code for the camera, as text, so any window and any terminal shows it | 90. A part of the window (55): more code for the same text |
| What becomes of a lost connection | The page keeps each packet until the server has it, and sends it again. The server keeps the phone only as long as its connection, so an answer that nobody can hear waits in the log for his next call. A phone that said nothing for 12 s is gone too, and is there again with its next word over the same connection: its page saw no loss, so it never calls again, and he heard nothing more | 90. A phone that counts as there until 12 s of silence (30) reads the answer to nobody. To close the connection of one that was silent (75) makes him wait for a new one |
| When the machine starts again | The page answers once furb is opened | 80. A service of the system that opens it (0): ruled out |
| What another agent asks him | The server gives it to `voice` once, as a message about `question`, while he is in a call, with what `choose()` says of each answer. `voice` says it in his language, and gives his answer back to the server, which takes none before he spoke | 84. The text of the question read aloud as it stands (60): it can hold code, and another language. A hook of the agent that asks (55): it cannot know whether he is there |
| How he speaks to another session | `tell_session()` of `voice` runs `furb --in <session> ask`, which adds where and when he said it, and its end wakes `voice`. The other session hears it as a word of its owner, since it is one | 88. The name alone, by `furb --in`, which takes no name of a folder (50): `voice` asks for the list first, and he waits for one more reply. An ask by way of `main` (45): it writes his words anew |
| When an answer is late | After 30 s, then each time that he has waited three times as long, and only after 15 s in which nobody spoke. The server sees it in the log and tells `voice` by a message about `late`, with who works, on what and since when. What waits for his own decision alone is not late | 86. A fixed sentence that the server reads aloud (60): it knows neither his language nor what the work is called. A timer in `agent.py` (45): it cannot know whether he is there or speaks. Each minute (30): chatter. On 23 December he asked by himself after 3 and 4 minutes |
| Who gives a view | `voice` itself, at once, when he asks what it thinks. An idea goes on to whose work it is, and gets a view too when he asks for one. `try.py view` plays both with a real model | 88. The agent that works (30): he waits for it, and asked for the view of the one he talks with while the other one thinks |

`kits/voice/try.py` proves this with stand-ins, its `page` in two browsers, and its `real` and `view` with a real model, and it pays nothing for speech. What it
cannot show needs his yes, since each call of speech is paid, and his phone: that he is understood in a car, that the voice comes soon enough, that an
iPhone gives its microphone back after a call and a lock, and that Tailscale serves the page. An iPhone runs one VPN at a time, so another one turns
Tailscale off: ask about that first when the page finds no network. After such a talk, `voice/heard.jsonl` in the folder of
the session holds each piece with its `turn` and the quiet before it: set `FINISHED` in `voice.py` on that, and never on a feeling.

Refused: the live models of speech of OpenRouter (30), since they take no `keyterms`, lose the words of the work and bill silence. The live voice of Codex (0), which wants an API key.
Smart Turn hears the turn cut to 0.2 s after the last speech: with 0.8 s of quiet left it took far more pauses for an end. The voices of `say` on macOS sound finished in the middle
of a phrase, so they prove nothing on a pause. A page cannot listen while the phone is locked. When somebody needs that, a shell around the page declares sound in the background, as [Babel3](https://github.com/babel3-com/b3) does.
