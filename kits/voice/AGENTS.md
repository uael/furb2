# The kit voice: live talk from a phone

The server is one more client of the socket, so what is said stands in the log like what is typed, and the core and the other kits know nothing of it. `voice.py` is the server, `room.py` its link to furb, `ears.py` and `turn.py` what hears him, `who.py` whose voice it is, `page.html` the page, `app/` the iPhone app with an `AGENTS.md` of its own. A change of the page that he hears or sees goes into the app too. `Site.live` in `voice.py` says what both speak.

| Question | Answer | Weight |
|---|---|---|
| Who answers | An agent of its own on a fast model, `voice`, which hands work to `main` by an ask that it does not await, and gives its own view at once | 88. The main agent (40): he waits while it works |
| What runs the server | A `bash` of that agent, and again after each end but an exit 0. `kits.voice.on` is the one switch | 90. A process of its own (60) outlives the kit |
| How a word of his enters | As a message to the room of `voice`, with what he did not hear in `about` | 88. An ask for each piece (55) answers one thought twice |
| When his turn ends | After 1.4 s of quiet when Smart Turn is over 0.97 and his words stop in no phrase, after 3.5 s when either says that he goes on, else after 2.2 s | 90. At once when the model is sure (45): he went on after 17 of 35 such pieces |
| Which answer goes first | The one to his last words. An older one waits behind it, 10 s at most | 88. As they come (30): he took it for the answer. For 45 s (0): a reply took 77 s, and he sat before a text that nobody read |
| What he hears of answers that came with no call open | All of the last hour, once he calls | 84. Only those to words that he spoke (0): what was written to the voice for him stood nowhere |
| Who takes a call that a phone holds | Another phone or page through Tailscale | 86. Whoever joins with `call=1` (0): a probe on this machine ended a call in the middle of an answer. Look with no `call`, or at a server of your own |
| What his next words do to a reply that said nothing yet | They end it, and the next one answers all | 85. Both answer (0): he read one thought twice |
| What a word of his does while the voice speaks | Any speech pauses it, a nod lets it go on, another word ends it. Near its first and last second and after a question a nod is an answer | 86. Each word ends it (40): who listens nods |
| Whose words count | His alone: a voice far from his with under half of his level goes nowhere, the page shows it, and a tap takes it. `FAR` and `FAINT` were never set on real voices | 85. By the voice alone (40): two came as near as his own |
| What counts as the voice itself, which a loudspeaker brings back | One run of more than two words that sounded as he began, and most of what was heard, of an answer that asked nothing. The page shows it, and a tap takes it | 88. How many of his words stand in the answer (0): his choice between two things that a question named went nowhere, and nothing said so. No filter (80): a page whose `<audio>` does not play hears itself |
| What he hears of an answer that broke off | Of one that he spoke over nothing more. Of one in which the server ended the rest, by `left` | 92. All again (0): it came into his next sentence, and he refused it |
| What a new call hears of an answer in which he ended the last one | The rest of it by `left`, since the page threw its sound away. It calls with no epoch, and a line that comes back within one call keeps its own | 90. What the server had not sent yet (0): the sound that had left counted as heard, and the middle was gone |
| What he heard | What played by the clock, up to the last word of the phone | 86. What the phone acknowledged (30): it has the sound long before |
| When an answer waits | While he speaks, while a piece of his is not written down, and in the first second of a phone that is there again | 90. At once (0): it spoke into his sentence |
| When a new text of this kit runs | Between two calls, also when answers wait for the next one, or after `REST` with no word. `renews` compares with what stands behind the path of its start, since a landing leads a link elsewhere | 88. When nothing sounds (30): ten landings an hour are ten holes |
| What tells of work and of a late answer | A recorded hand that types, only once the daemon said that somebody works. Two soft notes after 30 s, then each time three times later | 92. A sentence (0): it is paid, tells nothing and holds up the answer |
| Whose voice it is | Marie of Voxtral, the first of `VOICES`. She is asked again when she cannot speak | 92. Another voice steps in (0): refused by ear |
| How the phone reaches it | `tailscale serve` in the foreground, for the login that owns the machine | 88. A setting that stays (40) |
| A lost connection | The page keeps each packet until the server has it. A phone that said nothing for 12 s is gone, and is there with its next word. What an older line of it gives late counts once and takes the call from no newer one | 90. It counts as there (30): the answer is read to nobody |
| What another agent asks him | The server gives it to `voice` once, as a message about `question`. One with a `state` is no question | 84. Its text read aloud (60): it can hold code |
| News of the others | One message once the oldest is ten minutes old, when he is there again or beside his next words | 88. Each as it comes (35): it cuts in |
| What saves the start of the model | `in_call`: while a call stands a Claude Code waits ready for his next words, until 60 s without a phone | 88. From his first words on (70): the first answer of a call waits longest |
| The model | `opus/low`: its first `say()` came 0.8 s after the first byte, with no thought before it | 88. `sonnet/low` (60) thought each time, 2.3 s |

- WebKit takes only what plays through an `<audio>` out of what the microphone hears, so the voice is a media stream.
- Smart Turn hears the turn cut to 0.2 s after the last speech. With 0.8 s it takes far more pauses for an end. The voices of `say` prove nothing on a pause.
- Never open the store `.voice/kept.db` for writing or move it while a server runs: a second one gave `file is not a database`.
- `/usr/local/bin/tailscale` of a Mac is a shell around the program, so a signal to it leaves that one alive: a server that begins ends the one before.
- Speech is paid, so a test takes the stand-ins of `try.py`, and only his phone shows an echo, a car, a call or a lock. `.voice/heard.jsonl` holds each piece with its `turn` and the quiet before it: set a bound on that and never on a feeling.
- A case about a wait goes on at the event that the server sends and counts no seconds of its own, since a busy Mac moves them.
- A change is with him once `curl -s http://127.0.0.1:7790/` holds a line that is new in it. The files behind `.build` are new long before. The time of `.voice/open` is that of the last start: the program goes on in its own process, so `ps` tells the first one.
- To find where the seconds of an answer go, mark each step with its time, and play the text with the change beside the one without it at the same moment.
- `try.py NAME` waits for no place. Its clone stands at a short path, since a socket holds 104 letters: below a long one each case ends with `this never came: a session`. So it does at a load above 150, and a planted fault then counts as seen: play the case at GitHub. Put a furb at `target/debug/furb` there. The cases speak by `say`, so no other system plays them.
- `try.py page` wants the browsers of the playwright in its head, by `playwright install chromium webkit` of that version.
- A case of `page` that puts something in the place of a function of the browser writes `void (...)` around it: `page.evaluate` calls what an expression gives when that is a function, and the fault then names the stand-in.
