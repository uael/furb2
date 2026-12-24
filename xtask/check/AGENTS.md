# check: the proofs

Load the skill `testing` before you write one, and `design-work` before you change when one runs.

## What a check is

- One file here, or a `try.py` of a kit. Its head says when it runs, what it reads and whether it needs a build, as `xtask/check/all.py` explains. No list names it.
- The `try.py` of a kit says `when = "change"` as soon as it ends within some 15 s at a load of 40, since one that says `after` is heard of up to an hour after the landing that broke it. Its cases wait for the disk and use little of the processor, so play them side by side: 45 s became 8 to 25.
- Each has a control that must fail, planted at each run, and says that it saw it. The planted fault of a scenario is `cargo xtask check 'window:NAME!'`.
- A fault that a session met gets `xtask/check/cases/<name>.py` with one function of that name, of 9 letters at most since a socket stands below it, and its cause a line in `xtask/check/lessons.toml`. `law`, `json`, `os` and `time` are bound there.
- A check starts what it needs with a `stdin` of its own, gives its folder to `goes()` of `xtask/check/kills.py`, and writes below `TMP` there. Then a stop ends all that runs in it, and Spotlight reads none of it.
- It drops the names that git gives a hook, such as `GIT_DIR`, before it makes a repository, and each `FURB...` before it plays `orders.py` elsewhere.
- What a landing starts runs on the `python3` of macOS, 3.9: play `/usr/bin/python3 -m py_compile <file>`. An exit code on which a program acts is one that Python never gives by itself, such as 3.
- A planted fault plays only the part whose law must see it: give each part a start of its own, and each fault its part. Twenty plays that each went through all of an install did not end in 119 s at a load of 300, and as five parts they took 51 s at one of 100 to 270.
- What looks at all processes again and again, by `ps` or `lsof`, lets its pause grow, and asks once for all that it seeks. 24 programs that asked in a loop slowed each other until one `ps` took 34 s and the window of a person stood still.

## How to play one

- First alone, by its shortest case, such as a part of `placed.py` or `bypath.py` by its name, which waits for no place, and with a timeout of 120, since that goes before what is longer. Then one or two cases to each `cargo xtask try`, all side by side: a command of a try ends after 60 s with all that it started, so five plays behind one wait gave no verdict after 19 minutes. The build before it counts to the timeout of the call: 120 s cut two of five, and at a load of 300 one took 577 s.
- `cargo xtask check` takes one `kit:NAME`: several at once go to one run that finds no such kit. Under a load above 25 a large kit passes its 30 s: `uv run -q --no-project -p 3.14 xtask/check/kit.py NAME --walks 20` has no such bound.
- `home()` is the tree that holds `.git`, so a clone finds no `target/ready` there and a window "ended by itself" at its start: give the program by its whole path.
- One that needs packages, as `pyte`, runs by `cargo xtask check NAME`, also behind `cargo xtask try <paths> --`.
- In the shared tree a line that somebody writes at that moment ends your sessions at their start, and the check says "too slow". Ask the session for `{"halted"`, or play it by `cargo xtask try <your paths> -- <command>`, whose first word is a program: `env NAME=.. ` or `sh -c '..'` stands before anything else. In a clone below a long path a socket fails.
- A run of minutes plays a whole copy below `target/`, `cp -RL target/ready target/<name>`, as `FURB_ROOT` too, since each landing moves that link. Make that copy anew before each long run: with a program of some hours before, 50 of 209 cases of `breaks.py` broke, nearly all for a word that it did not know. To prove what landed, give `FURB=$PWD/target/ready/furb`.
- A play of `ready.py` on a mend names each open file of it in the `try`, not `ready.py` alone: two runs of a real model on the old text looked like a mend that does not help.
- For a draft in Rust and Python take the furb that `cargo xtask try <paths> -- sh -c 'rm -f <place>/furb; cp "$FURB" <place>/furb'` builds by itself. With `cargo build` in that line it built all twice, and the second one ran out of its 60 s. Remove the older copy first, and never write over it: macOS remembers the signature of a file by its place on the disk and ends the new one with `Killed: 9`, which a check tells as `the window ended before ..`. A clone with the draft over it then plays each edit of Python with it as `FURB` and `FURB_BIN`, with no build.
- Take the files of a draft from `git show main:FILE`, and never from the tree: there a file holds the open edits of others. One brought an import of a file that was not on main, so its check fell after 1,075 s of waiting, and the next merge took it for newer than main and would have taken out what landed since.
- A draft that waits for a place grows old: `host.rs` changed on main three times in one wait of 15 minutes, and the landing refuses what takes out such a change. Merge it onto the main of that moment, by `git merge-file` over the commit from which it was made, as the first part of the command that waits, and put the result into a new folder: the birth of the folder is the moment from which main is compared, so a draft that was merged in its place is refused with `nothing moved`.
- A draft in Rust needs a place for two commands alone, its clippy and its build with all planted faults of its cases in one program: `breaks.py` with one to three cases takes none, played in a clone with the draft over it, but a shell loop or a pipe around it counts as another command and waited 12 minutes. Four drafts with a place for each case waited 12 minutes for each. Compile first: two of them met their first error after such a wait. Keep the program of that build, `cargo xtask try <paths> --over DRAFT -- sh -c 'cp "$FURB" KEPT'` with a timeout of 1000, and play each case by `FURB=KEPT cargo xtask try --over DRAFT -- python3 xtask/check/breaks.py NAME`: words that name `crates/` wait for a place, so what others have open there goes into DRAFT as files. A try ends each command after 60 s, and at a load of 150 seven cases of sixteen were cut there, so play them in a clone of your own at a short path, `git clone --shared . <a short path>` with DRAFT over it, as `FURB=KEPT FURB_BIN=KEPT python3 xtask/check/breaks.py CASE`: that has no such end and no place. So with a test of a crate that is red only sometimes: copy its program out of one try, by `cargo nextest list -p CRATE --list-type binaries-only --message-format json`, and play it a hundred times by `xargs -P 4`.
- That a new case fails without your change: `cargo xtask try xtask/check/cases/NAME.py -- env FURB=$PWD/target/ready/furb python3 xtask/check/breaks.py NAME`. `breaks.py` plays the tree that it stands in, whatever `FURB_ROOT` says, so in the shared tree the control holds and proves nothing.
- A load says nothing of the processor: `top -l 2 -n 0` and `cargo xtask cores` do. macOS examines each new program at its first start, a new script of three lines too (0.3 s against 7 ms), so stand-ins are links to one file by `os.link`, and no first run after a build is measured.
- `cargo xtask check` plays a `try.py` with the Python of uv, and by hand `python3` is that of macOS, each with an SQLite of its own, so a planted fault can show in one alone. Play it by `uv run -q --no-project <file>` too.
- A shell that waits by `pgrep -f WORDS` for another command to end finds itself, since it holds these words, and waits for ever. In furb the words of a build in a `grep` also make the look a heavy command, which waited 10 minutes for a place: write `carg[o]`.
- A sign that a probe waits for on the window of a real session is sought where it stands, as in the first two rows or above the input, and never in the whole screen: somebody had written `Loading the session` in the room, so one probe waited 121 s and told a fault that was none, and another measured each start of the window ten times too long.
- The first `git` or `/usr/bin/python3` of a new `HOME` takes 0.2 to 0.8 s on macOS, since the tools of Xcode look there for their license.
- `placed.py` and `bypath.py` hold on Linux too, where a `cp` of their own leaves out `-c`: one or two parts for each command on another machine took 13 to 28 s there, and 395 s on a Mac at a load of 300, which they made slower for all. A process whose parent was killed stays there as a zombie that `os.kill(pid, 0)` still finds, so ask `ps -o stat=` whether it runs.
- A program of yours in `$TMPDIR` has no name of the standard library: Python looks beside the program first, so a `queue.py` there ran in place of the real one.
- Who works at this machine keeps his pointer, his keys and the front of his screen: send none through the system.

