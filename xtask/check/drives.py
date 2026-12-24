"""drives: does the client of each language in clients/ do what docs/drive.md shows?

  python3 xtask/check/drives.py [--seen]    with --seen it says how each planted fault shows

A person copies one file beside his program. So this takes each example out of the page, puts that file beside it, and runs it on a session whose model
is a script. A second program says each other word of the client. All languages must print the same, and each planted fault is a client that lacks one
part."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.drives]
# when = "after"
# builds = true
# split = 6
# reads = ["clients", "docs/drive.md", "xtask/check/scripted"]
# ///
import functools, os, pathlib, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from kills import ROOT, TMP, share
from usage import Place

BOUND = 30  # seconds for one program: a watch that goes on after its reader keeps it alive for ever
PYTHON = "/usr/bin/python3" if pathlib.Path("/usr/bin/python3").exists() else sys.executable  # 3.9 on macOS, the oldest that the client names
TARGET = ROOT / "target/drives"
CARGO = """[package]
name = "drives"
version = "0.0.0"
edition = "2024"
autobins = false
[[bin]]
name = "example"
path = "example.rs"
[[bin]]
name = "asks"
path = "asks.rs"
[[bin]]
name = "beside"
path = "beside.rs"
[dependencies]
serde = { version = "1", features = ["derive"] }
serde_json = "1"
[workspace]
"""

# The model gives a text back as it came, a list, or how much it has read. In the room it says one thing and then works on, until somebody stops it.
WORDS = """asked = furb.asking.get()
if asked.id == "room":
  work = bash("sleep 600")
  say("Done: " + [text for who, text in furb.history if who[0] == "@"][-1])
  await work
elif asked.answer_type is int: answer(len(furb.history))
elif asked.answer_type is str: answer([text for who, text in furb.history if who == asked.id][-1].rsplit("\\n[", 1)[0])
else: answer(["test_kill", "test_walk"])"""
EXAMPLE = "test_kill\ntest_walk\nDone: Make the first one faster, and say when it is done\n"

OTHERS = {  # by the language: each kind of ask, and then the words that a session beside this one needs
  "python": {"asks": r"""
from furb import Fault, Session
one = Session()
print(one.ask("--key \"é\"\n  and a second line"))
first, same, other = one.ask("How far?", "int", "k"), one.ask("How far?", "int", "k"), one.ask("How far?", "int", "l")
print(same - first, int(other > first))
try: one.ask("x", "no type")
except Fault as why: print(why)
""", "beside": r"""
from furb import Session, sessions
one = Session.begin("other")
print(*[row["folder"].rsplit("/")[-1] for row in sessions() if row["id"] == one.name])
print(Session.named(one.name).say("/config model"))
for entry in one.watch(1):
  print(entry["agent"], int(entry["row"] > 1))
  break
"""},
  "ts": {"asks": r"""
import { Session } from "./furb.ts";
const one = new Session();
console.log(await one.ask("--key \"é\"\n  and a second line"));
const [first, same, other] = [await one.ask<number>("How far?", "int", "k"), await one.ask<number>("How far?", "int", "k"), await one.ask<number>("How far?", "int", "l")];
console.log(same - first, Number(other > first));
await one.ask("x", "no type").catch((why) => console.log(why.message));
""", "beside": r"""
import { Session, sessions } from "./furb.ts";
const one = await Session.begin("other");
console.log(...(await sessions()).filter((row) => row.id === one.name).map((row) => row.folder.split("/").pop()));
console.log(await Session.named(one.name).say("/config model"));
for await (const entry of await one.watch(1)) {
  console.log(entry.agent, Number(entry.row > 1));
  break;
}
"""},
  "rust": {"asks": r"""
