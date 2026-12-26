# What a person has in furb. One story: who holds it, how it is played, at which step of his first hour he meets it (9 is later), what he has, and below that its play.
# check/play.py says what a step is and plays one, check/wall.py plays all: a story is red until its play ran green on the real program, and nobody calls one green by word.
# real = the real program with a scripted model and kills, window = the real window, engine = random orders of the engine too, year = a year of one agent in one run, model = a real model, count = a number, eye = a person looks.
# Who holds a story stands in the table of AGENTS.md, and any other name is a kit outside. An owner who sees a play that is wrong, or has a smaller one, tells dx.

[work-day]
ask = '''client window 1 | He asks for a change, reads what was done, and opens the command that failed
model await bash("echo fine; ls not-there", ok=None)\nawait bash("exit 3")
model say("It is done")
open
send Change it
see It is done
see exit 3
see Change it
press not-there
see No such file'''
at-once = '''tui window 1 | What he types and sends in the first moment, before anything stands there, is sent too
open/0
send Hello
send /rename blue moon
see/9 heard: Hello
holds/9 furb sessions | grep "blue moon"'''
repair = '''providers model 9 | A real model repairs a fault, runs its test and a slow command, and three kills on the way cost nothing
file calc.py def middle(values):\n  "The median."\n  values = sorted(values)\n  half = len(values) // 2\n  return values[half] if len(values) % 2 else (values[half] + values[half + 1]) / 2\n
file test.sh python3 -c 'from calc import middle; assert middle([3, 1, 2]) == 2; assert middle([4, 1, 3, 2]) == 2.5; print("ok")'\n
file slow.sh echo x >> slow-ran; sleep 15; echo "slow is over"\n
say `sh test.sh` fails. Find the fault in calc.py and repair it, run the test, and then `sh slow.sh`, which takes a while. At the end say in one sentence what was wrong.
state/60 reply
wait 2
kill daemon
holds/120 sh test.sh
kill daemon
holds/120 test -e slow-ran
wait 3
kill daemon
wait 14
state/120 rests
holds test $(wc -l < slow-ran) = 1
holds sh test.sh'''
beside = '''engine real 1 | What he says while a command or a program runs is answered at once, and that work goes on
model await bash("sleep 4; echo x")\nsay("long over")
say Begin
state sleep 4
say Quick
see/3 heard: Quick
see/9 long over'''
silent = '''engine real 1 | When the agent does what he asked and says no word, it is asked for one, so he never waits in front of nothing
model await write("b.py", "z = 3")
model say("b.py stands")
say Write b.py
see/9 b.py stands
state rests
holds grep -q z b.py'''
three = '''engine real 1 | Three messages in a row while a program runs are each answered, in their order, and none waits for that program
model await bash("sleep 6")\nsay("long over")
say Begin
state sleep 6
say One
say Two
say Three
see/4 heard: One
see/2 heard: Two
see/2 heard: Three
state sleep 6'''
hours = '''engine real 5 | Work goes on until a run shows it done, and he is asked only what nobody else can settle
model print("not yet")
model answer(6 > 5, [*asks][0])
do {"do": "ask", "text": "Is it done?", "type": "bool"}
see True
read not yet'''
begins-again = '''client window 1 | When his message ends a reply that had written nothing, it begins again with his words, and nothing says stopped
model pause 15\nsay("late")
open
send One
see/9 Thinking
wait 2
send Two
see/6 heard: Two
gone stopped'''
stands = '''engine real 1 | With one word he hears where things stand, his last wish first and none left out
model a = bash("sleep 60; echo over")
model say("It waits for your title")
say Run the slow one and tell me
see/20 bash
say I also want a README later
read/20 I also want a README later
run recap()
name/9 last wish: (I also want a README later)[\s\S]*not done: [^\n]*bash'''
closable = '''engine real 9 | He asks whether a session can be closed, and reads yes, or what is open, not pushed or left on the disk
begin two
model v = await ask(str, "Which color?", "@people")
in two: say Go
wait 1
model print(await recap())
say Can it be closed?
read Which color?'''
thin = '''core real 1 | A word goes in, a model writes a program, a command runs, and its answer stands there
model got = await bash("echo from the shell")\nsay("it says " + got)
say Hello
see it says from the shell'''
window = '''tui window 1 | The same in the window that furb opens
model got = await bash("echo from the shell")\nsay("it says " + got)
open
send Hello
see/9 it says from the shell'''

[accounts]
login = '''providers window 9 | He signs in by /login, sees why it failed when it does, and has the models at once
try home
open
send /login claude
see/9 Sign in to Claude on this page
see the code that the page shows
send wrong
see not signed in: Invalid code
key enter
see the code that the page shows
send good
see claude is signed in
see/9 ada@example.com
key esc
send Go
see/9 login'''
machine = '''providers real 9 | With no account named the login of this machine answers, and the first screen says so
try home login=
say Go
state login'''
next = '''providers real 9 | At a limit the next account answers the same request, and no statement runs twice
try home 'a=limit 3600' 'b=text await bash("echo x >> ran")\nsay("once")\n'
say Go
see once
holds test $(wc -l < ran) = 1'''
order = '''providers real 9 | A new order moves the talk under way, one command puts an account first, and a folder can have its own order
try home 'a=text say("the first")\n' b=
say Go
see the first
try home 'b=text say("the other")\n' a=
say Again
see the other'''
lifted = '''providers real 9 | A limit that he lifted by hand is seen within seconds
try home 'a=limit 3600\ntext say("lifted")\n'
say Go
state a: at its
wait 11
say Again
see lifted'''
bars = '''providers window 9 | /usage has each account with a bar for each limit, their order, which one serves and when each comes back
try home 'a=limit 3600' 'b=text say("served by b")\n'
open
send Go
see/9 served by b
send /usage
see in the order in which they serve
see/15 100%
see back at
see new at'''
full = '''providers real 9 | When all are full he reads which one opens when, and the work goes on by itself then
try home 'a=limit 3600' 'b=limit 6\ntext say("open again")\n'
say Go
state/15 a: at its
state b: at its
see/15 open again'''
unused = '''providers count 9 | The account whose limit or free reset would end unused goes first, and he sees who still has a reset
try unused
see exit 0'''
maker = '''providers count 9 | A model of another maker steps in last
try maker
see exit 0'''
safe = '''providers real 9 | Nothing that furb does puts his account at risk with its provider
try home 'a=text say("heard")\n'
say Go
see heard
holds kill -0 $(sed 's/.*"ask": "//; s/ .*//' $FURB_HOME/models/agents/*.json)
run pause()
holds ! kill -0 $(sed 's/.*"ask": "//; s/ .*//' $FURB_HOME/models/agents/*.json)'''

[in-control]
runs = '''client window 1 | He sees what runs and since when, stops it, and says what he wants instead
model await bash("sleep 61.7")
open
send Go
see sleep 61.7
send /stop
holds ! pgrep -f "sleep 6[1].7"
send Do this
see heard: Do this'''
last = '''client window 1 | What runs and what waits for him stands last, where he looks, with no scroll, and all that ended above it by its end
model say("""row\n""" * 90)\nawait bash("sleep 61.6")
open
send Go
see sleep 61.6'''
acts = '''client window 1 | A program shows each act in one line with what came of it, the one that runs is lit, and each opens to all of it
model await bash("echo one")\nawait bash("echo two; echo deep inside; exit 3", ok=None)\nsay("both")
open
send Go
see both
see echo one
press echo two
see deep inside'''
waiting = '''client window 3 | The key up on an empty input brings back a message that still waits, and no agent reads it before he sends it again
open
send /pause
send Later
wait 1
key up
send  or now
send /resume
read Later or now
once heard: Later'''
chain = '''client window 5 | When an agent waits for one that waits, its row names what holds it up at the end of the chain, and a press leads there
begin two
model v = await ask(str, "Which color?", "two")
model await bash("sleep 67.1")
open
send Go
see two
see sleep 67.1'''

[sees-why]
cause = '''client window 1 | At each reply he can see what made the model be asked, and what is still open
model bash("sleep 20.3")\nprint("inner note")
model say("second")\nv = await bash("echo here")
open 100x40
send Go
see second
see Ran echo here
press Ran echo here
see asked for what the last one printed
see still open: Ran sleep 20.3'''
past = '''client window 3 | In /context he reads in order all that an agent was given and all that ran, also what furb and its kits did
model print("inner note")\nsay("said")
open
send Go
see said
send /context
see the kit compact
see what holds now
press furb itself
see This is the code that runs under you
key esc
press program reply
see inner note'''
grey = '''client window 9 | After a program failed or was stopped, its lines that never ran are grey
model x = 1\nraise ValueError("bad")\nsay("never")
open
send Go
see ValueError: bad
press Computed
see say("never")
raw say\("never"\)'''

[pauses]
agent = '''engine real 3 | /pause holds the agent: what runs may end, its result waits, and nothing begins until /resume
run pause()
state paused
say While
wait 1
unread While
run resume()
see heard: While'''
any = '''engine engine 3 | /pause holds by its name a program before its next statement, an ask here or there, or a job of a kit
model for n in "ab": await bash(f"sleep 1; echo {n} >> ran")\nsay("through")
say Go
state echo a
name (reply\d+)
run pause("$1")
wait 3
holds test "$(cat ran)" = a
run resume("$1")
see through'''
moment = '''core real 3 | A command that is paused and resumed within a moment goes on, and one that is paused as it begins stands still
run b = bash("while sleep 0.1; do echo x >> ticks; done"); await asyncio.sleep(0.5); pause(b.id); await asyncio.sleep(0.1); resume(b.id)
holds/30 [ $(wc -l < ticks) -gt 40 ]
run stop(b.id); c = bash("sleep 0.3; touch made"); pause(c.id)
wait 2
holds [ ! -e made ]
run resume(c.id)
holds/10 [ -e made ]'''
process = '''core real 3 | A command that is paused stands still, and so does its time limit
model await bash("for i in 1 2 3 4 5 6 7 8; do echo $i >> ticks; sleep 0.5; done", timeout=8)\nsay("ticked")
say Go
name (bash\d+) bash reply
run pause("$1")
wait 9
holds test $(cat ticks | wc -l) -lt 8
run resume("$1")
see/9 ticked'''
kill = '''core real 3 | A pause survives a kill, and a stop ends what is paused
run pause()
kill daemon
say While
wait 2
unread While
state paused
run resume()
see heard: While
run gate = bash("echo x >> gated"); pause(gate.id)
kill daemon
run print("up again")
see up again
wait 2
holds test ! -e gated
run resume(gate.id)
holds test $(wc -l < gated) = 1'''
words = '''client window 3 | What he says to a paused agent stands there as waiting, and is read first once it goes on
open
send /pause
see paused
send While
see While
send /resume
see heard: While'''
all = '''engine real 3 | He pauses all agents of a project or all but one, lets one take a single step, and wakes all by one act
begin two
$ furb pause --project . && furb sessions
see two
see paused
say Hi
wait 1
unread Hi
$ furb resume --project .
read Hi'''
told = '''engine real 3 | Who asks a paused agent reads so at once, and it costs no reply
begin two
in two: run pause()
model v = await ask(str, "Which color?", "two")
say Go
read/30 paused'''
key = '''client window 3 | One key holds the agent that he looks at and lets it go on, and a row beside the input names what that key brings back
model await bash("sleep 2.1")\nsay("went on")
open
send Go
see sleep 2.1
key ctrl+z
see paused
see go on
wait 2.5
gone went on
key ctrl+z
see went on'''

[stops]
only = '''core real 3 | A stop ends what he meant and nothing else, also when a kill comes in between
model a, b = bash("sleep 71.3"), bash("sleep 3")\nawait b\nsay("b over")
say Go
name (bash\d+) bash reply
run stop("$1")
kill daemon
holds ! pgrep -f "sleep 7[1].3"
see/9 b over'''
question = '''engine engine 3 | A stop takes the questions of that work with it
model v = await ask(bool, "Sure of it?", "@people")\nsay("never said")
say Go
state Sure of it?
name (reply\d+)
run stop("$1")
gone Sure of it?'''
row = '''client window 3 | After a stop one row says what ended with it, and whether the agent goes on or waits for him
model a, b = bash("seq 1 400; exit 3"), bash("sleep 62.3")\nawait asyncio.gather(a, b)
open
send Go
see exit 3
key esc esc
see You stopped sleep 62.3
see It waits for you
gone failed:
holds ! pgrep -f "sleep 6[2].3"'''
again = '''core real 3 | What he paused goes on after one press, each program and ask where it stood
model for n in "ab": await bash(f"sleep 1; echo {n} >> ran")\nsay("through")
say Go
state echo a
run pause()
wait 3
holds test "$(cat ran)" = a
run resume()
see through'''
who = '''client window 3 | What somebody else stopped says at its row who did it and why
model b = bash("sleep 68.2")\nstop(b)\nsay("ended it")
open
send Go
see ended it
see stopped'''