Before you write or repair one that opens a session of furb, read `xtask/check/cases/AGENTS.md`, and for one that opens a window `xtask/check/scenes/AGENTS.md`, also outside of these folders.

## What makes a verdict wrong

- A verdict that is sought as a word is also found in its opposite: `"landed" in said` took `not landed` for a landing, and a person read that his wish was done. Compare the whole first word or the exit code. The check that proved the wish held without the change too: see it fail on main before it proves anything.
- A bound on time that each step must keep fails by the load: `settings.py` stopped at one change of nineteen that took over its second. Give each step 20 s to come at all, and hold the middle one of all to the bound, as `soon()` there. A bound on memory stands in the middle of what is measured with the fault and without: 420 MB failed at 430 to 470 with nothing wrong, where the fault takes 773.
- A stand-in of a session answers each line in the form that `crates/furb-protocol/src/lib.rs` gives. One that answers a look with no value is asked anew at each frame.
- A check also plays with `FURB_ROOT` at a copy of a build, which is no repository: ask git from the folder of the check itself, `pathlib.Path(__file__).resolve().parents[2]`, and never from that root.
- A law that nothing needless comes waits for some rounds of who would send it before the next news is made, or both come as one: a watcher that told each new time was `NOT SEEN`.
- `breaks.py NAME NAME` begins both in one folder and breaks both. Play one case several times by `&` and `wait`, each as a command of its own.
- A planted fault that shows at a moment of the clock is over before a busy machine looks: let it come and go for as long as the check looks.
- A planted fault that takes the last use of a name away ends the build, since a warning is an error there, and looks red: read why it was red before you call it seen.
- A planted fault that acts once names the state in which it acts. Of two runs that wait for each other, the one that ends or fails lets the other go.
- A change of the text of another file splits it at the words that it needs, so it fails once they are gone.
- What a check needs of the Rust, such as the tables of a log, stands in a file that the crate takes by `include_str!` and the check reads.
- Faults go into a list that the check hands on, and an exception joins it. What it reports is told by the function that judged.
- A process of a `Pool` that dies while it reads its task is lost with that task, and the pool waits for ever. The check then says "too slow", and the real fault stands far above in `target/xtask/NAME.log`: read that before you blame the load.
- What ends a play in a `finally` raises nothing itself, or it hides the fault.
- A play that keeps each output in a file takes away those of before first: a run that ended at its clippy left the `no fault` of an older one in the file of the next step, and a law that had never held was called green, with two planted faults played on it.
- A state that is short is written down by a stand-in of the program that makes it, as `rm` in `xtask/check/placed.py`: a reader that looks now and then misses it.
- A folder that a batch of `xtask/check/teach.py` plays or waits for is written no more: a new `--text` gets a new folder.
- One `lessons.py --plant` at a time: all of them share one clone, and two at once break each other with words on a build or a file that is missing.
- A new check of a landing is played ten times at a load of 40 too.
- Tests of a crate are the programs of `FURB_TESTS`, as in `xtask/check/counts.py`: `cargo test` waits while anybody builds.
- A program that is sought at several places can be an old one: `target/release/furb` of the main folder was from before a move, stood first in the list of a `try.py`, and its case told of a text that was gone. Name the program by `FURB`, or take the newest.