mod furb;
use furb::Session;
fn main() -> std::io::Result<()> {
  let one = Session::of(".");
  println!("{}", one.ask::<String>("--key \"é\"\n  and a second line", "str", None)?);
  let how = |key| one.ask::<i64>("How far?", "int", Some(key));
  let (first, same, other) = (how("k")?, how("k")?, how("l")?);
  println!("{} {}", same - first, i32::from(other > first));
  if let Err(why) = one.ask::<String>("x", "no type", None) { println!("{why}"); }
  Ok(())
}
""", "beside": r"""
mod furb;
use furb::{Session, sessions};
fn main() -> std::io::Result<()> {
  let one = Session::begin("other")?;
  for row in sessions()? {
    if row["id"].as_str() == one.name.as_deref() { println!("{}", row["folder"].as_str().unwrap().rsplit('/').next().unwrap()); }
  }
  println!("{}", Session::named(one.name.clone().unwrap()).say("/config model", None)?);
  let entry = one.watch(1)?.next().unwrap()?;
  println!("{} {}", entry.agent, i32::from(entry.row > 1));
  Ok(())
}
"""},
}
NAMED = {"python": "py", "ts": "ts", "rust": "rs"}
PLANTS = {  # by the program that must show it: what each client says in place of what
  "example": {
    "a stop stops nothing": {"python": ('self._call("stop")', '""'), "ts": ('furb(this.#words("stop"), this.folder)', 'Promise.resolve("")'), "rust": ('furb(&self.folder, &self.words(&["stop"]), "")', "Ok(String::new())")},
  },
  "asks": {
    "the type is not said": {"python": ('f"--type={type}", ', ""), "ts": ("`--type=${type}`, ", ""), "rust": ('format!("--type={kind}")', 'format!("--type=str")')},
    "a key is not said": {"python": ('*([f"--key={key}"] if key else []), ', ""), "ts": ("`--type=${type}`, ...(key ? [`--key=${key}`] : [])", "`--type=${type}`"), "rust": (".chain(key_is.as_deref())", ".chain(key_is.as_deref().filter(|_| false))")},
    "a refusal is no error": {"python": ("if got.returncode: raise", "if got.returncode > 9: raise"), "ts": ("throw new Error(why.stderr", "return why; throw new Error(why.stderr"), "rust": ("if !got.status.success()", "if got.status.code() > Some(9)")},
  },
  "beside": {},
}

def example(language):
  page = (ROOT / "docs/drive.md").read_text()
  shown = re.findall(rf"^```{language}\n(.*?)^```$", page, re.M | re.S)
  if len(shown) != 1: raise SystemExit(f"FAULT docs/drive.md shows {len(shown)} examples in {language}, and not 1")
  return shown[0]

class Program(Place):
  """A folder with a session, in which a person writes programs in one language."""
  def __init__(self, folder, language):
    super().__init__(folder)
    self.language, self.end = language, NAMED[language]
    (folder / "h/kits/scripted/words").write_text(WORDS)
    (self.work / "other").mkdir()
    self.code = TARGET / f"{os.getpid()}-{folder.name}" if language == "rust" else self.work  # below the workspace, whose toolchain it takes
    self.code.mkdir(parents=True, exist_ok=True)
    for name, text in ("example", example(language)), *OTHERS[language].items(): (self.code / f"{name}.{self.end}").write_text(text)
    if language == "rust":
      (self.code / "Cargo.toml").write_text(CARGO)
      shutil.copy(ROOT / "Cargo.lock", self.code)

  def play(self, name, client):
    """What a program prints beside this text of the client, or why it does not run."""
    (self.code / f"furb.{self.end}").write_text(client)
    words = {"python": [PYTHON, f"{name}.py"], "ts": ["node", f"{name}.ts"], "rust": [str(TARGET / "debug" / name)]}[self.language]
    if self.language == "rust":
      built = subprocess.run(["cargo", "build", "-q", "--offline", "--target-dir", str(TARGET), "--bin", name], cwd=self.code, capture_output=True, text=True)
      if built.returncode: return f"it does not build: {built.stderr[-1500:]}"
    try: got = subprocess.run(words, cwd=self.work, env={**self.env, "FURB": self.program}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=BOUND)
    except subprocess.TimeoutExpired as why: return f"it did not end in {BOUND} s, after {(why.stdout or b'').decode()!r}"
    return got.stdout if got.returncode == 0 else f"{got.stdout}exit {got.returncode}: {got.stderr[-1500:]}"

  def example(self, client):
    """What is wrong with the example of the page beside this client."""
    if (got := self.play("example", client)) != EXAMPLE: return f"the example of docs/drive.md prints {got!r} and not {EXAMPLE!r}"
    runs = lambda: self.rows("select name from call join entry on entry.row = call.row where entry.kind = 'bash' and entry.said like '%sleep 600%'")
    end = time.monotonic() + 5
    while (left := runs()) and time.monotonic() < end: time.sleep(0.1)
    return left and f"after its stop these go on: {left}"

  @functools.cached_property
  def refused(self): return self.furb([self.program], "ask", "--type", "no type", "x")[2].removeprefix("furb: ")

  def asks(self, client):
    """What is wrong with the asks of this client: one with words that look like an option, one with a type, one with a key, and one that furb refuses."""
    got, want = self.play("asks", client), f"""--key "é"\n  and a second line\n0 1\n{self.refused}"""  # in this order, since furb tells the first who asks that a session begins
    return got != want and f"its asks print {got!r} and not {want!r}"

  def beside(self, client):
    """What is wrong with one more session of this client, which it begins, finds, names and watches."""
    want = "other\n" + self.furb([self.program], "say", "/config model")[1] + "main 1\n"
    return (got := self.play("beside", client)) != want and f"with one more session it prints {got!r} and not {want!r}"

  def clean(self):
    super().clean()
    if self.language == "rust": shutil.rmtree(self.code, ignore_errors=True)

def judge(folder, language, programs):
  """The faults of one language in these programs, each in a sentence."""
  place, client, wrong = Program(folder, language), (ROOT / f"clients/furb.{NAMED[language]}").read_text(), []
  try:
    for program in programs:
      if told := getattr(place, program)(client): return [f"{language}: {told}"]
      for name, words in PLANTS[program].items():
        old, new = words[language]
        if client.count(old) != 1: wrong.append(f"{language}: a planted fault finds its words {client.count(old)} times: {name}")
        elif not (seen := getattr(place, program)(client.replace(old, new))): wrong.append(f"{language}: a planted fault is not seen: {name}")
        elif "does not build" in seen: wrong.append(f"{language}: a planted fault does not build: {name}: {seen}")
        elif "--seen" in sys.argv: print(f"{language}: {name}: {seen[:300]}")
  finally: place.clean()
  return wrong

def main():
  base = TMP / f"furb-drives/{os.getpid()}"
  mine = share([(language, programs) for programs in (("example",), ("asks", "beside")) for language in NAMED])  # each with a session of its own
  with ThreadPoolExecutor(len(mine)) as pool: wrong = [*pool.map(lambda one: judge(base / f"{NAMED[one[0]]}{len(one[1])}", *one), mine)]
  shutil.rmtree(base, ignore_errors=True)
  print(f"{len({one for one, _ in mine} - {one for (one, _), told in zip(mine, wrong) if told})} languages answered, with {sum(len(PLANTS[program]) for _, programs in mine for program in programs)} planted faults")
  for told in sum(wrong, []): print(f"FAULT {told}")
  return any(wrong)

if __name__ == "__main__": sys.exit(main())
