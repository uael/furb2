# The kit codex: a subscription of ChatGPT answers

What holds for each provider of models stands in the skill `design-providers`.

- The source of truth for each address, header and field is the program codex, which is open: https://github.com/openai/codex, `codex-rs/backend-client` for limits and resets and `codex-rs/protocol/src/models.rs` for the parts of a message.
- `/backend-api/wham/rate-limit-reset-credits` gives each free reset with `status` and `expires_at`, and `available` is the status of one that he can still use. Only the count stands in `/wham/usage`. codex.py asks it once an hour, after a reply said `done`. `.../consume` uses one up: furb never asks that, since the person presses each reset himself.
- To ask the real server something, import `codex.py` in a script and take `credential(FILE)` and `heads(held)`. Print the keys of an answer with each id and mail left out.
- An image that a line names goes in as `input_image`. `IMAGE` stands in the programs of claude, openai and codex alike, since each runs alone, so change all three together.
- The foot of the window became a `row`, and from then on `window.py` showed no limit, with no fault anywhere. `foot` in `try.py` holds that now, on a row that it builds by hand: when `hints` of `window/window.py` changes, look at an image too. A scene of `check/window.py` has this kit off, so write `kits.codex.on = true` into its `furb.toml` first, or the image shows nothing of it.
- A row of the side has 15 columns for a note beside a name of 5 letters, since the side is 34 wide below 140 columns: count "until Thu 03:00" before you write a longer one.
