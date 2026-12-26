# The kit voice: live talk from a phone

The server is one more client of the socket, so what is said stands in the log like what is typed, and the core and the other kits know nothing of it. `voice.py` is the server, `room.py` its link to furb, `ears.py` and `turn.py` what hears him, `who.py` whose voice it is, `page.html` the page, `app/` the iPhone app with an `AGENTS.md` of its own. A change of the page that he hears or sees goes into the app too.

| Question | Answer | Weight |
|---|---|---|
| Who answers | An agent of its own, `voice`, with no view and no decision: it hands his words to `main` by an ask with no await, and gives the answer a form for the ear | 88. The main agent (40): he waits while it works. Its own view (0): unchecked |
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
| What he hears of an answer that broke off | What still matters after his new words, said anew by `voice`. Of one in which the server ended the rest, by `left` | 92. Nothing (0): he missed it. All again (0): he refused it |
| What a new call hears of an answer in which he ended the last one | The rest of it by `left`, since the page threw its sound away. It calls with no epoch, and a line that comes back within one call keeps its own | 90. What the server had not sent yet (0): the sound that had left counted as heard, and the middle was gone |
| What he heard | What played by the clock, up to the last word of the phone | 86. What the phone acknowledged (30): it has it long before |
| When an answer waits | While he speaks, while a piece of his is not written down, and in the first second of a phone that is there again | 90. At once (0): it spoke into his sentence |
| When a new text of this kit runs | Between two calls, also when answers wait for the next one, or after `REST` with no word. `renews` compares with what stands behind the path of its start, since a landing leads a link elsewhere | 88. When nothing sounds (30): ten landings an hour are ten holes |
| What tells of work and of a late answer | A recorded hand that types, only once the daemon said that somebody works. Two soft notes after 30 s, then each time three times later | 92. A sentence (0): it is paid, tells nothing and holds up the answer |
| Whose voice it is, and how fast | The settings `voice` and `pace`, which the agent, the page and the app all set. Marie, the first of `VOICES`, is asked again when she cannot speak. `pace.py` makes the pace here, since no model of speech takes one | 92. Another voice steps in (0): refused by ear. Each phone keeps its own (30): the agent cannot change it |
| How the phone reaches it | `tailscale serve` in the foreground, for the login that owns the machine | 88. A setting that stays (40) |
| A lost connection | The page keeps each packet until the server has it. A phone that said nothing for 12 s is gone until its next word. What an older line gives late counts once and takes no call from a newer one | 90. It counts as there (30): the answer is read to nobody |
| What another agent asks him | The server gives it to `voice` once about `question`. One with a `state` is none | 84. Its text read aloud (60): it can hold code |
| News of the others | One message once the oldest is ten minutes old, when he is there again or beside his next words | 88. Each as it comes (35): it cuts in |
| What saves the start of the model | `in_call`: while a call stands a Claude Code waits ready for his next words, until 60 s without a phone | 88. From his first words on (70): the first answer of a call waits longest |
| The model | `opus/low`: its first `say()` came 0.8 s after the first byte, with no thought before it | 88. `sonnet/low` (60) thought each time, 2.3 s |

- WebKit takes only what plays through an `<audio>` out of what the microphone hears, so the voice is a media stream.
- Smart Turn hears the turn cut to 0.2 s after the last speech. The voices of `say` prove nothing on a pause.
- Never write to the store `.voice/kept.db` or move it while a server runs: it gave `file is not a database`.
- `/usr/local/bin/tailscale` of a Mac is a shell around the program, which a signal to it leaves alive: a server that begins ends the one before.
- Speech is paid, so a test takes the stand-ins of `try.py`, and only his phone shows an echo, a car, a call or a lock. `.voice/heard.jsonl` holds each piece with its `turn` and the quiet before it: set a bound on that and never on a feeling.
- A case about a wait goes on at the event that the server sends and counts no seconds of its own, since a busy Mac moves them.
- A change is with him once `curl -s http://127.0.0.1:7790/` holds a line that is new in it. A change of `voice.py` is there once the time of `.voice/open`, its last start, is later: `ps` tells the first one. A repair of `renews` never reaches the server that needs it, so end its Python once while no phone is there.
- `try.py NAME` waits for no place. In a clone at a long path, or at a load above 150, each case ends with `this never came: a session`, and a planted fault then counts as seen: play it at GitHub. It wants a furb at `target/debug/furb`, and a Mac for `say`.
- `try.py page` wants the browsers of the playwright in its head, by `playwright install chromium webkit` of that version.
- `page.evaluate` calls what an expression gives when that is a function, so a stand-in for one is written as `void (...)`.