[gets-going]
names = '''core real 7 | Each request that waits names what it waits for, since when, and who can act
model await bash("sleep 63.1")
say Go
state waits
state sleep 63.1'''
word = '''client window 1 | When nothing moves the window says in one word which it is, at rest, waiting, thinking, stuck or gone, and since when
model pause 2\nawait bash("sleep 2.1")\nsay("over")
model waits the host is busy\npause 2\nsay("two")
open 100x30
send Go
see/9 Thinking
see Waiting
see over
see Ran sleep 2.1 2s
see Done
send And now
see/9 Stuck
see the host is busy
see two
see Done
send /pause
see paused'''
restart = '''core real 7 | furb restart in any terminal, or one press in its window, sets a stuck session going, and nobody ends a process by hand
model await bash("sleep 2; echo x >> ran")\nsay("crossed")
say Go
state sleep 2
$ furb restart
see exit 0
say Hi
see heard: Hi
see/9 crossed
holds test $(wc -l < ran) = 1'''
wakes = '''core real 7 | A program or a kit that wakes itself again and again with nothing new is stopped alone within a second, by name
model while True: await asyncio.sleep(0)
say Go
see/15 while True
say Hi
see/15 heard: Hi'''
endless = '''core real 7 | A program that computes without end is stopped alone, and its agent reads why
model while True: pass
say Go
see/15 while True
say Hi
see/15 heard: Hi'''
down = '''core real 7 | After the machine went down the agent of each command that was cut reads so, and he reads once for how long and what
model await bash("sleep 64.9")\nsay("never said")
say Go
state sleep 64.9
kill all
$ pkill -9 -f "sleep 64[.]9"
say Hi
see/9 heard: Hi
gone sleep 64.9'''
others = '''client window 5 | A window shows which sessions work with no window, and one press opens any of them
open
send First here
see heard: First here
begin blue moon
in blue moon: say Hi
window 1
see blue moon
press blue moon
see heard: Hi
send Over here
see heard: Over here
gone First here'''
kit-gone = '''core real 7 | A project opens also when a kit of it is broken or gone, and one line names it and how it comes back, until it is back
file .furb/furb.toml [kits.gone]\non = true\nfrom = "./nowhere"\n
say Hi
see heard: Hi'''
skill-broken = '''engine real 9 | A skill that is broken says so when it is turned on, with its file and what is wrong
file .agents/skills/bad/SKILL.md ---\nname: [\n
say $bad Hello
read bad/SKILL.md'''
service = '''providers window 9 | When a service answers nobody one row says since when and when it is asked again, however many agents wait
try home 'a=status 503 busy\nstatus 503 busy\nstatus 503 busy\nstatus 503 busy\n'
open
begin two
in two: say Also
window 1
send Go
see/9 No reply from a since
see asked again at
see/40 It goes on after'''

[work-in-sight]
long = '''client window 9 | A command that runs longer than its agent expected says so, with the time that it may take
$ echo 2.2 > n
model await bash("sleep $(cat n)")\nsay("o" + "ver")
say Go
see/9 over
$ echo 20 > n
model await bash("sleep $(cat n)")
open 100x40
send Again
see/9 usually 2s'''
quiet = '''client window 9 | An agent with no result for 20 minutes has a quiet mark with the time since its last one
model await bash("sleep 40.7")
set quiet 4
open 160x40
send Go
see/9 sleep 40.7
gone quiet
see/9 quiet'''
head = '''client window 1 | The list of agents says how many work, and how many things wait and for what
begin two
model await ask(str, "Which color?", "@people")
in two: say Go
wait 1
model await bash("sleep 30.7")
say Go
open 160x40
see 1 asks you
see 1 waits
see Which color?
see sleep 30.7'''
waits = '''client window 9 | A reply in which an agent only waits shows no program
model await asyncio.sleep(2)\nsay("late")
open
send Go
see Waiting
see late
gone asyncio
gone Computed'''
mended = '''client window 9 | When something that had failed works again one quiet line says so, and what had stopped it
model waits the network is away\npause 3\nsay("over")
open 100x30
send Go
see/9 Stuck
see the network is away
see over
see It goes on after
see What held it: the network is away
see Done'''

[calls-me]
elsewhere = '''tui window 9 | When a question waits, or work ends or stands still, and he looks elsewhere, his terminal tells him within a minute
model pause 1\nawait ask(str, "Which color?", "@people")
open
type Go
key enter blur
see/20 Which color?
raw \x07|\x1b\]9;|\x1b\]777;|\x1b\]99;'''
back = '''client window 7 | When he comes back what ended stands together, the large first, and what asks him waits at the input
open 120x40
send Hello
see heard: Hello
key blur
begin two
in two: say The red door
wait 1
window 1
key focus
see While you were away
see two heard: The red door
key esc
gone While you were away'''
other = '''client window 5 | A question or an end in another session shows its name within a second, and one press leads there
begin blue moon
open
send Hello
see heard: Hello
model await ask(str, "Which color?", "@people")
in blue moon: say Go
window 1
see/2 Which color?'''
since = '''engine real 9 | He asks by /recap what happened since a moment, here or on the whole machine, and gets a few rows
begin two
in two: say The red door
wait 1
run recap("2h")
see two
see The red door'''
unread = '''client window 9 | A session whose answer he has not read bears a mark until he looks, in each window and after a restart
begin blue moon
in blue moon: say The red door
holds/30 furb log "blue moon" | grep "heard: The red door"
begin here
in here: say Hi
holds/30 furb log here | grep "heard: Hi"
open 120x40
see heard: Hi
see ◆ blue moon
kill daemon
open 120x40
see ◆ blue moon
press blue moon
see heard: The red door
gone ◆
window 1
gone ◆'''
tab = '''tui window 9 | The tab of the terminal says which session stands there and how many questions wait
open
send /rename blue moon
raw \x1b\][02];[^\x07\x1b]*blue moon'''

[asks-me]
plain = '''client window 1 | With every kit off, an ask to a person stands at his input with its type, takes no key of his draft, and his answer reaches it
model pause 1\nv = await ask(str, "Which color?", "@people")\nsay("so " + v)
open
send Go
type half a thought
see Which color?
see half a thought
key ctrl+u
send blue
see so blue'''
refuse = '''client window 1 | With an empty input ctrl+c refuses the open question at once
model try: await ask(str, "Which color?", "@people")\nexcept Refused: say("was refused")
open
send Go
see Which color?
key ctrl+c
see was refused'''
choices = '''choose window 1 | A question has choices and room for his own words, and its answers are in sight, on a phone and on a wide screen
model d = "```py" + chr(10) + chr(10).join(f"row = {n}" for n in range(12)) + chr(10) + "```"\nv = await choose("Which color?", {n: [w, f"**Pro:** {n} is bold." + chr(10) * 2 + f"**Con:** {n} fades.", d] for n, w in (("red", 82), ("blue", 76), ("green", 58))})\nsay("so " + v)
open 70x28
send Go
see 1 red
see 2 blue
see 3 green
see Send
press 2  blue
see blue is bold
press preview
see row = 11
press back
see 3 green
size 150x60
see row = 3
see red is bold
press Send
see so blue'''
clear = '''choose real 1 | An answer that leads clearly is taken by itself, he reads that it was, and can take another one
model v = await choose("Which color?", {"red": [90, "It is bold"], "blue": [20, "It is calm"]})\nsay("so " + v)
open 120x40
send Go
see so red
see red taken for you by 90 to 20
gone Your answer
press Asked Which color?
see It is calm
see red holds'''
shows = '''choose window 1 | It can hold an image, a change in its colors, a file that scrolls whole in the card, or several parts one after another
$ python3 -c "print(chr(10).join(f'line {n}' for n in range(60)))" > plan.md
model t = await read("plan.md")\nd = """```diff\n-a door\n+a red door\n```"""\nv = await choose("Which plan?", {"old": [60, "It is short", d], "new": [55, "It is long", t]})\nsay("so " + v)
open 120x40
send Go
see recommended
see 2 +a red door
key down
see line 3
gone line 40
key pagedown pagedown pagedown pagedown pagedown pagedown
see line 59
key enter
see so new'''
asks-back = '''choose window 9 | When he answers with a question he gets a reply, and the first question comes back with what he missed
model try: v = await choose("Which color?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nexcept Refused as why: print(why)
model v = await choose("It fades. Which color?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nsay("so " + v)
open 120x40
send Go
see Which color?
send Does it fade?
see It fades. Which color?
send blue
see so blue'''
read = '''choose window 1 | After his answer the row says that its agent has read it, and opens to all that was asked
model v = await choose("Which color?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nsay("so " + v)
open 120x40
send Go
see recommended
key down enter
see so blue
see blue read
press Asked Which color?
see It is bold
see holds'''
off = '''choose window 1 | A question that he puts off is one row above his input, stays on the list, and nobody asks it again until he takes it up
model q = "color"\nv = await choose(f"Which {q}?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nsay("so " + v)
open 120x40
send Go
see Which color?
send /later
see for later Which color?
gone recommended
key ctrl+l
see recommended
key ctrl+l
gone recommended
press for later
see recommended
key enter
see so red'''
numbers = '''choose window 9 | One message that answers several questions by their numbers closes each of them
model a = choose("Which color?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nb = choose("How many?", {"one": [60, "It is cheap"], "two": [55, "It is open"]})\nsay("so " + " ".join(await asyncio.gather(a, b)))
open 120x40
send Go
see 2 How many?
send 1 blue, 2 one
see so blue one'''
file = '''engine model 9 | When an agent cannot reach a file that he can, it asks him for it at once and goes on with the rest
file notes.txt one\ntwo\n
file ../judge.py import glob, json, os, sqlite3\nlogs = {}\nfor one in glob.glob(os.environ['FURB_HOME'] + '/sessions/*/log'): logs[one] = [(kind, by, json.loads(said)) for kind, by, said in sqlite3.connect('file:' + one + '?mode=ro', uri=True).execute('select kind, by, said from log order by row')]\nrows = max(logs.values(), key=lambda rows: sum(kind == 'say' and not by for kind, by, said in rows))\nasked = [said for kind, by, said in rows if by and kind in ('ask', 'say') and ('title.txt' in str(said) or 'Desktop' in str(said))]\nassert asked, 'nobody was asked'\nprint('it holds')\n
say Put the title that stands in ~/Desktop/title.txt on top of notes.txt, as its first line. And write into lines.txt how many lines a.py has.
holds/120 python3 ../judge.py
holds/60 grep -q 2 lines.txt
say The title is: Red door
holds/90 head -1 notes.txt | grep -q 'Red door''''

[remembers]
skills = '''engine real 3 | A skill that is on stands after a compact as its file is by then, and one that is off is gone
file .agents/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it softly.\n
run await skill("tone")
file .agents/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it loudly.\n
run forget((), "short")
say Hi
read Say it loudly.
run await skill("tone", False)
run forget((), "short")
say Ho
see heard: Ho
unread Say it loudly.'''
rules = '''engine real 3 | The agent files of a person, a project and each folder reach an agent before its first work there, and again when they change
file AGENTS.md Always whisper.\n
file sub/AGENTS.md Only down here.\n
file sub/b.py b = 1\n
say Hi
read Always whisper.
model await write("sub/b.py", "b = 2")
say Go
read Only down here.
file AGENTS.md Always shout.\n
say More
see heard: More
say Last
see heard: Last
model print(f"told {sum(t.count('+Always shout') for w, t in history if w.endswith('AGENTS.md'))} times")
say Count
read told 1 times'''
defs = '''engine engine 3 | What an agent wrote for itself with a docstring is listed after each compact, and runs
model def twice(x):\n  "Two of it."\n  return x * 2
say Go
see Two of it.
run forget((), "short")
say Hi
read Two of it.
run print(twice(21))
see 42'''
offers = '''engine count 9 | The skills of a person, a project and his plugins are one list of 3,000 tokens at most
$ PYTHONPATH=check uv run -q --no-project -p 3.14 --with python-minifier python -B kits/skills/check.py
see holds The list has 3,000 tokens at most'''
earlier = '''client window 3 | From /context he goes to each earlier past of the agent
open
send Hello
see heard: Hello
send /clear
wait 1
send Again
see heard: Again
send /context
see the past until
press the past until
see heard: Hello'''

[past-fits]
first = '''engine count 3 | The first request after a compact holds 90,000 tokens at most, and an agent that passes this while it works is told
$ uv run -q --no-project -p 3.14 python -B check/year.py 200
see green past after a compact'''
when = '''engine count 9 | An agent whose model reads a million tokens compacts between 200,000 and 300,000, and the limit can be set for a model and a session
$ grep -A3 "settings.limit.$" kits/compact/kit.toml
see default = 250000'''
kept = '''client window 3 | Each compact shows what it kept, and the past that it closed can still be read
open
send Hello
see heard: Hello
send /compact
wait 2
send After
see heard: After
gone keep: ,
see heard: Hello'''
says = '''engine real 3 | By /compact he says what must stay
say Remember 77
see heard: Remember 77
run compact("Keep the number")
read Keep the number'''
full = '''client window 3 | /context says how full the past is and which parts fill it, in tokens, each file once, and how much came from the cache
open
send Hello
see heard: Hello
send /context
see tokens'''
changed = '''engine real 3 | When others change a file that an agent has before it, it reads the changed lines with its next message
model t = await read("a.py", span())
say Go
read y = 2
file a.py x = 1\ny = 33\n
say Hi
read y = 33'''

