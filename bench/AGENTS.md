# bench

The same real tasks in furb and in other harnesses, on one model, judged by hidden tests. `cargo xtask compare` says each command, and the skill `measure` how to compare.

## What must hold
- **Each harness gets the same facts and no more**: the model, its effort, its window, its longest reply and that it sees images, by its own settings. The meter sets the model, the effort and the host on each call. Web search is off in each one that has it. All else stays as it ships.
- **The room is closed**: `walls` leaves a harness its meter, its room and its programs, and neither the network nor what the bench holds. A model on a subscription has one way out, `Door`, which leads to the hosts of its maker and writes down each other one that was asked for. The tasks and their solutions are public. With an open network goose laid the published solution over its clone in two tasks, claude fetched it in one, and pi read the hidden tests of a judge that ran beside it: all four counted as solved, and furb, which had looked for nothing, seemed to be the worst. A run without `closed` in its line is in no table.
- **A search of the whole disk ends in seconds.** With no network each harness ran `find /` for another copy of its library, up to ten minutes each and 4 cores together, and pi stood on httpx for its whole 1,800 s. So `walls` refuses to list the large folders. It names them by `literal`, since programs load from below them. A wall that refuses `/` itself ends each program at its start with signal 6.
- **Read how a run won before you count it**: search its last request in `bodies/` for what it fetched and which files outside of its room it read.
- **A harness is in the table or its row says what was tried.** `smoke` proves a new one for less than a cent, before a task costs six. Play it for each of a round after a change of `walls` too, and read each line: a round once began while the wall refused the program of pi, and four of its runs would have been judged as unsolved.
- **A run that the machine or the network ended is no run of its harness.** One of furb had no interpreter, asked no model and was judged 0 of 9. `broken` marks such a run in its line, no table counts it, and `play` begins it once more. One that did not start, or whose judge gave no verdict, is told as a fault and gets no line: repair its cause first.
- **The rate of furb is told twice**: as it was, and without the runs that a proven defect of furb ended, each named with it. `blame` writes that beside a run, and proven means a case or a landing that shows the defect. A guess stays in the first rate.
- **A server of ChatGPT names no type of what it sends**, and Pi and oppi send what they ask as zstd. The meter gives each answer as `text/event-stream` and unpacks what comes: without that three harnesses failed their smoke by a fault of the meter.
- **Copy the build before a round**: `cp -cR target/builds/<commit>` into `v2/` of the store, and name it by `--furb`, `--root` and `--label`. The folder of a build goes when nobody runs it.
- What stands in `runs.jsonl` over all labels and tasks together is no table: each harness played other tasks and another number of times. Compare the means of each task.

## Traps of the harnesses
| Harness | What is so |
|---|---|
| Bionic | The agent of LM Studio. Its server without a window, `llmster`, has a build for macOS, though the public board names Linux alone. It takes a task only at its door `/beta/agent/launch`, which a setting opens: `launch` does that. It finds its folder by `~/.lmstudio-home-pointer` |
| Hermes | Its wheel is refused outside of Nix, so it runs from its repository by `uv sync --frozen --python 3.14`. `hermes chat` starts a gateway of its own and gives up after 90 s: at a load of 45 that gateway took longer, and no call had been made. Only a provider of `custom_providers`, asked for as `custom:<name>`, may ask by `codex_responses`: with a plain `custom` it says 404. The gateway leaves the process group and ends by itself 600 s later |
| goose | With an address of its own it asks `/chat/completions` of each model whose name it does not know, unless `base_path` of its provider ends with `responses` |
| oppi | Pi 1.2.0 from its own lock with one extension, and not the Pi of this machine |
| furb-land | `furb prompt` with a provider of `config.json`. It asks for its reply as plain text. In one of two smokes it answered before the work was done. With a login of ChatGPT and no `codex.models.json` beside it, it asks `claude` instead, waits for ever and says nothing |

## The public board
The [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard) gives the mean share of solved tasks over Terminal-Bench 2.1 and DeepSWE 1.1, three tries of each, for one open model at one effort, with what each task cost and took. It plays in containers of Linux, and DeepSWE with no network. Two harnesses whose difference may be 0 share a rank. Its `docs/harness-settings.md` says what each one got.
- **It is the measure for few runs.** The five tasks of `flash` are of its DeepSWE, with the same model, effort and hosts, so `board.json` holds 75 tries of each: 25 harnesses solve 60 of 100 there, from 28 on updo to 88 on ts-pattern. `table` says how many a middling harness would have solved in the place of furb. That tells more than any pair of harnesses played here.
- **Its order means little on five tasks.** goose has 3 of 15 on these and 61 of 100 on all 108. So an order from here is no order of harnesses.
- **furb has no place there** until it plays all 195 tasks, three times each, in containers: about 35 dollars for one model by what the others cost. Nothing of furb is sent there without the word of the owner.
- **Play first the tasks whose server the judge calls after the harness ended**, such as `kv-store-grpc`, `pypi-server` and `hf-model-inference`. `furb run` ends what its commands left running, so it loses them, and that reads as a weak model.

## What the hidden tests caught
When known cases are missing, compare the versions of the test tools first: pytest 9 names a case of bytes in another way than pytest 8, which lost 192 of 979 cases of one task.

Read `judge.txt` of a run in the store before you say why it failed. Until now each one was a sentence of the task that the model had not followed to its edge.

| Task | What was missed | By whom |
|---|---|---|
| httpx | The response is closed after a whole read, and stays open when a line in the middle is wrong | furb, fx, opencode |
| updo | A default is filled in where the program uses it, and the loaded config still shows 0 | furb, claude, fx, goose, pi |
| updo | A target with one own field of a policy inherits none of the others | furb |
| updo | The check that ends an outage counts as the first slow one | furb |
| awilix | A scope that is initialized first also initializes what its parent holds | furb, claude and pi, on Sonnet |