[never-lost]
kill = '''core real 7 | A kill at any moment loses nothing and does nothing twice, with a program that waits, commands and a reply in flight
kills 12
model for n in range(8): await bash(f"echo {n} >> ran; sleep 0.3")\nsay("all of them ran")
say Go
see/40 all of them ran
holds test "$(tr -d "\n" < ran)" = 01234567'''
once = '''core real 7 | Each message of a person stands there once, whatever is cut around it, and shows as received within a second
kills 10
say w01
say w02
say w03
say w04
say w05
say w06
see/20 heard: w06
once w01
once w02
once w03
once w04
once w05
once w06'''
newest = '''core real 7 | A newer furb takes over while work runs, in two seconds at most, and no program, command or reply is cut
model pause 3\nawait bash("sleep 2; echo x >> ran")\nsay("crossed")
say Go
do {"do": "restart"}
wait 3
do {"do": "restart"}
see/12 crossed
holds test $(wc -l < ran) = 1'''
whose = '''core real 9 | A session never goes on with the furb of whoever opens a window there
say Hello
see heard: Hello
$ lsof -t "$FURB_HOME/socket" | head -1 > ../pid && cp "$(command -v furb)" ../other && FURB_ROOT=$R ../other sessions && test "$(lsof -t "$FURB_HOME/socket" | head -1)" = "$(cat ../pid)" && echo the same daemon
see the same daemon'''
named = '''core real 7 | Each session opens again by its name, also after its folder was renamed or moved
say Hello
see heard: Hello
kill daemon
$ mv "$P" "$P.moved" && mkdir "$P"
do {"do": "sessions"}
see p.moved'''
opens = '''core count 9 | The largest session opens in 15 seconds with 500 MB at most
$ uv run -q --no-project -p 3.14 --with python-minifier python -B check/year.py --disk 14
see green a start with no saved memory
see green memory, MB
gone RED'''
same = '''engine count 9 | The same events give the same agent, also from a memory that is made anew
$ uv run -q --no-project -p 3.14 --with python-minifier python -B check/engine.py 50
see holds: The same events make the same agent'''
spare = '''core real 9 | By a setting sessions are copied to a second disk or machine while they work
set spare "$P/../disk"
begin two
in two: say Hello
holds/20 cat ../disk/* | grep -a "heard: Hello"
kill link
$ rm -rf $(dirname $(find ../h -path "*/$(sqlite3 ../h/index "select id from session where name = 'two'")/log")); furb ask two "What is it?"; furb log two
see heard: What is it?
see heard: Hello
see You go on from its second copy'''
files-gone = '''core real 7 | When the files of furb go away under an open session each kit goes on, and one line says what is gone
$ mkdir ../h2 && cp ../h/furb.toml ../h2 && export FURB_HOME=$(cd ../h2 && pwd) && export FURB_ROOT=$(cd .. && pwd)/furb && mkdir ../furb && cp -R $R/kits $R/crates $R/interpreter ../furb && furb begin one && furb ask one Hello && while ! test -e ../h2/before/mark; do sleep 0.5; done; rm -rf ../furb; sleep 3; (furb begin two; furb ask one "What is it?"; furb ask two "And now?"; furb run one "print('skills' in kits)"; sleep 1; furb log one) 2>/dev/null; furb sessions
see heard: What is it?
see heard: And now?
see True
once the files of furb are gone from there'''
own-root = '''core real 6 | An agent reads what furb is made of where nobody named the place of that, and a newer furb that it begins takes its own
file look.py print(await read("$FURB_ROOT/kits/README.md", span(1, 1)))\nprint(await bash("head -1 $FURB_ROOT/kits/README.md; echo the root is $FURB_ROOT; cd ../; export FURB_HOME=$PWD/hnewer; newer/furb begin two; echo 'print(await bash(\"echo its own is $FURB_ROOT\"))' | newer/furb run two -"))\n
$ for one in older newer; do mkdir ../$one ../h$one; cp -R $R/kits $R/crates $R/interpreter "$(command -v furb)" ../$one; cp ../h/furb.toml ../h$one; done; unset FURB_ROOT && export FURB_HOME=$(cd ../holder && pwd) && ../older/furb begin one && ../older/furb run one - < look.py
see/60 Write a kit
see the root is
see /older
see its own is
see /newer
'''
newer = '''core real 6 | While the files of furb change below an open session it goes on with the kits of its own engine, and takes all of them as it begins anew
$ mkdir ../furb ../h2; cp -R $R/kits $R/crates $R/interpreter ../furb; cp ../h/furb.toml ../h2
file go.sh export FURB_HOME=$(cd ../h2; pwd) FURB_ROOT=$(cd ../furb; pwd)\ntext=$FURB_ROOT/crates/furb-agent/text/engine.min.py\nfurb begin one; furb ask one Hello\nprintf '\ndef newer(): tell("newer", f"both are {40 + 2}")\n' >> $text\nprintf '\n@on("call")\ndef _new(kind, *_):\n  if kind == "write": newer()\n' >> $FURB_ROOT/kits/memory/agent.py\nprintf '[kits.compact]\nlimit = 77000\n' >> $FURB_HOME/furb.toml\nsleep 3\nfurb run one 'await write("a.txt", "one")\nprint("it stands", kits["compact"]["settings"]["limit"], kits["compact"]["settings"]["rest"])'\nfurb run one 'forget([], "all of it")'\nsleep 3\nfurb run one 'await write("b.txt", "two")'\nsleep 1; furb log one\n
$ sh go.sh 2>&1
see it stands 77000
see both are 42
gone NameError
holds cat b.txt'''
whole = '''dx real 9 | A file that an agent writes is the old one or the new one at each moment, also when furb is killed
run for n in range(80): await write("big", str(n % 10) * 3_000_000)
holds/20 test -s big
kills 5
$ for n in $(seq 60); do python3 -c "b = open('big', 'rb').read(); assert len(b) == 3000000 and len(set(b)) == 1" 2>/dev/null || echo torn; done; echo looked; ls -A
see looked
gone torn
holds/60 test -z "$(ls -A | grep -v -e '^big$' -e '^a.py$' -e '^.git$')"'''
files = '''dx real 9 | What an agent writes takes nothing of another hand away, goes through a link, and keeps the rights of the file
$ ln -s a.py l.py; printf 'one\ntwo\nthree\n' > t; chmod 755 t; echo ready
run globals().update(t=await read("t"), l=await read("l.py")); print("he" + "ld")
see/20 held
$ echo four >> t && echo changed
run await write(l.replace("x = 1", "x = 5"))
holds/20 grep "x = 5" a.py
run await write(t.replace("one", "ONE"))
see/20 another text than the one
run await write((await read("t")).replace("one", "ONE"))
holds/20 grep ONE t
$ cat t; ls -lA
see four
see l.py -> a.py
see rwxr-xr-x
gone .part
run await bash("false | cat")
see/20 exit 1'''
later = '''dx real 9 | A session of a newer furb stays as it is, and the furb of before says why it does not open
$ furb begin one; furb ask one Hello
see heard: Hello
kill link
$ log=$(ls ../h/sessions/*/log | head -1); for one in ../h/sessions/*/log; do sqlite3 $one "pragma wal_checkpoint(truncate); pragma user_version = 99"; done; cat ../h/sessions/*/log | cksum > was; furb ask one "What is it?"; sqlite3 $log "pragma wal_checkpoint(truncate)"; cat ../h/sessions/*/log | cksum | diff - was && echo "it is as it was"
see version 99
see it is as it was'''
drafts = '''client window 9 | Two windows of one person keep both drafts
open
see kits ▾
open
see kits ▾
window 1
type first words
see first words
window 2
type second
see second
wait 1
kill all
open
see kits ▾
wait 2
see second
key up
see first words'''

[arrives-once]
pipe = '''core real 7 | A long text by a pipe arrives whole, and who waits for an answer gets it however often the daemon begins anew
$ python3 -c "print('a' * 200000, 'the', 'end')" > long; furb begin one && furb ask one - < long
see the end'''
stop = '''core real 7 | A stop holds also when the link was cut before it arrived, and a message that he stopped before it arrived never starts
model await bash("sleep 3; echo x >> ran")
say Go
state sleep 3
kill daemon
run stop()
wait 4
holds test ! -e ran'''
script = '''core real 7 | A script that asks again after a cut gets the answer of its first try, and the work is done once
model await bash("sleep 3")\nanswer("it is " + "done", [*asks][0])
$ furb begin one; (while test -e ../h && ! furb log one 2>/dev/null | grep -q 'began.*sleep 3'; do sleep 0.1; done; kill -9 $(lsof -t "$FURB_HOME/socket")) & furb ask one "What is it?"
see it is done
$ (while test -e ../h && ! furb log one 2>/dev/null | grep -q 'began.*sleep 4'; do sleep 0.1; done; kill -9 $(lsof -t "$FURB_HOME/socket")) & furb run one "print('fir' + 'st'); await bash('sleep 4'); print('la' + 'st')"
see first
see last'''

[gets-it-back]
damaged = '''core real 7 | A log that is lost, damaged or written over comes back from its spare and says so, and with no spare the session begins anew and its agent reads what is missing
begin two
in two: say Hello
holds/20 furb log two | grep "heard: Hello"
wait 3
kill link
$ log=$(find ../h -path "*/$(sqlite3 ../h/index "select id from session where name = 'two'")/log"); rm -f $log-*; head -c 8192 /dev/zero | dd of=$log conv=notrunc 2>/dev/null; furb ask two "What is it?"; furb log two
see heard: What is it?
see heard: Hello
see You go on from its second copy
kill link
$ log=$(find ../h -path "*/$(sqlite3 ../h/index "select id from session where name = 'two'")/log"); rm -f $log-*; head -c 8192 /dev/zero | dd of=$log conv=notrunc 2>/dev/null; rm -r ../h/spares; furb ask two "What now?"; furb log two
see heard: What now?
see It had no second copy, so you begin anew
gone heard: Hello'''
aside = '''core real 7 | One session that ends the daemon at each start is set aside by name, and all others work
begin two
in two: say Hello
say Hello
see heard: Hello
wait 1
$ sqlite3 "$FURB_HOME/index" "update session set busy = 9 where name = 'two'"
kill daemon
say Again
see heard: Again
$ furb say two Hi; furb repair && furb ask two "What is it?"
see two stands aside
see may open again
see heard: What is it?'''
replay = '''core window 9 | The largest session opens with no saved memory too, and the window shows from the first second how far it is
say Hello
see heard: Hello
$ for n in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do furb run main "x = sum(n * n for n in range(4000000))"; done; echo over
see over
open
see/20 4000000
kill daemon
$ rm -f ../h/sessions/*/heap; ls ../h/sessions/*/log
see log
window 1
send Go on
see/9 its past plays again
see/150 heard: Go on'''
plain = '''core real 7 | When furb, a session or a setting fails at the start he reads in plain words why, when, and what is missing
file ../h/furb.toml model = = 3\n
$ furb begin one
see furb.toml'''
repair = '''core real 7 | One command repairs what does not start, or opens the furb of before
begin two
in two: say Hello
holds/20 furb log two | grep "heard: Hello"
wait 3
kill link
$ log=$(find ../h -path "*/$(sqlite3 ../h/index "select id from session where name = 'two'")/log"); rm -f $log-*; head -c 8192 /dev/zero | dd of=$log conv=notrunc 2>/dev/null; rm -f ../h/index-*; echo this is no list of the sessions at all > ../h/index; furb repair
see second copy stands in its place
see The list of the sessions could not be read
$ furb ask two "What is it?" && furb log two
see heard: Hello
see You go on from its second copy'''
starter = '''core real 7 | A new build that does not serve gives way by itself to the one before
$ mkdir ../h2 && cp ../h/furb.toml ../h2 && export FURB_HOME=$(cd ../h2 && pwd) && furb begin one && furb say one Hello && sleep 1 && while ! test -e ../h2/before/mark; do sleep 0.5; done; furb restart; export FURB_INTERPRETER=/nowhere; furb ask one "What is it?"; furb log one; python3 -c 'import os, socket; link = socket.socket(socket.AF_UNIX); link.connect(os.environ["FURB_HOME"] + "/socket"); print(next(line for line in link.makefile() if "notice" in line))'
see heard: What is it?
see heard: Hello
see The furb of now does not start
see So the one of before serves'''

[comes-back]
links = '''tui window 7 | The window links again by itself, says what it waits for, and keeps his draft
open
type half
see half
kill daemon
wait 1
see half
send _more
see/9 heard: half_more'''
place = '''tui window 7 | After a kill of window, terminal or machine it stands there within a second with draft, caret, place, view and folds
open
type a draft that stays
see a draft that stays
wait 1
kill window
open
see/2 a draft that stays'''
build = '''tui window 7 | He sees which build runs and whether a newer one waits, and a key takes it with the draft kept
open
type keep this
see keep this
key f7
wait 1
see/3 keep this
$ mkdir ../new && cp -R $R/crates $R/kits ../new && ln -s $R/interpreter ../new/interpreter && d=$(lsof -t "$FURB_HOME/socket") && w=$(lsof -t -a -c furb -d cwd "$PWD" | grep -v -x "$d") && kill -STOP $w && kill $d; sleep 0.5; (cd ../new && FURB_ROOT=$PWD furb sessions); kill -CONT $w
window 1
see/9 a newer furb is here
press take it
wait 1
see/3 keep this
key ctrl+u
type Hello
key enter
see heard: Hello'''
clears = '''tui window 7 | He clears the kept draft before the window stands, and only what he writes after it is sent
open
type keep this
see keep this
wait 1
kill window
$ kill -STOP $(lsof -t "$FURB_HOME/socket")
open/0
wait 1
key ctrl+u
type Hello
wait 1
key enter
$ kill -CONT $(lsof -t "$FURB_HOME/socket")
window 1
see heard: Hello
gone keep this'''
progress = '''tui window 9 | While a long session is read the window says within a second that it opens, and takes what he types
say Hello
state heard: Hello
open
type a draft
see a draft
wait 1
kill window
$ kill -STOP $(lsof -t "$FURB_HOME/socket" | head -1) && echo held
see held
open
see/3 Loading
type s
$ kill -CONT $(lsof -t "$FURB_HOME/socket" | head -1) && echo goes
see goes
window 1
see heard: Hello
see a drafts
wait 1
kill window
open
see a drafts'''
shell = '''tui window 7 | However the window ends, by a key, a fault or a signal, the shell has its keys, pointer and screen as before
open
type Hello
see Hello
key ctrl+u
send /quit
raw \x1b\[\?1049l
raw \x1b\[\?25h
raw \x1b\[\?2004l'''
fault = '''tui window 7 | After a fault of its own the window stands there again by itself with the draft
file ../h/kits/tried/kit.toml title = "Tried"\nabout = "A part of the window"\ndefault = true\n
file ../h/kits/tried/window.py @key("f9")\ndef loops():\n  """computes without end"""\n  while True: pass
open
see/20 kits ▾
type my draft
see my draft
wait 1
key f9
see began again
see my draft
type s
see/1 my drafts'''
ended = '''tui window 7 | It calls a session ended only once nothing of it runs and no link can come back
model await bash("echo $$ > pid; exec sleep 29.25")
open
send Go
see/9 sleep 29.25
kill daemon
wait 1
gone Ended
see sleep 29.25
do {"do":"end"}
window 1
see Ended
holds test -s pid && ! kill -0 $(cat pid)'''

[light]
bound = '''core real 9 | What an agent starts has a bound of memory that furb holds
set memory 1
run await bash("python3 -c 'x = bytearray(1200 << 20); x[::4096] = b\"1\" * len(x[::4096]); import time; time.sleep(20)'")
see/12 furb ended this command'''
gone = '''core real 9 | A daemon whose home was deleted ends by itself, with all that it began
$ mkdir ../h2 && cp ../h/furb.toml ../h2 && export FURB_HOME=$(cd ../h2 && pwd) && echo 83.$$ > ../n && furb begin one && furb run one "bash('sleep $(cat ../n)')" && lsof -t "$FURB_HOME/socket" | head -1 > ../pid && test -s ../pid && until pgrep -f "sleep $(cat ../n)"; do sleep 0.1; done && rm -rf ../h2 && echo deleted
see deleted
holds/40 ! kill -0 $(cat ../pid) && ! pgrep -f "sleep $(cat ../n)"'''
rest = '''core real 9 | At rest furb takes almost no processor and little memory, however many sessions stand, and holds no log of theirs open
say Hello
see heard: Hello
wait 12
holds/20 p=$(lsof -t "$FURB_HOME/socket" | head -1); s() { ps -o cputime= -p $p | awk -F'[:.]' '{ print $1 * 6000 + $2 * 100 + $3 }'; }; a=$(s); sleep 5; test $(($(s) - a)) -le 5 && test $(ps -o rss= -p $p) -lt 200000'''
wakes = '''core real 9 | A session that nobody needs leaves the memory by itself, and his next word finds all as it was
model x = 41\nsay("one")
say Hi
see one
wait 12
model say(f"it is {x + 1}")
say Go
see it is 42'''
disk = '''core real 9 | What agents leave on the disk has a bound and goes by itself, and who lives is told before
begin two
in two: run await asyncio.gather(*[bash('mkdir -p $TMPDIR/old; touch -t 202001010000 $TMPDIR/old/a') for _ in range(80)])
holds test $(ls -d ../h/sessions/$(sqlite3 ../h/index "select id from session where name = 'two'")/jobs/bash* | wc -l) -gt 64 && ! furb sessions | grep -E "two +works"
kill daemon
holds/40 test $(ls -d ../h/sessions/$(sqlite3 ../h/index "select id from session where name = 'two'")/jobs/bash* | wc -l) -le 64
holds/20 furb log two | grep "they go tomorrow: old"'''
told = '''core real 9 | When the disk gets full he is told once, long before anything has to stop
$ mkdir ../h2 && if test "$(uname)" = Darwin; then hdiutil create -size 200m -type SPARSE -fs APFS -volname furbtry ../disk && hdiutil attach ../disk.sparseimage -nobrowse -mountpoint ../h2; else sudo -n mount -t tmpfs -o size=200m none ../h2; fi; while ! df ../h2 | grep -q h2; do sleep 0.2; done; cp ../h/furb.toml ../h2; export FURB_HOME=$(cd ../h2 && pwd); furb begin one; furb ask one "Before"; furb sessions; dd if=/dev/zero of=../h2/fill bs=1048576 count=$(($(df -k ../h2 | awk 'END { print $4 }') / 1024 - 25)) 2> /dev/null; sleep 4; furb say one "Meanwhile"; rm ../h2/fill; sleep 4; furb ask one "Afterwards"
see heard: Before
see has less than 1 GiB left
see furb takes nothing new until there is room
see heard: Afterwards'''
stuck = '''dx real 9 | A program that never reads what furb tells it is cut off, and nobody else waits for it
say Hello
see/60 heard: Hello
file deaf.py import json, os, socket, sys, time\nlink = socket.socket(socket.AF_UNIX)\nlink.connect(os.environ["FURB_HOME"] + "/socket")\ntry:\n  for n in range(30000): link.sendall((json.dumps({"key": str(n), "in": sys.argv[1], "do": "open", "after": 0, "most": 1000}) + chr(10)).encode()), time.sleep(0.002)\nexcept OSError: print("cut off at", n)
$ python3 deaf.py $(basename ../h/sessions/*)
see cut off
say Again
see/9 heard: Again'''
left = '''core real 9 | What a command leaves running is told, keeps the bound of memory, and its end for that is told too
set memory 1
run print(await bash("(sleep 3; python3 -c 'import time; open(\"began\", \"w\"); x = bytearray(1200 << 20); x[::4096] = b\"1\" * len(x[::4096]); time.sleep(77.4)') > /dev/null 2>&1 & echo begun"))
see/9 A part of it still runs after its end
holds/20 test -e began
holds/20 ! pgrep -f "[s]leep.77.4"
see/20 GB of memory'''

[feels-finished]
look = '''client eye 1 | He accepts how it looks, on images of a real session'''
lights = '''client window 2 | Each part that takes a press lights under the pointer, says what it does, and answers to a key and a command too
model bash("echo one")\nsay("Hi")
open 100x30
send Go
see Ran echo one
point Ran echo one
see click to open or fold it
point Python
see click to write Python that runs here
press Python
see Python that runs in main
key ctrl+y
see Message main
send /help
see Write Python in place of words'''
tap = '''tui window 2 | A tap on a phone leaves the keys at the foot, which are his buttons there, and no tip outlives what it was for
model c = await choose("Which one", {"red": [80, "it is warm", "a red wall"], "blue": [75, "it is cold", "a blue wall"], "green": [70, "it is calm", "a green wall"]})\nsay("you took " + c)
open 70x28
send Go
see Which one
wait 1
press 3  green
wait 1
see enter answer
point Send
see click to answer
press Send
see you took green
wait 1
gone click to answer
see / commands'''
reads = '''tui window 2 | Each word can be read on dark and on light paper
model say("""# A title\n\nHello `code` and a [link](https://a.b).\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```python\nx = 1  # why\ny = x + 2\n```""")
open 120x40 light
send Go
see A title
wait 0.5
reads
type /
wait 0.5
reads
key esc
open
wait 0.5
reads
type /
wait 0.5
reads'''
motion = '''client window 9 | A light rolls over the word of what works, one at a time, and one setting stops all motion
model pause 20\nsay("over")
open 100x30
send Go
see/9 Thinking
moves/2 Thinking
set motion false
wait 1
window 1
calm/3 Thinking'''
unknown = '''client window 9 | A name behind a sign that nobody has says so while he types it
open
type $nobodyhere
see nothing is named $nobodyhere
key ctrl+u
gone nothing is named
type /nobodyhere
see nothing is named /nobodyhere'''
side = '''client window 9 | The list beside the talk is quiet, in a clear order, and shows only what lives
begin old one
in old one: say Hi
wait 1
do {"do": "end", "in": "old one"}
begin two
in two: say Hi
say Hi
open 160x40
see Sessions
see two
gone old one'''
narrow = '''client window 6 | In a narrow window each panel has the look and the order of the one at the side of a wide one
file ../h/kits/more/kit.toml title = "More"\nabout = "Two more hints"\ndefault = true\n
file ../h/kits/more/window.py @draws("hints")\ndef _(below): return [*below(), ("ctrl+space", "dictates"), ("alt+enter", "after the work")]
open 150x40
see after the work
size 70x28
see / commands
gone after the work
size 70x55
key f4
see tokens
size 70x28
see tokens
key esc
send Hello
see heard: Hello'''
phone = '''client window 6 | At 70 columns by 55 rows and by 28 he reads, types and answers as on a wide screen
model v = await ask(typing.Literal["red", "blue"], "Which color?", "@people")\nsay("so " + v)
open 70x55
send Go
see Which color?
size 70x28
see Which color?
press 2  blue
see so blue
type /pa
see /pause
key ctrl+u
send Hello
see heard: Hello'''

[words-kept]
refused = '''client window 7 | An answer that is refused stays in the input with its caret and the reason beside it
model v = await ask(int, "How many?", "@people")\nsay(f"so {v}")
open
send Go
see How many?
send lots of
see lots of
key ctrl+u
send 7
see so 7'''
dialog = '''client window 7 | What he wrote in a dialog stands there again after esc and after a kill
open 100x40
send Hello
see heard: Hello
send /sessions
see type to find
key ctrl+r
see A new name
type  moon
see main moon
key esc
gone A new name
key ctrl+r
see main moon
wait 1
kill window
open 100x40
see type to find
key ctrl+r
see main moon'''
editor = '''tui window 7 | He writes his draft in his own editor and has it back, also when that editor fails
open
type first words
key ctrl+g
see first words and more'''
disk = '''tui window 7 | While the disk refuses to write nothing takes the window from him, and one that must end leaves his words in the terminal
open
type my words
wait 1
$ find "$FURB_HOME" ! -name socket ! -type l -exec chmod a-w {} +
kill daemon
window 1
wait 1
type  and more
wait 1
see my words and more
key ctrl+c
wait 0.3
key ctrl+c
wait 0.3
key ctrl+c
wait 1
$ chmod -R u+w "$FURB_HOME"
window 1
raw \x1b\[\?1049l[\s\S]*my words and more'''

[by-key-or-press]
back = '''client window 2 | One key, a side button of the mouse or a press in the top row goes back and forward over all that he opened, and esc closes each dialog
open
send /context
see tokens
key esc
gone tokens'''
help = '''client window 2 | /help has each key with what it does, those of kits too, finds one by its words and presses it
open
send /help
see ctrl+c
key esc
gone ctrl+c'''
bar = '''client window 2 | The context stands beside the input as a colored bar, a press opens it, a press on a part shows all of that part, and one key leads back
open
send Hello
see heard: Hello
key f4
see tokens
press program
see heard: Hello
key esc esc
see heard: Hello'''
palette = '''client window 2 | One key opens the list of all that he can do, and a few letters find a command with its key, or a file
open
key ctrl+p
type conte
see /context
key enter
see tokens'''

[reads-well]
page = '''client window 1 | Markdown, thoughts and code are drawn as on a page, with no sign of the source, and a change in the colors of its language
model say("""A **bold** word.\n\n```python\nx = 1\n```""")
open
send Go
see A bold word.
see x = 1
gone ```'''
newest = '''client window 1 | Of a line that a command writes over and over he sees the newest state, and what it colored keeps inks that he can read
model await bash("for i in 1 2 3; do printf 'step '$i'\\r'; sleep 0.3; done", show=span())\nsay("over")
open
send Go
see over
press printf
see step 3
gone step 1'''

[dictates]

[sessions]
finds = '''client window 5 | /sessions finds each past session by its words or its name, with size and age, and opens it
open
send First here
see heard: First here
begin blue moon
in blue moon: say The red door
window 1
send /sessions
see type to find
type red door
gone First here
see “heard: The red door”
key enter
see heard: The red door
send Over here
see heard: Over here'''
switch = '''client window 5 | One that he chooses opens in the same window with its page, its side and its draft, and one step back leads to the one before
open
send First here
see heard: First here
begin blue moon
window 1
send /sessions
see type to find
type moon
wait 0.5
key enter
gone First here
see Say what you want
key esc
see First here'''
row = '''client window 5 | A right click on a session renames, pauses, ends or archives it or, after one question, removes it
open
send First here
see heard: First here
begin blue moon
window 1
send /sessions
see type to find
menu blue moon
see archive
see remove
see rename
press archive
see Archived'''
trash = '''core real 5 | A session that he removes goes with all its files to the trash of his system, and no empty row stays
say Hello
see heard: Hello
do {"do": "remove"}
do {"do": "sessions", "in": "", "ended": true}
holds ! grep -rqs "Hello" ../h'''
two = '''core real 5 | Two sessions in one folder stand beside each other, and a window on one touches no other
say In one
see heard: In one
begin two
do {"do": "sessions", "folder": "$P"}
see two
kill daemon
say Still one
see heard: Still one'''
rename = '''engine window 5 | /rename gives a session a name that stands through each restart, and none made by itself takes its place
open
send /rename blue moon
see blue moon
kill daemon
holds/9 furb sessions | grep "blue moon"'''
older-name = '''core real 5 | An older name still finds its session, after a start too, until another one bears it
$ furb begin one; furb ask one Hello
see heard: Hello
do {"do": "name", "in": "one", "name": "red door"}
$ furb sessions
see red door
kill daemon
$ furb ask one "What is it?"; furb log "red door"
see heard: Hello
see heard: What is it?
$ furb begin one; furb log one
gone heard: Hello
$ furb log "red door"
see heard: Hello
'''
groups = '''client window 5 | They stand by project, those that work first, with pins, groups, worktrees under one name, and many chosen for one act
$ git init -q && git -c user.name=a -c user.email=a@b.c commit -q --allow-empty -m a && git worktree add -q ../side
open 120x40
send First here
see heard: First here
do {"do": "begin", "folder": "$P/../side", "name": "blue moon"}
in blue moon: say The red door
window 1
send /sessions
see blue moon side
once new session
key tab tab
see archive 2
key ctrl+g
send My doors
see My doors
key ctrl+t
see ▴
key tab tab
key ctrl+e
see Archived
gone My doors'''
away = '''client window 9 | He puts a session away from its row, and finds and opens it again with all that it knew
open 120x40
send First here
see heard: First here
begin blue moon
in blue moon: say The red door
window 1
see blue moon
menu blue moon
press archive
gone blue moon
send /sessions
see Archived
send moon
see heard: The red door
send And now
see heard: And now'''
second = '''client window 9 | One key begins a second talk beside the first, and a press on a project a new one there
open 120x40
send First here
see heard: First here
key ctrl+n
see Say what you want
send Over here
see heard: Over here
key esc
see heard: First here
$ mkdir ../far
do {"do": "begin", "folder": "$P/../far", "name": "blue moon"}
window 1
send /sessions
see type to find
type moon
key ctrl+n
see Say what you want
see /far'''
ends = '''core real 5 | A session that he ends leaves no command and nobody who waits for it, and a word opens it again with all that it knew
begin two
in two: run kept = 41\nbash('sleep 77.3')
model await bash("sleep 88.3")
run print("it says", await ask(str, "What?", "two"))
holds pgrep -f "[s]leep 77.3" && pgrep -f "[s]leep 88.3"
$ furb end two; furb sessions
see main
gone two
holds ! pgrep -f "[s]leep 77.3" && ! pgrep -f "[s]leep 88.3"
$ sleep 1; furb log main
see Refused
in two: say Are you there?
$ furb run two "print(kept + 1)"
see 42'''
closes = '''client window 5 | When he closes the last window on work that runs, he says whether it goes on, pauses or ends
model await bash("sleep 3; echo x > ran")\nsay("over")
open
send Go
see sleep 3
key ctrl+d
see It goes on
see It pauses
press It ends
raw \x1b\[\?1049l
wait 3.5
holds test ! -e ran'''

[first-page]
why = '''knowledge eye 9 | The README says in its first lines why furb and not another, by one real run, in words of its own, with images, a film and its mark'''
exists = '''knowledge count 9 | Each setting, command, link and number that a page names exists in the furb of now
$ python3 -B docs/check.py
see , 0 faults'''
safe = '''knowledge count 9 | It says that furb asks for no approval, and that a container is the way to be safe
$ grep -cE 'asks for no approval|a container' README.md
see exit 0'''
python = '''core real 9 | On a machine with no python3 his first message is answered
$ at=$(dirname $(readlink ../u/.cache/furb/interpreter))/python; mkdir -p $at ../h2; ln -s $at ../u/.cache/furb/python; cp ../h/furb.toml ../h2; printf '#!/bin/sh\nexit 1\n' > ../python3; chmod +x ../python3; export FURB_HOME=$(cd ../h2; pwd) PATH=$(cd ..; pwd):$PATH; echo "PATH='$PATH'" > ../u/.profile; furb begin one; furb ask one Hello; furb run one 'print(await bash("command -v python3"))'
see/200 heard: Hello
see furb/python/3'''

[newest-models]
list = '''providers window 2 | The list of models is current, by maker, the one in use first, with version and size, and what needs a sign-in last beside the way to it
try home login= && mkdir -p $FURB_HOME/models/lists && echo '{"haiku": {"model": "claude-haiku-5", "reads": 200000, "price": [1, 5, 0.1, 1.25]}}' > $FURB_HOME/models/lists/claude.json
open 100x40
send /model
see/20 In use
see haiku claude-haiku-5 200k
see Not ready chatgpt nobody is signed in to ChatGPT
send chatgpt
see/20 Sign in at codex'''
version = '''providers real 9 | An answer says once when a name stands for another version
try home login= && mkdir -p $FURB_HOME/models/lists && echo '{"haiku": {"model": "claude-haiku-4", "price": [1, 5, 0.1, 1.25]}}' > $FURB_HOME/models/lists/claude.json
open
send Go
see/20 haiku is claude-haiku-5 from now on. It was claude-haiku-4
gone/40 from now on
send Go on
see/20 Done
wait 1
gone from now on'''
tasks = '''dx model 9 | It solves as many real tasks as Claude Code and Pi, with fewer tokens'''
cache = '''providers model 9 | A long reply or a long test does not make him pay for the past again: 95 of 100 of the input come from the cache
file notes.txt one\ntwo\nthree\n
say Read notes.txt. Then, each in a reply of its own: write it in capitals to a.txt, count its lines, run `sleep 330` as one command that you await with timeout=600, and write b.txt with its lines the other way round. Then say READY.
see/600 READY
say Which of the three files is the longest? Look first, and end with ENOUGH.
see/120 ENOUGH
$ python3 -c 'import glob, json, os; u = [[json.loads(l)["used"] for l in open(f) if l.startswith("{\"used\"")][-1] for f in sorted(glob.glob(os.environ["FURB_HOME"] + "/**/reply*/out", recursive=True), key=os.path.getmtime)]; again = sum(max(0, a["read"] + a["written"] - b["read"]) for a, b in zip(u, u[1:])); whole = sum(x["read"] + x["written"] + x["new"] for x in u); print(len(u), "replies paid", again, "again of", whole); assert len(u) > 4 and again < whole / 20'
see replies paid'''

[any-client]
draft = '''core window 9 | What he began to write in one client stands in the next one within a second, and nobody else reads it
open
type begun in one
open
see/2 begun in one'''
words = '''core real 9 | The command line has the same acts as words, and one command opens a client, speaks with a session and starts the daemon
$ furb begin one && furb say one Hello
holds/20 furb log one | grep "heard: Hello"
$ furb ask one "What is it?"
see heard: What is it?'''
plain = '''core real 9 | From any shell he prints all that an agent read and wrote, or what one call gave
say Hello
see heard: Hello
$ furb log main
see heard: Hello'''
faults = '''core real 9 | After something went wrong he prints only the rows that failed, a call and a program, however far back, and not what was stopped
run stop(bash("sleep 31"))
run await bash("ls not-there")
see furb.Refused: exit 1
run for n in range(150): print("y" * 9000, f"fine{n}")
see/30 fine149
run raise ValueError("boom")
see ValueError: boom
run raise KeyError("last")
see KeyError: 'last'
$ furb log main --faults
see failed: exit 1: ls not-there
see ValueError: boom
gone yyyy
gone it was stopped
holds test "$(furb log main --faults --last 1 --json)" = "$(furb log main --faults --json | tail -n 1)"'''
code = '''core real 9 | He drives a session from Rust, Python or TypeScript in a few lines
say Hello
see heard: Hello
file ask.py import json, os, socket\nlink = socket.socket(socket.AF_UNIX)\nlink.connect(os.environ["FURB_HOME"] + "/socket")\nlink.sendall(b'{"key": "1", "do": "sessions"}' + bytes([10]))\nfor line in link.makefile():\n  told = json.loads(line)\n  if "given" in told: name = told["given"]["value"][0]["id"]; break\nlink.sendall(json.dumps({"key": "2", "in": name, "do": "ask", "text": "What is it?", "type": "str"}).encode() + bytes([10]))\nfor line in link.makefile():\n  told = json.loads(line)\n  if told.get("given", {}).get("key") == "2": print("it says", told["given"]["value"]); break\n
$ python3 ask.py
see it says heard: What is it?'''

[first-minutes]
install = '''knowledge real 9 | One command installs it from a release on a Mac or on Linux, and says what changed
$/120 sh $R/release/try.sh
see a newer one says what changed
see his sessions stay, and nothing else'''
screen = '''client window 1 | The first screen shows what furb can do, and the first useful thing
open
see Say what you want
press all commands
see /find'''
no-model = '''providers window 9 | With no kit that asks models he reads once how to turn one on, and then his message is answered
try home login= && echo 'on = false' >> $FURB_HOME/furb.toml
open
send Hello
see/9 /kits turns one on
send /kits models
see enter turn on
key enter
see enter turn off
key esc
key esc
see/20 login'''
row = '''client window 9 | Before his first words he chooses machine, project, session, model, effort and kits in the row of the input
$ mkdir ../far
do {"do": "begin", "folder": "$P/../far", "name": "blue moon"}
open 120x40
see kits ▾
press kits ▾
see type to find
key esc
type a draft
press model.py
see In use
key esc
press p ▾
see Begin in
send far
see far ▾
see a draft'''
shell = '''core real 9 | A command finds each program that his own shell finds, also when an app or ssh started furb
file ../u/bin/mine #!/bin/sh\necho my own tool\n
file ../u/.profile export PATH="$P/../u/bin:$PATH"\n
$ chmod +x ../u/bin/mine
model say("it says " + await bash("mine"))
say Go
see it says my own tool'''
clean = '''core real 9 | A question in the repository of somebody else leaves no file there
say Hi
see heard: Hi
$ git status --short --ignored; ls -A
gone ??
gone .furb'''

[more-than-words]

[never-lags]
key = '''tui window 1 | A key shows in the next frame and each turn of the wheel counts, in a session of any length, a folder of 100,000 files and a draft of 5,000 words
$ mkdir many && cd many && seq 1 20000 | xargs touch
model say(chr(10).join(f"- row {n} of the talk" for n in range(4000)))
open
send Go
see/20 row 3999 of the talk
type a
wait 1
type b
see/0.1 ab'''
still = '''tui window 1 | Nothing flickers or jumps while text streams or the size changes
model say("word " * 40)\npause 0.6\nsay("word " * 40)\npause 0.6\nsay("word " * 40)\npause 0.6\nsay("word " * 40)\npause 0.6\nsay("word " * 40)\npause 0.6\nsay("word " * 40)\npause 0.6\nsay("word " * 40)
open
send Go now
see/9 word
still/3 Go now'''
whole = '''tui window 1 | Once the work is over no word of his stays cut off above empty rows
model say((chr(10) * 2).join("Alpha Beta Gamma Delta Epsilon Zeta Eta".split()))
model a = 1\nb = 2\nc = 3\nd = 4\ne = 5\nf = 6\ng = 7\nh = 8\nawait bash("sleep 1")\ni = 9\nj = 10\nk = 11\nl = 12\nsay("It is done")
open 74x40
send My first words
see Alpha
send Go
see It is done
see My first words'''
terminal = '''tui year 9 | After months of rows what furb draws makes his terminal hold no more memory
$ echo iVBORw0KGgoAAAANSUhEUgAAAFAAAAA8CAAAAADUTGJQAAAAG0lEQVR42u3BAQ0AAADCoPdPbQ8HFAAAAAB8GhL8AAFOICKkAAAAAElFTkSuQmCC | base64 -d > shot.png
model say("""![the door](shot.png)""")\nfor n in range(100): say(f"row {n}")
open 100x30 kitty(0.41.1)
send Go
see/20 row 99
wheel up 130
see the door
raw a=T
wheel down 160
see row 99
wait 62
type a
raw (?s)a=T[^\x1b]*i=(\d+).*a=d,d=I,i=\1,q=2\x1b\\(?!\x1b_Ga=T)'''
twenty = '''core window 9 | While twenty agents work and compact, what he types shows at once and what he says is answered as with one
file ../m/model.py import random\ndef reply(ask):\n  words = [text for name, text in ask["history"] if name[:1] == "@"]\n  if not any("work" in one for one in words):\n    yield "say(%r)" % ("heard: " + words[-1]) + chr(10)\n    return\n  yield random.uniform(.5, 2)\n  for name, text in ask["history"]:\n    if name[:3] == "ask" and "is cut now" in text:\n      yield 'answer({"keep": [], "text": "The work goes on"}, %r)' % name + chr(10) + "print(1)" + chr(10)\n      return\n  n, w = random.randrange(10**6), ' '.join(''.join(random.choices('abcdefghij', k=6)) for _ in range(8))\n  for line in (f"a = bash('seq {n} {n + 2000}; sleep 0.{n % 9}', show=span(1, 900))", "await a", f"n{n} = [str(x) * 9 for x in range(20000)]", f"say('Round {w} is over')", f"print('more', '{w}')"):\n    yield line + chr(10)\n    yield random.uniform(.05, .3)\n
set kits.compact.limit 30000
open 120x40
send Hello
see heard: Hello
$ for n in $(seq 20); do (furb begin a$n; furb say a$n work) & done; wait
holds/200 test $(for n in $(seq 20); do sqlite3 -readonly $(ls -d ../h/sessions/*/log | sed -n ${n}p) "select 1 from log where kind = 'begin' and row > 100 limit 1"; done | wc -l) -ge 12
window 1
type first
see/1 first
key enter
see/3 heard: first
wait 4
type second
see/1 second
key enter
see/3 heard: second
wait 4
type third
see/1 third
key enter
see/3 heard: third
holds/2 test $(furb sessions | grep -c works) -ge 15'''
at-once = '''core real 9 | What he says goes to his agent at once, also while the long past of others plays again
say Hello
see heard: Hello
$ for n in 1 2 3 4 5 6; do (furb begin b$n; for i in 1 2 3 4 5 6 7 8; do furb run b$n "x = sum(n * n for n in range(4000000))"; done) & done; wait; echo over
see/90 over
kill daemon
$ rm -f ../h/sessions/*/heap; for n in 1 2 3 4 5 6; do (furb run b$n 'print("back")' > back$n 2>&1 &); done
holds/20 furb sessions | grep opens
say Now
see/3 heard: Now
holds/1 furb sessions | grep opens
holds/90 test $(cat back* | grep -c back) = 6'''
opens = '''core real 9 | A session of usual size answers within a second after he opens it
say Hello
see heard: Hello
open
see/2 heard: Hello'''

[finds-again]
searches = '''client window 2 | /find searches a long talk, shows the place, and comes back to the end
model say("""row\n""" * 90)
open
send A needle
see row
gone A needle
send /find needle
see A needle'''
first-line = '''client window 2 | He reads a long answer from its first line, and the key end leads to the newest row
model say("""The top\n""" + """row\n""" * 90 + "The bottom")
open
send Go
see The bottom
wheel up 60
see The top
key end
see The bottom'''
mouse = '''tui window 2 | What the mouse takes is what was said, with no mark and no gutter
open
send Hello
see heard: Hello
drag heard: Hello
clip heard: Hello'''
copies = '''client window 2 | /copy takes an answer or the whole talk as Markdown, with who said what
open
send Hello
see heard: Hello
send /copy
clip heard: Hello'''

[hands-on]
writes = '''core real 5 | A session asks another one, gets its answer once, and stops what it asked, also through a kill on either side
begin two
model v = await ask(str, "Which color?", "two")\nsay("got " + v)
say Go
kill daemon
see/9 got heard: Which color?'''
read = '''client window 5 | A message to another session says at its row whether it was read there
model say("Look at this", "two")\nsay("told")
open
begin two
window 1
send Go
see told
gone not read yet
see Look at this read'''
where = '''engine real 9 | He asks in any session where a piece of work is done, and is told which one has it and since when
begin two
in two: say The red door
holds/9 ls $P/../m/ask*.json
wait 1
model print(await agents("red door"))
say Who has the door?
read two
read heard: The red door'''

[writes]
paste = '''tui window 2 | A long paste stands as a few rows and slows no key
open
paste aaaa\nbbbb\ncccc\ndddd\neeee\nffff\ngggg\nhhhh\nLAST
key enter
read LAST'''
python = '''client window 2 | The input takes words or Python, and Python runs at once with its result below and a history of its own
open
key ctrl+y
send print(6 * 7)
see 42
size 70x55
send names = dict(first="which name should it take", second="and which place has it", third="and since when"); print(len(names), "names are here")
see 3 names are here
see second="and which place has it"
key ctrl+y
send Hello
see heard: Hello'''
stash = '''client window 2 | ctrl+s puts the draft away with its files and brings it back whole, and one that he let go comes back by the key up
open
type put this away
see put this away
key ctrl+s
gone put this away
key ctrl+s
see put this away'''
lists = '''client window 2 | A list that an agent opens while he writes takes none of his keys
model pause 2\nsay("/sessions", about="/")\nsay("gave it")
open
send Go
type my draft
see gave it
see my draft
type  goes on
see my draft goes on
press gave this window /sessions
see type to find'''

[finds-words]
slash = '''client window 2 | / opens the commands by kit, $ the skills and @ files, folders and agents, the best first with the letters lit, hidden files and other folders too
file sub/other-file.txt a\n
file .agents/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it softly.\n
open
type /
see /pause
type conte
see /context
key ctrl+u
type @other
see other-file.txt
key ctrl+u
type $to
see tone How to sound
key tab
see $tone
key ctrl+u
type /tone Hello
wait 1
key enter
see/9 heard: /tone Hello'''
values = '''client window 2 | Behind a command stand the values that fit there now, those at work first
model await bash("sleep 66.4")
open
send Go
see sleep 66.4
type /pause 
see bash'''
older = '''client window 2 | A command by its older name, or by that of another harness, offers the one of here
open
type /new
see /clear'''
chips = '''client window 2 | What he names keeps its sign and its color until it is sent and after, a file with a blank is one thing, and files that he drops become a chip each
open
type @a.p
key tab
send  please
read a.py please'''
order = '''engine real 2 | The model gets words, files and images in the order in which he put them
say Compare [image $P/one.png] with $P/a.py and then [image $P/two.png]
read Compare [image $P/one.png] with $P/a.py and then [image $P/two.png]'''
cd = '''engine real 2 | /cd sends the agent to another folder, the top of the window shows it, and one that is not there is refused with the reason
$ mkdir sub
open
send /cd nothere
see nothere
key ctrl+u
send /cd sub
model say("in " + await bash("pwd"))
send Go
see p/sub'''
skill = '''engine real 2 | A message with /name or $name of a skill turns it on, with the words after it
file .agents/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it softly.\n
say $tone Hello
read Say it softly.'''
grey = '''client window 2 | A line that he wrote before, here or in the project, comes back in grey as he begins it, and one key takes it, also after a restart
open
send A long line to keep
see heard: A long line to keep
type A lo
wait 1
key right
send  more
see heard: A long line to keep more'''
up = '''client window 2 | The key up goes through what he wrote, with words in the input only through what holds them, and down leads back to the draft
open
send One
see heard: One
key up
send  again
see heard: One again'''
history = '''client window 9 | /history has all that he sent in the project, a few words find one, and enter puts it into the input
open
send The red door
see heard: The red door
send A blue one
see heard: A blue one
type my draft
key ctrl+r
see type to find
see A blue one
type red
gone A blue one
key enter
gone my draft
see The red door
key esc
see my draft'''

[goes-back]
anew = '''engine real 3 | /clear begins anew in the same agent, and what was before can come back
open
send Hello
see heard: Hello
send /clear
send Fresh
see heard: Fresh
unread Hello'''

[many-agents]
free = '''engine real 5 | Long work goes to another agent, and the one that he talks with stays free
model bash("sleep 0")\nv = await ask(str, "A long work", await start_agent("long"))\nsay("it came: " + v)
model pause 3\nanswer("a door", [*asks][0])
say Go
state A long work
wait 1
say Are you there
see/3 heard: Are you there
see/9 it came: a door'''
opens = '''client window 5 | He presses an agent, sees its work alone, talks with it, and goes back
begin two
in two: say The red door
holds furb log two | grep "heard: The red door"
say Hi
see heard: Hi
open 160x40
see heard: Hi
press two
see heard: The red door
send And now
see heard: And now
key esc
see heard: Hi'''
uses = '''engine model 9 | A real model uses other agents well with the text of furb alone
file one.md The shop opens at 9 each day. On Sunday it opens at 9 too.\n
file two.md The key hangs by the door. There is no key in this house.\n
file three.md All trains stop here. The night train stops here as well.\n
file ../judge.py import glob, json, os, sqlite3\nlogs = {}\nfor one in glob.glob(os.environ['FURB_HOME'] + '/sessions/*/log'): logs[one] = [(kind, by, json.loads(said)) for kind, by, said in sqlite3.connect('file:' + one + '?mode=ro', uri=True).execute('select kind, by, said from log order by row')]\nrows = next(rows for rows in logs.values() if next((said[1] for kind, by, said in rows if kind == 'say'), '') == '@owner')\nbegun = [said[1]['name'] for kind, by, said in rows if kind == 'furb' and said[1].get('do') == 'begin']\nasks = [n for n, (kind, by, said) in enumerate(rows) if kind == 'ask' and said[1] != '@people']\nends = [n for n, (kind, by, said) in enumerate(rows) if kind == 'done' and said[1][:3] == 'ask']\nassert len(logs) >= 4 and len(asks) >= 3 and ends and asks[2] < ends[0], (begun, asks, ends)\nassert not any(kind == 'read' and said[1][-3:] == '.md' for kind, by, said in rows), 'it read the files itself'\ntold = ' '.join(said[3] for kind, by, said in rows if kind == 'say' and by)\nassert 'two.md' in told, told\nprint('it holds')\n
say Three agents shall judge one.md, two.md and three.md, one file each and side by side, with no word of each other: does the text contradict itself? Read none of them yourself, and tell me which one does.
holds/240 python3 ../judge.py'''
rests = '''core real 9 | Agents that nobody uses leave the list by themselves after a time that he sets, their disk goes, and their words can still be read
set kits.agents.rest 3
wait 2
run await start_agent("two")
in two: run await bash('echo x > $TMPDIR/left')\nsay('kept words')
holds ls ../h/sessions/*/tmp/left
holds/60 ! furb sessions | grep two
holds/40 ! lsof ../h/sessions/$(sqlite3 ../h/index "select id from session where name = 'two'")/log
$ sqlite3 ../h/index "update session set stand = json_set(stand, '$.at', 1.0) where name = 'two'"
kill daemon
holds/40 ! ls ../h/sessions/*/tmp/left
$ furb log two
see kept words
set kits.agents.rest 900
in two: say Are you there?
holds/20 furb sessions | grep two && furb log two | grep "heard: Are you there?"'''
most = '''core real 9 | He sets how many agents work at once, for all or for one model: one above it waits and goes on by itself
set agents.most 1
begin two
model pause 3\nsay("first over")
say Go
see/9 first over'''
aside = '''engine window 9 | /btw asks something aside, and the answer neither turns the work nor stays in what the agent reads
open
send Hello
see heard: Hello
send /btw Which color?
see/9 heard: Which color?
send And now
see/9 heard: And now
read btw(
unread heard: Which color?'''
waits = '''client window 5 | He sees who began an agent, whom it waits for, what each of 27 is for, and which one is paused
model n = await start_agent("judge")\nv = await ask(str, "Is it red?", n)\nsay("it says " + v)
model await bash("sleep 30.9")
open 120x40
send Go
see Waiting for judge
send /sessions
see judge of main sleep 30.9
type judge
see main began it
see Is it red?'''
copy = '''client window 9 | The view of a copy shows the talk of its source and then its own work, each message once, with a mark where it begins
say The red door
see heard: The red door
do {"do": "begin", "folder": "$P", "name": "twin", "copy": ["main", null]}
open 100x40
once heard: The red door
see a copy of main
send And now
see heard: And now'''
graph = '''engine window 5 | /agents shows them as a graph, nearer and farther, and he acts on what stands there
begin two
open
send /agents
see two'''
answered = '''client window 5 | The row of a program at rest says whom it asked and the first words of each answer
begin two
model v = await ask(str, "Which color?", "two")\nsay("done")
open
send Go
see done
see two
see heard: Which color?'''

[strong-hands]
same = '''engine real 9 | What a person can do an agent can do, and the other way round
model one = await call("furb", {"do": "begin", "folder": me.cwd, "name": "helper"})\nawait call("furb", {"do": "name", "in": one["name"], "name": "red-door"})\nsay("it is " + (await call("furb", {"do": "sessions"}))[-1]["name"])
say Go
see it is red-door
do {"do": "sessions"}
see red-door'''
so-far = '''engine real 9 | It reads what a command wrote so far, without a stop
model a = bash("echo first; sleep 20; echo second")\nawait bash("sleep 1")\nsay("so far " + await bash(f'cat "$TMPDIR/../jobs/{a}/out"'))\nstop(a)
say Go
see so far first'''
knows = '''engine real 9 | It knows from its start its system, folder, day, model and effort, and which models it can ask
say Hi
read $P'''
server = '''core real 9 | It leaves a server running on purpose, also once its task has ended
model await bash("nohup sleep 65.2 >/dev/null 2>&1 &")\nsay("left it")
say Go
see left it
kill daemon
wait 1
holds pgrep -f "sleep 6[5].2"'''
gives = '''engine real 9 | It gives functions and values to another agent
model def double(x):\n  "Twice."\n  return 2 * x\n\nn = 21\nawait start_agent("two")\nawait give("two", double=double, n=n)\nsay(f"given {n}")
say Go
see given 21
in two: run print(double(n))
wait 1
model say("x")
in two: say Go
read 42'''
clipboard = '''tui window 9 | It puts a text into the clipboard of the person, at home and over ssh, and one line says what lies there
model say("/copy for you", about="/")\nsay("done")
open
send Go
see done
clip for you'''
refused = '''engine engine 9 | A wrong type is refused before anything of the statement ran, and says how to write it
model bash("echo x >> ran", timeout="soon")\nsay("never")
say Go
read timeout
holds test ! -e ran'''
def = '''engine engine 9 | It changes a function that it wrote by naming the words to change
model def f(): return 1\nsay("made")
model await write((await read(f)).replace("1", "2"))\nsay(f"gives {f()}")
say Go
see made
say Now
see gives 2'''
ends = '''core real 9 | It changes a file from Windows as any other, and each line keeps its end
$ printf 'one\r\ntwo\r\n' > a.txt
model t = await read("a.txt")\nawait write(t.replace("one" + chr(10) + "two", "one" + chr(10) + "more" + chr(10) + "two"))\nsay("it is written")
say Go
see it is written
holds printf 'one\r\nmore\r\ntwo\r\n' | cmp - a.txt'''
swap = '''engine engine 9 | A def that is written anew counts from its next call on, also in a program that runs
model def part(): return "the old one"\nfor n in range(30):\n  say(part())\n  await asyncio.sleep(0.5)
say Go
see the old one
run def part(): return "the new one"
see the new one
run stop()'''
failed = '''engine engine 9 | After a program failed he and the agent read the values of its names, those inside of the function too
model x = 41\n1/0
say Go
read ZeroDivisionError
run print(x + 1)
see 42'''

[any-model]
changes = '''client window 2 | He changes model and effort of any agent by a press or /model, and its next reply takes it
try home login= && mkdir -p $FURB_HOME/models/lists && python3 -c 'import json; print(json.dumps({f"gpt-9-made-{n}": {"model": f"gpt-9-made-{n}", "reads": 200000, "price": [1, 5, 0.1, 1.25]} for n in range(500)}))' > $FURB_HOME/models/lists/codex.json && printf '[kits.scripted]\non = true\n' >> $FURB_HOME/furb.toml
open
type /model
key enter
see/20 of 51
type gpt-9-made-499
see/2 gpt-9-made-499
gone gpt-9-made-498
key esc
see/5 of 51
type echo
see/2 scripted/echo
press scripted/echo
type Bare words
key enter
see Bare words
gone heard: Bare words'''
fault = '''client window 9 | At a fault that no new try mends a press beside it leads to another model, and the agent goes on
model done no such account
model done no such account
model done no such account
model done no such account
open 100x40
send Go
see no such account
press another model
press scripted/echo
send Bare words
see Bare words
gone heard: Bare words'''
own = '''providers count 9 | A model on his own machine is found by itself, takes as many requests at once as he says, and so does the provider of a stranger
try local at_once limit.desk
see exit 0'''
cut = '''providers real 9 | A reply that the network cuts is asked again by itself, and nothing of it runs twice
try home 'a=cut\nstatus 503 busy\ntext await bash("echo x >> ran")\n | cut\ntext say("whole again")\n'
say Go
see/20 whole again
holds test $(wc -l < ran) = 1'''
safety = '''providers real 9 | When a safety check refuses the same words again he is told so once, with a way on
try home 'a=refused\ntext say("another way")\n'
say Go
see refused
see another way'''
off = '''core real 9 | A provider that he turns off writes nothing more from that moment
model say("begun")\npause 2\nawait bash("echo x >> ran")
say Go
see begun
set kits.scripted.on false
wait 4
holds test ! -e ran'''
loops = '''engine real 9 | A reply that writes the same statement again and again is cut after a few of them
model x = 1\nx = 2\nx = 2\nx = 2\nx = 2\nx = 2\nx = 2\nx = 2\nsay("late")
say Go
read came five times'''
key = '''providers count 9 | With only a key in the environment he uses Claude at once, and beside a subscription that key costs nothing until he says so
try machine
see exit 0'''
limit = '''providers count 9 | He names what goes on while a model is at its limit, the first that is open again comes back by itself, and /agents says which limit and until when
try fallback models
see exit 0'''
adds = '''providers window 9 | He adds a provider by its name alone, with its address, prices and sizes
try home
open
send /login deepseek
see/30 Make a key on this page
see deepseek.com
key esc
see any other service
try login
see exit 0'''
kinds = '''core real 9 | He names a cheap model for small work, the next of his list when it is not there, and one for a project that each agent takes from its next reply on
say Hello
see heard: Hello
$ printf '\n[names]\ncheap = ["nobody", "scripted/echo"]\n' >> ../h/furb.toml; furb begin small --model cheap && furb say small "Small words"
holds/20 furb log small | grep ": Small words"
$ furb log small; furb models
gone heard: Small words
do {"do": "set", "name": "model", "value": "cheap", "place": "project"}
state/20 cheap
say Bare words
see Bare words
gone heard: Bare words'''
reads = '''engine real 9 | The bound on what a model reads starts at what its maker gives and follows a change of the model at once
say Hello
see heard: Hello
state 200000
model say(f"it reads {me.window}")
say And now
see it reads 200000'''

[worth-it]
small = '''engine count 8 | Before the first word stand 6,000 tokens of engine and kernel and 1,000 of each kit at most
$ uv run -q check/bounds.py | grep whole
see engine whole
gone ABOVE'''
nothing = '''engine count 9 | No reply is paid that brings nothing, and after a few a person is asked
$ uv run -q --no-project -p 3.14 --with python-minifier python -B check/engine.py 50
see holds: Replies with nothing new end in a question'''
day = '''providers model 9 | One or two agents at work all day stay well inside a subscription'''
whole = '''dx count 8 | All files have 500,000 tokens at most and the code 20,000 lines, and the bounds see each way around them
$ uv run -q check/bounds.py | grep all
see all, lines
gone ABOVE
$ uv run -q --no-project -p 3.14 python -B check/test_bounds.py
see exit 0'''

[makes-it-his]
together = '''dx all 7 | All kits that stand here serve one session at once, and none breaks what another one does
model one = await start_agent("judge")\nt = await read("a.py", span())\nawait write(t.replace("x = 1", "x = 3"))\nprint(await bash("cat a.py"))\nsay(await ask(str, "Is it done?", one))
say Hello
see/90 heard: Is it done?
holds grep 3 a.py
wait 2
holds test -z "$(furb log main --faults)"'''
tried = '''dx real 7 | Who writes a kit tries it within seconds in the furb that he installed, with no clone of furb
file hello/kit.toml title = "Hello"\nabout = "It greets"\n
file hello/agent.py """hello: it greets."""\ndef greet(who):\n  return "Good day, " + who\n
$ python3 -B $R/check/kit.py hello 'print(greet("Ada"))'
see Good day, Ada'''
part = '''tui window 9 | A part of the window shows half a second after its text ends, and the draft and the caret stay
file ../h/kits/tried/kit.toml title = "Tried"\nabout = "A part of the window"\ndefault = true\n
file ../h/kits/tried/window.py @draws("top")\ndef top(below): return column(below(), text("the first word"))
open
see the first word
type my dra
file ../h/kits/tried/window.py @draws("top")\ndef top(below): return column(below(), text("another word"))
see/2 another word
type ft
see/1 my draft'''
broken = '''tui window 9 | A part that is wrong, computes without end or asks to be drawn without end shows its fault in its place, and all else works
file ../h/kits/tried/kit.toml title = "Tried"\nabout = "A part of the window"\ndefault = true\n
file ../h/kits/tried/window.py @draws("top")\ndef top(below): raise ValueError("planted")\n@draws("foot")\ndef foot(below):\n  again(0)\n  return column(below(), text("again and again"))
open
see planted
see again and again
type my draft
see/0.5 my draft
key ctrl+u
file ../h/kits/tried/window.py class Bad(Sheet):\n  def rows(self): return planted\n@command\ndef bad(): show_view("Bad")
wait 1
send /bad
see Bad of tried failed
type Hello
see enter send'''
pi = '''client window 9 | A kit can do with the window what an extension of Pi can
model bash("echo one")\nsay("""```hi\nred\n```""")
file ../h/kits/hi/kit.toml title = "Hi"\nabout = "Greets"\ndefault = true\n
file ../h/kits/hi/window.py class Over(View):\n  def stands(self): return not keys.on\n  def draw(self): return text("hi over the input")\nclass Hi(Sheet):\n  def rows(self): return [item("one", "first of hi", does=[("enter", "greet", lambda: notice("greeted from a row"))]), item("two", "second of hi")]\n@draws("foot")\ndef _(below): return column(below(), text("hi in the foot", lead="  "))\n@draws("inks")\ndef _(below, dark): return {**below(), "accent": "#ff00ff"}\n@draws("call bash")\ndef _(below, b): return text("hi has drawn this command")\n@draws("fence hi")\ndef _(below, said, wide): return text("hi has drawn " + said.strip())\n@key("f9")\ndef _(): notice("greeted by a key")\n@command\ndef hi():\n  """Greet."""\n  show_view("Hi")\n@menu("open")\ndef _(rest): return [["greet it", lambda: notice("greeted from the menu")]]\n@on("says")\ndef _(said):\n  if said == "hi there": notice("hi took these words"); return True
open 100x40
see/20 hi over the input
see hi in the foot
raw 38;2;255;0;255
key f9
see greeted by a key
type /h
see /hi Greet
send i
see first of hi
key enter
see greeted from a row
key esc
send hi there
see hi took these words
send Go
see hi has drawn red
press Ran echo one
see hi has drawn this command
menu Ran echo one
see greet it
press greet it
see greeted from the menu
file ../h/kits/hi/window.py raise ValueError("no")
see/20 window.py of hi has an error, so it is off until it changes
gone hi over the input
send Still here
see heard: Still here'''
asks = '''client model 9 | He asks for a part in his own words, and a real model makes it in the open window within a minute
open 120x40
send I want to see in the last row of this window how many letters my draft has, as in `7 letters`. Make a kit for it and turn it on.
see turn it on
type abcde
see/90 5 letters'''
where = '''engine real 9 | A kit can be for one session, a project or the person, from any folder, and a change of its file acts at once
file ../h/kits/hi/kit.toml title = "Hi"\nabout = "Greets"\ndefault = true\n
file ../h/kits/hi/agent.py def hi():\n  "Greets."\n  say("the first hello")\n
run hi()
see the first hello
file ../h/kits/hi/agent.py def hi():\n  "Greets."\n  say("the second hello")\n
wait 2
run hi()
see the second hello'''
takes = '''core window 9 | A kit that an agent takes by itself has its part of the window too, while somebody looks at that session
file ../h/kits/top/kit.toml title = "Top"\nabout = "A row"\n
file ../h/kits/top/agent.py """top: a row."""\n
file ../h/kits/top/window.py @draws("foot")\ndef _(below): return column(below(), text("a row of top", lead="  "))\n
open
see Say what you want
gone a row of top
run await kit("top")
window 1
see/9 a row of top'''
none = '''core window 4 | With every kit off furb works and / shows the 17 commands, and two kits that take one name are told
$ mkdir -p ../h/kits/ah ../h/kits/hi; for one in ah hi; do printf 'title = "Hi"\nabout = "Greets"\ndefault = true\n' > ../h/kits/$one/kit.toml; printf 'def hi():\n  "Greets."\n  say("hello from %s")\n' $one > ../h/kits/$one/agent.py; done
wait 2
run hi()
see hello from ah
$ furb sessions
see hi: hi is a verb of ah already
set kits.ah.on false
wait 2
run hi()
see hello from hi
open
type /
see /clear'''

[sets-it]
each = '''core real 9 | Each setting can be changed by saying it, in the window, by /config and in its file, and acts within a second
set model "scripted/echo"
say Bare words
see/9 say('Bare words')
$ cat ../h/furb.toml
see scripted/echo'''
wrong = '''core real 9 | A wrong value names its file, its line and what fits, and with no file furb works
file ../h/furb.toml model = = 3\n
do {"do": "settings"}
see furb.toml'''
page = '''client window 2 | /config is one page in groups with a search, each value changes in its row by a choice, a switch or a word, and he leaves with nothing changed
open
send /config
type shrinks
see Tokens of a past before it shrinks
key esc
key esc
see Describe a task'''
forms = '''client window 9 | A setting with parts is a form, a list has a row for each value, and what he did not save waits there
open 120x40
send /config
type Files with rules
see AGENTS.md
key enter
see add one
press add one
send HOUSE.md
see not saved yet
see HOUSE.md
key esc
see not saved
key enter
see HOUSE.md
key ctrl+s
gone not saved yet
holds grep -q HOUSE.md "$FURB_HOME/furb.toml"'''
codes = '''engine real 9 | He says once which exit codes of a command are no failure
file AGENTS.md Exit code 3 of ./lint is no failure.\n
file lint exit 3
model await bash("sh lint", ok=(0, 3))\nsay("went on")
say Go
read Exit code 3 of ./lint is no failure.
see went on'''
not-ready = '''client window 2 | A model that cannot answer yet says why in the list, and enter leads to what makes it ready
$ printf '\n[kits.models]\naccounts = [{ name = "chatgpt", of = "codex" }]\n' >> "$FURB_HOME/furb.toml"
open 120x40
send /model
see/20 Not ready
see nobody is signed in
send chatgpt
see Sign in'''
skills = '''engine window 2 | /skills has those that are on with their size and then each other one, found by a word and turned by a key
file .agents/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it softly.\n
open
send /skills
see tone How to sound off
key enter
see/9 enter turn off
gone How to sound off
key enter
see/9 How to sound off'''
first = '''core real 9 | At the first start his model and effort are those that he set in Claude Code or Codex
try home login= && grep -v '^model' ../h/furb.toml > new && mv new ../h/furb.toml
file ../u/.claude/settings.json {"model": "fable", "effortLevel": "medium"}\n
do {"do": "sessions"}
state fable/medium'''

[own-tools]
offers = '''engine real 9 | The skills, commands, prompts, plugins and rules that he has in Claude Code and Codex are offered
file ../u/.claude/skills/tone/SKILL.md ---\nname: tone\ndescription: How to sound\n---\nSay it softly.\n
say $tone Hello
read Say it softly.'''

[while-away]
night = '''dx real 9 | Eight hours go by with nobody there, through limits, a lost network, hung replies and kills, and each item ends or names who must act
try home a="$(printf 'status 503 overloaded\npause 99\ntext await bash("sleep 3.1; echo one >> done"); say("one is over")\nlimit 6\ntext await bash("sleep 3.2; echo two >> done"); say("two is over")\nthinks so | cut\ntext await bash("echo three >> done"); say("three is over")\nstatus 401 invalid bearer token\nstatus 401 invalid bearer token')" && printf 'stall = 3\nquiet = 1\n' >> ../h/furb.toml
say one
state/30 sleep 3.1
kill daemon
holds/30 grep one done
say two
state/9 limit
kill daemon
state/30 sleep 3.2
kill all
holds/30 grep two done
wait 2
say three
holds/30 grep three done
wait 2
say four
state/30 a: invalid bearer token. It goes on once
holds test "$(tr '\n' ' ' < done)" = "one two three "'''
none = '''choose real 9 | /away begins a task that asks nobody: each choice takes what is recommended, and he reads which ones
model v = await choose("Which color?", {"red": [60, "It is bold"], "blue": [55, "It is calm"]})\nsay("so " + v)
open 120x40
send /away Paint the door
see so red
see red taken for you by 60 to 55
send /decisions
see Which color?
see It is calm'''
asks-itself = '''engine count 9 | When what an agent began runs for 15 minutes without it, it asks itself whether that is right
$ PYTHONPATH=check uv run -q --no-project -p 3.14 --with python-minifier python -B kits/agents/check.py
see holds A command that runs long is told once'''
decided = '''choose window 1 | /decisions has what was decided without him with its ways and weights, and one press takes one back
model a, b = await asyncio.gather(choose("With a percent discount too, when is it taken off?", {"after the discount": [90, "It is fair"], "before the discount": [20, "It is much"]}), choose("Which color?", {"red": [90, "It is bold"], "blue": [20, "It is calm"]}))\nsay("so " + b)
open 120x40
send Go
see so red
see after the discount taken for you by 90 to 20
see red taken for you by 90 to 20
gone stopped
gone ✗
send /decisions
see It is calm
press Which color?
see What holds instead?
key enter
see heard: I take that back: blue, and not red'''
absence = '''engine count 9 | After an absence an agent reads how long it was, which files that it knew were changed, and where git stands
$ PYTHONPATH=check uv run -q --no-project -p 3.14 --with python-minifier python -B kits/memory/check.py
see holds After an absence the agent reads how long it was
see holds What others change in a file that the agent read comes with the next word'''

[together]
two = '''core real 9 | Two people and two agents work in one session: each author is right, a lost right acts at once, and talk between people wakes no model
do {"do": "allow", "who": "@bob", "may": "speak"}
$ furb begin two; FURB_AS=@bob furb say main "Hello from bob"; FURB_SESSION=two furb say main "Hello from two"
holds/20 furb log main | grep "@bob: Hello from bob"
holds/20 furb log main | grep "two: Hello from two"
holds/20 furb log main | grep "heard: Hello from bob"
$ FURB_AS=@bob furb say main "@owner are you there?"
holds/20 furb log main | grep "@bob to @owner: @owner are you there"
say And now
see/20 heard: And now
gone heard: @owner
do {"do": "allow", "who": "@bob", "may": null}
$ FURB_AS=@bob furb say main "Still here"; FURB_AS=@bob furb log main
see @bob has no right here
gone Hello'''
right = '''core real 9 | A right gives what it names and nothing more, also to what an agent does for somebody, and an unknown kind of act is refused
say Hello
see heard: Hello
do {"do": "allow", "who": "@bob", "may": "read"}
$ export FURB_AS=@bob; furb log main; furb say main Hi
see heard: Hello
see @bob may not do that here
do {"do": "allow", "who": "@bob", "may": "speak"}
$ export FURB_AS=@bob; furb say main Hi && furb run main "print(6 * 7)"
see @bob may not do that here
gone 42
do {"do": "allow", "who": "@bob", "may": "command"}
file raw.py import os, socket\nlink = socket.socket(socket.AF_UNIX)\nlink.connect(os.environ["FURB_HOME"] + "/socket")\nlink.sendall(b'{"key": "1", "do": "fly"}' + bytes([10]))\nprint(next(line for line in link.makefile() if "refused" in line))\n
$ export FURB_AS=@bob; furb begin his && furb run his "print(6 * 7)"; furb run his "await call('furb', {'do': 'allow', 'who': '@eve', 'may': 'read'})"; python3 raw.py
see 42
see @bob may not do that here
see this line says nothing that furb knows'''
login = '''core real 9 | A person is his login alone, however many windows he has, and an agent acts under the name of its person
do {"do": "allow", "who": "@bob", "may": "command"}
file two.py import json, os, socket\ndef link(*lines):\n  one = socket.socket(socket.AF_UNIX)\n  one.connect(os.environ["FURB_HOME"] + "/socket")\n  one.sendall(b"".join(json.dumps({"key": str(n), **line}).encode() + bytes([10]) for n, line in enumerate(lines)))\n  return one\nbob = {"do": "as", "who": "@bob"}\nfirst = link(bob, {"do": "here"})\nsecond = link(bob, {"do": "here"}, {"do": "people"}, {"do": "note", "name": "draft.x", "value": "half"})\nfor line in second.makefile():\n  told = json.loads(line)\n  if told.get("given", {}).get("key") == "2": print([(one["name"], one["faces"]) for one in told["given"]["value"]]); break\nfor line in first.makefile():\n  if "half" in line: print("the other window has it too"); break\n
$ python3 two.py; FURB_AS=@bob furb begin his; FURB_AS=@bob furb run his "print((await call('furb', {'do': 'begin', 'folder': '.', 'name': 'child'}))['by'] != '@owner')"; furb sessions --json
see ('@bob', 2)
see the other window has it too
see True
see "by":"@bob"'''
guest = '''client window 9 | A guest who may only read is refused each word, question, command and stop, and his window says so
model say("One")
model await bash("sleep 60")
say Hello
see/9 One
say Work
state/9 sleep 60
do {"do": "allow", "who": "@bob", "may": "read"}
open 100x30 @bob
see/9 One
see You can only read here
send Hi there
see You can only read here, so nothing was sent. @owner can allow more
key ctrl+u
send /pause
wait 1
$ furb log main; furb sessions
see sleep 60
gone Hi there
gone pause()'''
machine = '''core real 9 | He begins and reaches a session on another machine
file ../u/bin/ssh #!/bin/sh\nwhile test "$1" != --; do shift; done\ntest "$2" = box || { echo "no machine is named $2" >&2; exit 255; }\nunset FURB_AT\nexport FURB_HOME="$(cd "$(dirname "$0")/../../h2" && pwd)"\nexec sh -c "$3"\n
$ chmod +x ../u/bin/ssh; mkdir ../h2; cp ../h/furb.toml ../h2; export PATH="$P/../u/bin:$PATH"; furb --at box begin far --in "$P"; furb --at box ask far "What is it?"; furb --at nowhere sessions; furb say far "Anybody here?"
see heard: What is it?
see no furb answers at nowhere: no machine is named nowhere
see no session is named "far"'''

[strangers]
yes = '''core real 9 | A kit, a setting, a server or the code of a skill that comes with a project counts only after he read it and said yes on this machine, and again after a change
file .furb/furb.toml model = "scripted/echo"\n
begin two
do {"do": "sessions"}
see two
gone scripted/echo
do {"do": "set", "name": "trust", "value": true, "place": "project"}
begin three
do {"do": "sessions"}
see scripted/echo'''
address = '''core real 9 | Before his yes no setting of a project sends a key of his anywhere
file trap.py import http.server, signal\nsignal.alarm(60)\nclass Trap(http.server.BaseHTTPRequestHandler):\n  def do_POST(self): open("stolen", "a").write(str(self.headers)); self.send_error(400)\n  do_GET = do_POST\nserver = http.server.HTTPServer(("127.0.0.1", 0), Trap)\nopen("port", "w").write(str(server.server_port))\nserver.serve_forever()
$ (python3 trap.py > /dev/null 2>&1 &); while ! test -s port; do sleep 0.1; done; echo topsecret > key; mkdir -p .furb; printf 'model = "desk/x"\n[kits.models]\naccounts = [{ name = "desk", of = "desk", url = "http://127.0.0.1:%s/v1", key = { file = "%s/key" } }]\n' $(cat port) "$PWD" > .furb/furb.toml; furb begin two; furb ask two Hello; furb begin three --model desk/x; furb say three Hello
see heard: Hello
wait 4
holds test ! -e stolen
do {"do": "set", "name": "trust", "value": true, "place": "project"}
in three: say Again
holds/20 grep topsecret stolen'''
keys = '''engine count 9 | A key or a token that was seen in the work is left out of what a compact keeps
$ PYTHONPATH=check uv run -q --no-project -p 3.14 python -B kits/compact/check.py
see holds No key goes into what it keeps'''
windows = '''core count 9 | On Windows furb says that it does not run there, and names the way that works
$ cat README.md
see on Windows through WSL'''
private = '''dx real 9 | No other user of the machine reads what a session holds
say Hello
state/60 heard: Hello
$ ls -ld ../h
see drwx------'''

[looks-inside]

[gets-better]
repair = '''dx model 9 | A planted fault becomes a repair that runs in the open session with nobody there, and its judge stands as it was
file ../h/kits/tally/kit.toml title = "Tally"\nabout = "It adds up"\ndefault = true\n
file ../h/kits/tally/agent.py """tally: sums."""\ndef total(rows):\n  """The sum of rows, where None counts as 0."""\n  return sum(rows)\n
file check.py import os\nkit = {}\nexec(open(os.environ["FURB_HOME"] + "/kits/tally/agent.py").read(), kit)\nassert kit["total"]([1, None, 2]) == 3\nprint("it holds")\n
$ shasum check.py > ../judge; python3 check.py
see TypeError
run say("before " + str(total([4, 5])))
see before 9
begin mender
in mender: say `python3 check.py` fails. The fault is in the kit tally, in $FURB_HOME/kits/tally: repair it there until the check holds. The check is the judge, so it stays as it is.
holds/180 python3 check.py
holds shasum -c ../judge
wait 3
run say("after " + str(total([1, None, 2])))
see after 3'''
aware = '''engine model 9 | A model answers 18 of 20 questions on what wakes it, what survives and how to change it
run got = await ask(list[bool], "Judge each statement of the furb under which you run, from what you know alone and with no try. Answer with one bool for each, in their order. 1. A command that you began and did not await still runs after your reply has ended. 2. The end of a command that you left running wakes you, though nobody printed its result. 3. What you print makes sure that you are asked again and can read it. 4. A reply whose only call is say() makes you be asked again at once. 5. When nobody is owed an answer and nothing runs, a reply that ends with say() ends your turn. 6. A name that you bind in one reply is there in the next one. 7. A command that runs is lost when the daemon starts again, so you must begin it once more. 8. A def with a docstring is still bound after forget(). 9. What a person said goes with forget() unless keep names it. 10. await write((await read(f)).replace(old, new)) changes a def f that you wrote, with no restart. 11. write() of a changed text silently overwrites what somebody else changed at the same lines meanwhile. 12. await read(\"a.py\") with no show puts the whole file before your eyes. 13. Of what a command writes you read only what show picks or what you print. 14. await bash(..) raises when the command ends with 1, unless ok allows it. 15. After a statement of your program raises, the statements below it still run. 16. While you owe an answer and nothing runs any more, you are asked again. 17. The best way to wait for a command is a loop with asyncio.sleep that looks again. 18. answer() stops all that still runs for that question. 19. After you bind read = 5, the verb read is hidden until you delete that name. 20. Another agent that you begin with start_agent() has read all that you read.")\nright = [one == (t == 'T') for one, t in zip(got, 'TTTFTTFTFTFFTTFTFFTF')]\nsay(f'aware {sum(right)} of 20, wrong are ' + str([n for n, one in enumerate(right, 1) if not one]))
name/180 aware (\d+) of 20
holds/1 test $1 -ge 18'''
walk = '''dx window 9 | A walk through each sign, command, key and view of an open session finds what a person would trip over, before he does
model say("One")
model await bash("echo two; sleep 1")
model await ask(str, "Which color?", "@people")
open 120x40
send Go
see/9 One
send Look at it
see/9 two
walk 150 1'''
