//! window: what a person sees when he types `furb`. Its widgets are Python in a sandbox of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod counts;
mod draw;
mod link;
mod memory;
mod program;
mod sent;
mod slot;
mod term;

use crate::{Fault, Here, Result, tree::Tree};
use bumpalo::Bump;
use furb_config::{Config, Mark, Shipped, stamp};
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_machine::{files::{self, Kind}, job, now};
use futures_executor::block_on;
use draw::{Painter, still};
use link::Link;
use memory::{Made, Memory};
use program::{Program, wait};
use sent::Sent;
use slot::{Found, Slot, Stored};
use rustix::event::{PollFd, PollFlags, Timespec};
use serde::Serialize;
use serde_json::{Value, json, value::{RawValue, to_raw_value}};
use std::{collections::{BTreeMap, BTreeSet}, env, ffi::{OsStr, OsString}, fmt::{self, Write as _}, fs, io::{self, Write as _}, iter, mem, os::unix::process::CommandExt as _, path::{Path, PathBuf}, process::{self, Child, Command, Stdio}, thread, time::{Duration, SystemTime}};
use term::{Input, Term};

/// How often it looks for a new text of a widget, and for the size of a terminal that does not tell it.
const WATCH: f64 = 0.25;
/// The seconds between two pictures of what moves, where the terminal stands behind ssh.
const FAR: f64 = 0.1;
/// How long a changed draft may stand in memory alone, since a kill takes what stands there.
const PAUSE: f64 = 0.1;
/// How long the pointer rests on a thing before its widgets hear of it.
const REST: f64 = 0.35;
/// The seconds between two pictures of what moves by itself.
const PICTURE: f64 = 1.0 / 30.0;
/// How long he did nothing before the widgets are copied for the next window, since that takes as long as some frames.
const REMEMBERS: f64 = 3.0;
/// How long two presses in one place count as one of two.
const TWICE: f64 = 0.4;
/// How often the feed moves by a row while a drag stands at its edge.
const PULL: f64 = 0.04;
/// How long the text of the feed must rest before what it brought under a pointer that did not move lights up, and before the widgets hear alone
/// how tall things are. While a hand goes on, its next input brings that along, so no step runs that changes nothing.
const STILL: f64 = 0.06;
/// How often the window looks whether the editor that has its terminal ended.
const EDITS: f64 = 0.05;
/// A step of the widgets that computes longer than this is cut: about a second, since the first step after an open takes the whole past.
const FUEL: u64 = 10_000_000_000;
/// So many seconds after a frame its page is kept for the next window, for the case of a kill. The end of a window keeps its last one.
const LEAVES: f64 = 5.0;
/// Names to the window that takes the place of this one the page that stands on the screen, so another session with no page of its own begins below it.
const UNDER: &str = "FURB_LEFT";
const PAGE: Kind = Kind { name: "window-page", version: 1 };
/// After so many faults of its sandbox in a row, a window ends and says why.
const FAULTS: u32 = 3;
/// A fault that comes this many seconds after another one is of the same row.
const CALM: f64 = 30.0;
/// So many seconds at most a newer build takes to show the session in its trial, on a machine that is full of work too.
const TRIAL: f64 = 60.0;
/// After so many seconds with no key and no move of the pointer he is taken to have left what he was at.
const LEFT: f64 = 300.0;
/// The line by which it says that it did.
const SHOWN: &str = "\"shown\"";

/// What the sandbox of a window is made of: its kernel and its engine, and then each kit by its name.
#[derive(PartialEq, Eq)]
struct Texts {
  base: String,
  /// Each with its place: furb first, then as the setting `order` says, then by name. A later one stands over those before it.
  kits: BTreeMap<String, (usize, String)>,
  /// How many kits agents had taken when these were read.
  taken: usize,
}

/// A file with its mark.
type Stamp = (PathBuf, Mark);

/// What the widgets ask of the window: a kind and two words, of which some are null.
type Ask<'a> = (&'a RawValue, &'a RawValue, &'a RawValue);

/// What the widgets must hear in one step, as the list of JSON that it becomes. It keeps its memory from one step to the next.
#[derive(Default)]
struct Events(Vec<u8>);

impl Events {
  fn add(&mut self, event: &impl Serialize) -> Result<()> {
    self.0.push(if self.0.is_empty() { b'[' } else { b',' });
    Ok(serde_json::to_writer(&mut self.0, event)?)
  }

  /// An event that is JSON already.
  fn made(&mut self, event: &[&str]) {
    self.0.push(if self.0.is_empty() { b'[' } else { b',' });
    for part in event {
      self.0.extend_from_slice(part.as_bytes());
    }
  }

  /// Put one before all others.
  fn first(&mut self, event: &str) {
    let rest = self.0.len().min(1);
    self.0.splice(..rest, b"[".iter().copied().chain(event.bytes()).chain(iter::repeat_n(b',', rest)));
  }

  fn whole(&mut self) -> &[u8] {
    if self.0.is_empty() {
      self.0.push(b'[');
    }
    self.0.push(b']');
    &self.0
  }
}

/// What the widgets say of the hands of the person.
#[derive(PartialEq, Eq)]
enum Hands {
  Free,
  /// He is at something that no restart brings back.
  Full,
  /// The view that takes his keys is not here yet, so they wait in the terminal.
  Wait,
}

#[derive(PartialEq, Eq)]
enum Goes {
  On,
  Out,
  /// The build that stands there now takes the place of this window, a newer one or as he asked.
  Over,
  /// The person goes on in the session of this id, in this terminal.
  To(String),
}

/// What a window knows of the newer build that stands in its place.
enum Newer {
  /// Nothing yet, or it failed.
  Out,
  /// It has until that moment to show the session.
  Tries(Program, f64),
  Good,
}

/// The pointer of the mouse, which keys can move too.
#[derive(Default)]
struct Pointer {
  /// Its column and its row, once it stands anywhere.
  at: Option<(usize, usize)>,
  /// It goes by keys: alt with up and down take it to each thing that takes a press.
  by_key: bool,
  /// The type that it has.
  cursor: &'static str,
  /// It stood still since the feed moved under it, and stands on nothing until this moment.
  still: Option<f64>,
}

/// His own editor, which has the terminal.
struct Editor {
  name: String,
  runs: Child,
  /// The file that it has, and the text with which it began.
  path: PathBuf,
  text: String,
}

struct Window<'a> {
  here: &'a Here<'a>,
  interpreter: Interpreter,
  sandbox: Sandbox,
  texts: Texts,
  config: Config,
  /// Each file of the texts, as it stood when they were read.
  stamps: Vec<Stamp>,
  term: Term,
  editor: Option<Editor>,
  painter: Painter,
  link: Link,
  size: (usize, usize),
  id: String,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  next: Events,
  faults: u32,
  /// When its sandbox failed last. A new sandbox lives a few steps before it meets the same fault, so a step that holds proves nothing.
  failed: f64,
  /// The name that stands where a button of the mouse went down.
  held: Option<String>,
  /// The presses that came one after another in one place: how many, where and when.
  presses: (usize, (usize, usize), f64),
  pointer: Pointer,
  /// The color of the paper, which a new sandbox must know too.
  paper: Option<String>,
  /// What time alone brings, and when: the pointer rests on a thing, or a drag at an edge pulls the feed on. What never comes due goes out
  /// when the pointer leaves.
  later: Option<(Value, f64)>,
  /// When the widgets hear what the last frame said of itself, if no step comes before.
  news: Option<f64>,
  /// The pointer changed what a frame shows, and no widget has to run for it.
  redraw: bool,
  /// When what moves by itself, such as a light over a word, is drawn next.
  picture: f64,
  /// The seconds between two pictures of what moves: a way through ssh gets fewer of them, since a minute of them costs more than the session.
  pace: f64,
  slot: Slot,
  /// The page as it stands, which the next window shows at once.
  page: Stored,
  /// The same page as its widgets, in JSON: they draw it until the session has told them the page anew.
  parts: String,
  memory: Memory,
  /// What closed windows kept, until the widgets here saw it.
  others: Vec<Value>,
  sent: Sent,
  /// The text of each kit that was cut. It stays out until it has another text.
  shut: BTreeMap<String, String>,
  goes: Goes,
  /// The widgets of furb from before they changed, and since when they are gone.
  before: Option<(f64, String)>,
  /// What a widget asked last that the window could not do.
  wrong: String,
  /// The kits that the agents of this session took by themselves.
  taken: BTreeSet<String>,
  /// What the widgets of the kits started here, by the name that they gave it.
  /// Whether nothing may cut one now, as while a person speaks, stands beside it: it says so as {"busy": true}.
  programs: BTreeMap<String, (Program, bool)>,
  hands: Hands,
  /// When he last did something here.
  touched: f64,
  /// The build that this process runs, by the time of its file.
  program: PathBuf,
  build: Option<SystemTime>,
  /// The furb whose texts it shows, and the file of its program behind each link.
  shipped: Shipped,
  stands: PathBuf,
  /// The newer build that was tried last, and what comes of it.
  tried: Option<SystemTime>,
  /// The text of a window that was tried last, by its digest.
  proves: String,
  newer: Newer,
}

/// The head of a page that is kept: a terminal of another size shows none of it.
fn sized((wide, high): (usize, usize)) -> String {
  format!("{wide} {high}\n")
}

/// How far the clock of the wall stands from that of the world, in seconds.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
fn offset() -> i64 {
  let said = Command::new("date").arg("+%z").output();
  let clock: i64 = said.ok().and_then(|done| String::from_utf8_lossy(&done.stdout).trim().parse().ok()).unwrap_or(0);
  (clock / 100 * 60 + clock % 100) * 60
}

/// The settings, as the files say them now.
fn settings(here: &Here<'_>, shipped: &Shipped) -> Config {
  Config::read(shipped, here.places)
}

/// The texts of a window, with each file of them as it stood before it was read. A kit whose `window.py` is missing can still get one.
fn texts(root: &Path, config: &Config, taken: &BTreeSet<String>) -> Result<(Texts, Vec<Stamp>)> {
  let base = ["crates/furb-agent/interpreter/kernel.py", "crates/furb-window/widgets/kernel.py", "crates/furb-window/widgets/window.py"].map(|name| root.join(name));
  let folder = root.join("crates/furb-window/widgets");
  let mut own: Vec<PathBuf> = fs::read_dir(&folder).map_err(Fault::at(&folder))?.flatten().map(|one| one.path()).filter(|path| path.extension().is_some_and(|end| end == "py") && !base.contains(path)).collect();
  own.sort_by_key(|path| (!path.ends_with("widgets.py"), path.clone()));
  let parts: Vec<_> = config.windows(taken).collect();
  let stamps = base.iter().chain(&own).chain(parts.iter().map(|(_, path)| path)).map(|path| (path.clone(), stamp(path))).collect();
  let [kernel, over, window] = base.map(|path| fs::read_to_string(&path).map_err(Fault::at(&path)));
  let base = json!([kernel? + &over?, window?, []]).to_string();
  // Each file of furb begins with its name, so a fault says where it stands.
  let code = own.iter().map(|path| Ok(format!("\u{c}{}\n{}", path.file_name().unwrap_or_default().display(), fs::read_to_string(path).map_err(Fault::at(path))?))).collect::<Result<String>>()?;
  let parts = parts.iter().filter(|(_, path)| path.exists()).map(|(name, path)| Ok(((*name).to_owned(), fs::read_to_string(path).map_err(Fault::at(path))?)));
  let kits = iter::once(Ok(("furb".to_owned(), code))).chain(parts).enumerate().map(|(at, one)| one.map(|(name, code)| (name, (at, code)))).collect::<Result<_>>()?;
  Ok((Texts { base, kits, taken: taken.len() }, stamps))
}

/// A sandbox that has seen nothing yet. The first one of a text takes a second, and each later one comes from its snapshot.
fn fresh(here: &Here<'_>, interpreter: &Interpreter, texts: &Texts) -> Result<Sandbox> {
  let path = here.shipped.home.join("snapshots").join(format!("{}.window.{}", files::digest(texts.base.as_bytes()), interpreter.name()));
  Ok(block_on(interpreter.open(&Start { memory: None, snapshot: &path, texts: &texts.base, chance: 0 }))?.with_fuel(FUEL))
}

/// A sandbox that goes on from the memory which the window before left, else one that has seen nothing.
fn woken(here: &Here<'_>, interpreter: &Interpreter, texts: &Texts, memory: &mut Memory) -> Result<(Sandbox, Option<Made>)> {
  let woken = memory.wakes(interpreter, &texts.base, now());
  woken.map_or_else(|| Ok((fresh(here, interpreter, texts)?, None)), |(sandbox, made)| Ok((sandbox.with_fuel(FUEL), Some(made))))
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here<'_>) -> Result<()> {
  // The build before this one started programs that ended, and only this process can take their end. No child of its own stands yet.
  job::reap().map_err(Fault::at("the programs that ended"))?;
  let shipped = here.shipped.clone();
  let config = settings(here, &shipped);
  let (mut all, mut stamps) = texts(&shipped.root, &config, &BTreeSet::new())?;
  let (mut link, mut next) = (Link::new(!here.trial), Events::default());
  link.holds(here, &mut next, now())?;
  if let Some(name) = here.far {
    writeln!(io::stderr(), "furb: reaching {name}").map_err(Fault::at("the terminal"))?;
    link.enter(&mut next)?;
  }
  let mut term = Term::enter(here.trial)?;
  let (size, Found { slot, state: old, others }) = (term.size(), Slot::open(&here.site.session, here.agent.unwrap_or_default())?);
  // One that stays is tried again by his next word there.
  if !slot.mine && !here.trial { let _none = fs::remove_file(here.site.session.join(furb_protocol::ARCHIVED)); }
  let page = Stored::new(slot.file("left"), PAGE);
  let left = page.left().or_else(|| Stored::new(env::var_os(UNDER)?.into(), PAGE).left()).unwrap_or_default();
  let (parts, shown) = left.strip_prefix(&sized(size)).and_then(|left| left.split_once('\n')).unwrap_or_default();
  if !shown.is_empty() {
    term.begins(shown)?;
  }
  let interpreter = Interpreter::new(here.interpreter, here.cache)?;
  let mut memory = Memory::new(slot.folder("past"), now());
  let (sandbox, made) = woken(here, &interpreter, &all, &mut memory)?;
  let taken = made.as_ref().map_or_default(|made| made.taken.clone());
  if !taken.is_empty() {
    (all, stamps) = texts(&shipped.root, &config, &taken)?;
  }
  let sent = Sent::open(slot.file("sent"))?;
  let id = format!("{:x}{:x}", process::id(), now().to_bits() >> 12);
  let program = furb_protocol::program()?;
  let (build, stands) = (built(&program), fs::canonicalize(&program).map_err(Fault::at(&program))?);
  let mut window = Window {
    here, interpreter, sandbox, texts: all, config, page, parts: parts.to_owned(), memory, stamps, term, editor: None, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0,
    next, faults: 0, failed: 0.0, held: None, presses: (0, (0, 0), 0.0), pointer: Pointer::default(), paper: None, later: None, news: None, redraw: false, picture: 0.0, pace: if env::var_os("SSH_CONNECTION").is_some() { FAR } else { PICTURE }, slot, others, sent,
    shut: BTreeMap::new(), goes: Goes::On, before: None, wrong: String::new(), taken, programs: BTreeMap::new(), hands: Hands::Free, touched: 0.0, program, build, shipped, stands, tried: None, proves: String::new(), newer: Newer::Out,
  };
  let done = window.begin(&to_raw_value(&old)?, made).and_then(|()| window.live()).and_then(|()| window.leaves());
  window.keep(f64::INFINITY)?;
  if done.is_ok() && window.lasts() {
    window.remembers();
  }
  window.link.end();
  let lost = window.refused().map(|why| format!("what you wrote last is not kept: {why}"));
  let (goes, slot, mut memory) = window.left();
  memory.ends();
  done?;
  if let Some(why) = lost {
    return Err(Fault(why));
  }
  match goes {
    Goes::Over => {
      slot.leave()?;
      again(env::args_os().skip(1), &slot.file("left"))
    }
    Goes::To(id) => again(["--in".into(), id.into()], &slot.file("left")),
    Goes::On | Goes::Out => Ok(()),
  }
}

/// When the file of this program was built. A file that is not old enough can still be half written.
fn built(program: &Path) -> Option<SystemTime> {
  fs::metadata(program).ok().and_then(|file| file.modified().ok())
}

/// A text with nothing in it that a terminal obeys.
fn plain(text: &str) -> impl fmt::Display {
  fmt::from_fn(move |to| text.chars().filter(|sign| !sign.is_control()).try_for_each(|sign| to.write_char(sign)))
}

/// Go on with these words as the build that stands there now. The state of the widgets stands on the disk, so the draft goes over.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn again(words: impl IntoIterator<Item = OsString>, left: &Path) -> Result<()> {
  let program = furb_protocol::program()?;
  Err(Fault::at(&program)(Command::new(&program).args(words).env(UNDER, left).exec()))
}

impl Window<'_> {
  /// Give the terminal back and end all that ran beside it. A newer build needs these two.
  fn left(mut self) -> (Goes, Slot, Memory) {
    if matches!(self.goes, Goes::Over | Goes::To(_)) {
      self.term.goes_over();
    }
    (self.goes, self.slot, self.memory)
  }

  /// Let the widgets keep the page as it stands, which the next sandbox shows until it knows the session.
  fn leaves(&mut self) -> Result<()> {
    let mut events = Events::default();
    events.add(&["goes"])?;
    self.step(false, &mut events, &Bump::new())
  }

  /// Whether the next window can go on from what the widgets hold now. What he is at and a part that is shut are not in what they keep, and a guest
  /// can lose his right while his window is closed.
  fn lasts(&self) -> bool {
    self.here.far.is_none() && self.shut.is_empty() && self.hands == Hands::Free && self.link.heard.is_some()
  }

  fn remembers(&mut self) {
    self.memory.keep(&self.sandbox, Made::of(&self.texts, &self.interpreter, &self.taken));
  }

  /// Give a new sandbox what it needs before its first frame, or one that goes on from a memory what changed since.
  fn begin(&mut self, old: &RawValue, made: Option<Made>) -> Result<()> {
    let folder = self.here.site.folder.strip_prefix(&self.here.places.home).map_or_else(|_| self.here.site.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    let folder = self.here.far.map_or(folder, str::to_owned);
    // A sandbox counts what it sends from one, so each sandbox needs a name of its own: two events with one key are one event to a session.
    let id = format!("{}.{}", self.id, self.row);
    (self.slot.state.text, self.hands) = (old.get().to_owned(), Hands::Free);
    // A person opens it now, unless a newer build or a new sandbox goes on where he was.
    let (opened, anew, words) = (self.here.agent.unwrap_or_default(), self.row == 0 && !self.slot.mine && !self.here.trial, self.here.words);
    let session = self.here.site.session.file_name().and_then(OsStr::to_str);
    let about = json!({"id": id, "session": session, "far": self.here.far.is_some(), "folder": folder, "offset": offset(), "width": self.size.0, "height": self.size.1, "cell": self.term.cell(), "releases": self.term.releases(), "opened": opened, "anew": anew, "words": words});
    let mut events = Events::default();
    if !self.parts.is_empty() {
      events.add(&("left", RawValue::from_string(self.parts.clone())?))?;
    }
    events.add(&(if made.is_some() { "woken" } else { "open" }, about, old, mem::take(&mut self.others)))?;
    let had = made.map_or_default(|made| made.kits);
    let runs = |name: &String| self.texts.kits.get(name).is_some_and(|(_, code)| self.shut.get(name) != Some(code));
    for name in had.keys().filter(|name| !runs(name)) {
      events.add(&("kit", name, "", 0))?;
    }
    for (name, (at, code)) in self.texts.kits.iter().filter(|(name, _)| runs(name)) {
      if had.get(name).is_none_or(|(place, digest)| place != at || *digest != files::digest(code.as_bytes())) {
        events.add(&("kit", name, code, at))?;
      }
    }
    if let Some(color) = &self.paper {
      events.add(&("paper", color))?;
    }
    let next = mem::take(&mut self.next);
    if let Some(next) = next.0.get(1..) {
      events.0.push(b',');
      events.0.extend_from_slice(next);
    }
    self.step(false, &mut events, &Bump::new())
  }

  fn live(&mut self) -> Result<()> {
    let (mut bump, mut events, mut typed) = (Bump::new(), Events::default(), Events::default());
    while self.goes == Goes::On {
      bump.reset();
      let (arena, now) = (&bump, now());
      self.link.holds(self.here, &mut self.next, now)?;
      if now >= self.watch {
        self.look(now)?;
      }
      self.keep(now)?;
      self.edited()?;
      let rests = now - self.touched > REMEMBERS && self.lasts();
      if self.memory.due(now, rests, self.link.rows) {
        self.remembers();
        self.link.rows = 0;
      }
      let acting = self.wait(now, &mut typed, arena)?;
      mem::swap(&mut events, &mut self.next);
      if let Some(said) = self.passed(self::now()) {
        events.add(&said)?;
      }
      // What a session says and what a person does never share a step, since only the second one may speak for him.
      if !events.0.is_empty() || [self.clock, self.news].into_iter().flatten().any(|due| due <= self::now()) {
        self.step(false, &mut events, arena)?;
      }
      if !typed.0.is_empty() {
        if acting {
          self.sent.moves();
        }
        self.step(acting, &mut typed, arena)?;
      }
      self.painter.time = self::now();
      if mem::take(&mut self.redraw) || self.painter.lives() && self.picture <= self.painter.time {
        self.picture = self.painter.time + self.pace;
        self.term.shows(self.painter.again())?;
      }
      // A second of what the session says went through the widgets, so this build can show it.
      if self.here.trial && self.link.heard.is_some_and(|at| at + 1.0 < now) {
        if self.lasts() {
          self.remembers();
          self.memory.ends();
        }
        writeln!(io::stdout(), "{SHOWN}").map_err(Fault::at("the window before"))?;
        self.goes = Goes::Out;
      }
    }
    Ok(())
  }

  /// Wait for a key, for the session or for the next moment at which something is due. It says whether a person did something.
  fn wait(&mut self, now: f64, typed: &mut Events, arena: &Bump) -> Result<bool> {
    let times = [self.clock, self.news, self.pointer.still, self.link.due(), self.later.as_ref().map(|(_, at)| *at), self.term.due(), (!self.next.0.is_empty()).then_some(now), self.painter.lives().then_some(self.picture), Some(self.slot.state.due), Some(self.sent.file.due), self.editor.as_ref().map(|_| now + EDITS)];
    let due = times.into_iter().flatten().fold(self.watch, f64::min);
    let most = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault(why.to_string()))?;
    let mut all = bumpalo::vec![in arena; PollFd::new(self.term.stdin(), if self.hands == Hands::Wait || self.editor.is_some() { PollFlags::empty() } else { PollFlags::IN }), PollFd::new(self.term.ends(), PollFlags::IN)];
    all.extend(self.link.waits().into_iter().chain(self.programs.values().map(|(one, _)| one.waits())));
    if let Newer::Tries(one, _) = &self.newer {
      all.push(one.waits());
    }
    wait(&mut all, Some(&most))?;
    let key = all.first().is_some_and(|one| !one.revents().is_empty());
    drop(all);
    let inputs = self.term.read(key, arena);
    if inputs.is_none() {
      self.goes = Goes::Out;
    }
    let mut acting = false;
    for input in inputs.into_iter().flatten() {
      self.touched = now;
      // A terminal that does not tell when it turns light or dark is asked each time that a person comes back to it.
      if input.what == "turned" || input.what == "focused" && !input.text.is_empty() {
        self.term.ask()?;
      }
      acting |= self.said(input, typed)?;
    }
    if let Some(said) = self.moved()? {
      typed.add(&said)?;
    }
    let mut gone = bumpalo::vec![in arena];
    for (name, (one, busy)) in &mut self.programs {
      let ended = one.receive(|line| {
        let Some(said) = line.and_then(|line| serde_json::from_str::<Value>(line).ok()) else { return Ok(()) };
        *busy = said.get("busy").and_then(Value::as_bool).unwrap_or(*busy);
        self.next.add(&("said", name, said))
      })?;
      if ended {
        self.next.add(&("ended", name, one.ended()))?;
        gone.push(name.clone());
      }
    }
    for name in gone {
      self.programs.remove(&name);
    }
    self.link.receive(&mut self.next, now)?;
    self.judge(now)?;
    Ok(acting)
  }

  /// Let a newer build show this session in a process of its own, with what the widgets keep and no terminal. So one that fails is known while
  /// this window still stands, with the draft in it.
  #[expect(clippy::disallowed_methods, reason = "the window waits for it with all else")]
  fn tries(&mut self) -> Result<Program> {
    self.keep(f64::INFINITY)?;
    self.memory.tries();
    let folder = self.slot.folder("try");
    fs::create_dir_all(&folder).map_err(Fault::at(&folder))?;
    for file in ["window", "sent"].map(|what| self.slot.file(what)).iter().filter(|file| file.exists()) {
      fs::copy(file, folder.join(file.file_name().unwrap_or_default())).map_err(Fault::at(file))?;
    }
    let mut command = Command::new(&self.program);
    command.args(env::args_os().skip(1)).env(crate::TRIAL, &folder);
    Program::start(command).map_err(Fault::at(&self.program))
  }

  /// What comes of that trial.
  fn judge(&mut self, now: f64) -> Result<()> {
    let Newer::Tries(program, due) = &mut self.newer else { return Ok(()) };
    let mut good = false;
    let gone = program.receive(|line| {
      good |= line == Some(SHOWN);
      Ok(())
    })?;
    if !good && !gone && now < *due {
      return Ok(());
    }
    let why = program.ended();
    let folder = self.slot.folder("try");
    if good && let Some(name) = self.slot.folder("past").file_name() {
      self.memory.takes(&folder.join(name), &self.texts.base);
    }
    drop(fs::remove_dir_all(folder));
    if good {
      (self.newer, self.watch) = (Newer::Good, now);
      return Ok(());
    }
    self.stays(&if gone { why } else { format!("it showed nothing in {TRIAL} seconds") })
  }

  fn stays(&mut self, why: &str) -> Result<()> {
    self.newer = Newer::Out;
    self.next.add(&("note", format!("a newer furb cannot show this session, so this window stays on the one before: {why}")))
  }

  /// What the widgets hear of an input. It says whether a person did something with it, and so may speak: a pointer that moves, a wheel, a
  /// key that goes up, a focus or an answer of the terminal says nothing for him.
  fn said(&mut self, Input { what, text, at }: Input<'_>, typed: &mut Events) -> Result<bool> {
    let acts = matches!(what, "key" | "type" | "paste");
    if acts {
      self.painter.mark(None);
      let (by, at) = (mem::take(&mut self.pointer.by_key), self.pointer.at);
      match (what, text) {
        ("key", "alt+up" | "alt+down") => {
          let down = text == "alt+down";
          let found = self.painter.beside(at.filter(|_| by), down);
          self.pointer.by_key = by || found.is_some();
          if found.is_some() { self.pointer.at = found } else { typed.add(&("pull", if down { -3 } else { 3 }))? }
          return Ok(false);
        }
        ("key", "enter" | "tab") if by && let Some((x, y)) = at => {
          typed.add(&(if text == "enter" { "click" } else { "menu" }, self.painter.at(x, y), x, y))?;
          return Ok(true);
        }
        _ if by => self.pointer.at = None,
        _ => {}
      }
      if by && text == "esc" {
        return Ok(false);
      }
    }
    match what {
      "turned" => return Ok(false),
      "resized" => return self.sized().map(|()| false),
      "draws" => return self.next.add(&("cell", self.term.cell())).map(|()| false),
      "releases" => return self.next.add(&("releases",)).map(|()| false),
      "paper" => self.paper = Some(text.to_owned()),
      "key" | "type" | "paste" | "release" | "focused" => {}
      _ => return self.moused(what, at, typed),
    }
    typed.add(&(what, text)).map(|()| acts)
  }

  /// A press that goes nowhere is a click. One that moves marks a text, and its end gives that text. The text that a person types is
  /// the exception: there a press sets the caret, and its widgets mark what a drag went over.
  fn moused(&mut self, what: &str, (x, y): (usize, usize), typed: &mut Events) -> Result<bool> {
    if what != "wheelup" && what != "wheeldown" {
      self.pointer.still = None;
    }
    self.pointer.at = Some((x, y));
    let name = self.painter.at(x, y).to_owned();
    let caret = name.strip_prefix("caret ").and_then(|at| at.parse::<usize>().ok());
    let held = if what == "up" { self.held.take() } else { self.held.clone() };
    match (what, held.as_deref()) {
      ("down", _) => {
        let (many, place, at) = self.presses;
        let many = if place == (y, x) && now() - at < TWICE { many % 3 + 1 } else { 1 };
        self.presses = (many, (y, x), now());
        if many > 1 && still(&name) {
          self.painter.take(y, x, many == 3);
        } else {
          self.painter.mark(caret.is_none().then_some((y, x)));
        }
        (self.held, self.redraw) = (Some(name), true);
        if let Some(at) = caret {
          typed.add(&("caret", at, ["down", "word", "line"].get(many - 1)))?;
        }
      }
      ("drag", Some(from)) if from.starts_with("caret ") => {
        if let Some(at) = caret {
          typed.add(&("caret", at, "drag"))?;
        }
      }
      ("drag" | "up", Some("bar")) => {
        if let Some((at, of)) = self.painter.along(y) {
          typed.add(&("bar", at, of))?;
        }
      }
      ("drag", Some(_)) => {
        let pull = self.painter.drag(y, x);
        self.later = (pull != 0).then(|| (json!(["pull", pull]), self.later.as_ref().map_or_else(now, |(_, at)| at.min(now() + PULL))));
        self.redraw = true;
      }
      ("up", Some(from)) if !from.starts_with("caret ") => {
        let rows = self.painter.picked();
        (self.later, self.redraw) = (None, true);
        if rows.iter().all(|(row, ..)| row.is_empty()) {
          self.painter.mark(None);
          return typed.add(&("click", name, x, y)).map(|()| true);
        }
        typed.add(&("marked", rows))?;
      }
      ("menu", _) => return typed.add(&("menu", name, x, y)).map(|()| true),
      ("wheelup" | "wheeldown", _) => typed.add(&("wheel", what, name))?,
      _ => {}
    }
    Ok(false)
  }

  /// What follows from where the pointer is now: how it looks, what it stands on, and what the widgets hear of it.
  fn moved(&mut self) -> Result<Option<Value>> {
    self.pointer.still.take_if(|until| *until <= now());
    let new = self.painter.hover(self.pointer.at.filter(|_| self.held.is_none() && self.pointer.still.is_none()));
    let name = self.painter.over();
    let caret = name.starts_with("caret ");
    let cursor = if caret { "text" } else if still(name) { "default" } else { "pointer" };
    if self.held.is_none() && cursor != self.pointer.cursor {
      self.pointer.cursor = cursor;
      self.term.write(&format!("\x1b]22;{cursor}\x1b\\"))?;
    }
    if !new {
      return Ok(None);
    }
    self.redraw = true;
    let left = self.later.take().filter(|(_, at)| at.is_infinite());
    self.later = (!name.is_empty() && !caret).then(|| (json!(["rest", name]), now() + REST));
    Ok(left.map(|(said, _)| said))
  }

  /// What time alone brings: the pointer rests on something, or a drag at an edge pulls the feed on.
  fn passed(&mut self, now: f64) -> Option<Value> {
    let (said, at) = self.later.take_if(|(_, at)| *at <= now)?;
    // a rest ends when the pointer leaves, and a pull comes again
    self.later = Some(if said.get(0) == Some(&json!("pull")) { (said.clone(), at.max(now - PULL) + PULL) } else { (json!(["rest", ""]), f64::INFINITY) });
    Some(said)
  }

  /// Take the size of the terminal, which most of them tell at once when it changes.
  fn sized(&mut self) -> Result<()> {
    let size = self.term.size();
    if size != self.size {
      self.size = size;
      self.painter.forget();
      self.next.add(&("size", size.0, size.1))?;
      self.next.add(&("cell", self.term.cell()))?;
    }
    Ok(())
  }

  /// The furb that stands there now, when it is this very build with other texts, as after a landing that changed no Rust. It takes their folder,
  /// and nothing begins again: a trial and a new process each cost a person seconds, and most landings are of this kind.
  fn moves(&self) -> Option<(Shipped, PathBuf)> {
    let stands = fs::canonicalize(&self.program).ok().filter(|stands| *stands != self.stands && built(stands) == self.build)?;
    let depth = self.stands.strip_prefix(&self.shipped.root).ok()?.components().count();
    let root = stands.ancestors().nth(depth)?.to_owned();
    Some((Shipped { root, ..self.shipped.clone() }, stands))
  }

  /// Whether a newer build would cut something now: a program that is busy, or what he is at and no restart brings back, such as a menu, a question
  /// of the window or a text that he marked. He can also have left that, so it holds nothing for ever. What the disk refuses stands here alone.
  fn cuts(&self, now: f64) -> bool {
    self.editor.is_some() || self.refused().is_some() || self.programs.values().any(|(_, busy)| *busy) || self.held.is_some() || (self.hands == Hands::Full || self.painter.marked()) && now - self.touched < LEFT
  }

  /// Whether a window on this text showed the session in a process of its own. So a text that fails cuts nothing, and the snapshot of a new one,
  /// which takes a second to make, stands before this window needs it.
  fn proven(&mut self, base: &str, now: f64) -> Result<bool> {
    let name = files::digest(base.as_bytes());
    if self.proves != name && !matches!(self.newer, Newer::Tries(..)) {
      self.proves = name;
      match self.tries() {
        Ok(program) => self.newer = Newer::Tries(program, now + TRIAL),
        Err(why) => self.stays(&why.to_string())?,
      }
    }
    Ok(matches!(self.newer, Newer::Good))
  }

  /// Take each text of a widget that changed, and the size of a terminal that does not tell it.
  fn look(&mut self, now: f64) -> Result<()> {
    self.watch = now + WATCH;
    let new = built(&self.program);
    let busy = self.cuts(now);
    if !self.here.trial && self.refused().is_none() && !matches!(self.newer, Newer::Tries(..)) && new.is_some_and(|new| Some(new) != self.build && new.elapsed().is_ok_and(|age| age.as_secs() >= 1)) {
      if new != self.tried {
        self.tried = new;
        match self.tries() {
          Ok(program) => self.newer = Newer::Tries(program, now + TRIAL),
          Err(why) => self.stays(&why.to_string())?,
        }
      } else if matches!(self.newer, Newer::Good) {
        if !busy {
          self.goes = Goes::Over;
          return Ok(());
        }
        self.next.add(&["newer"])?;
      }
    }
    self.sized()?;
    let moved = self.moves();
    if moved.is_none() && self.texts.taken == self.taken.len() && !self.config.stale() && self.stamps.iter().all(|(path, was)| stamp(path) == *was) {
      return Ok(());
    }
    let (shipped, stands) = moved.unwrap_or_else(|| (self.shipped.clone(), self.stands.clone()));
    let config = settings(self.here, &shipped);
    let new = match texts(&shipped.root, &config, &self.taken) {
      Ok((new, _)) if new.base != self.texts.base && (busy || !self.proven(&new.base, now)?) => {
        self.watch = now + 1.0;
        return Ok(());
      }
      Ok((new, stamps)) => {
        (self.shipped, self.stands) = (shipped, stands);
        (self.config, self.stamps) = (config, stamps);
        new
      }
      Err(why) => {
        self.next.add(&("note", why.to_string()))?;
        self.watch = now + 5.0;
        return Ok(());
      }
    };
    let old = mem::replace(&mut self.texts, new);
    if old.base != self.texts.base {
      (self.newer, self.before) = (Newer::Out, None);
      self.leaves()?;
      return self.again("");
    }
    if let Some((_, own)) = old.kits.get("furb").filter(|own| self.texts.kits.get("furb") != Some(own)) {
      // A save can come in two parts, so of changes in a row the text before the first one counts.
      let older = self.before.take().filter(|(since, _)| now - since < CALM).map_or_else(|| own.clone(), |(_, code)| code);
      self.before = Some((now, older));
    }
    for (name, (at, code)) in self.texts.kits.iter().filter(|(name, kit)| old.kits.get(*name) != Some(kit)) {
      self.next.add(&("kit", name, code, at))?;
    }
    for name in old.kits.keys().filter(|name| !self.texts.kits.contains_key(*name)) {
      self.next.add(&("kit", name, "", 0))?;
    }
    Ok(())
  }

  /// Begin again in a new sandbox, which reads the session anew. What the widgets kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    let old = RawValue::from_string(mem::take(&mut self.slot.state.text))?;
    let (sandbox, made) = woken(self.here, &self.interpreter, &self.texts, &mut self.memory)?;
    self.sandbox = sandbox;
    self.next.0.clear();
    self.programs.clear();
    self.link.end();
    if !why.is_empty() {
      self.next.add(&("note", why))?;
    }
    self.begin(&old, made)
  }

  /// Give the events of one moment to the widgets, do what they ask, and show what they give.
  fn step(&mut self, acting: bool, events: &mut Events, arena: &Bump) -> Result<()> {
    self.row += 1;
    if let Some(news) = self.painter.news() {
      events.first(news);
    }
    self.news = None;
    let done = block_on(self.sandbox.step(now(), self.row, events.whole()));
    events.0.clear();
    let said = done.and_then(|()| self.sandbox.said()).map(|said| (said.clock, &*arena.alloc_str(said.calls.get()), &*arena.alloc_str(said.waits.get())));
    let (clock, calls, tree) = match said {
      Ok(said) => said,
      Err(why) => return self.failed(why),
    };
    self.clock = clock;
    let calls = match serde_json::from_str::<Vec<Ask>>(calls) {
      Ok(calls) => calls,
      Err(why) => return self.failed(Stopped::Raised(why.to_string())),
    };
    for call in calls {
      match self.call(acting, call, arena) {
        Err(why) if self.goes == Goes::Out => return Err(why),
        // A widget that asks so at each step would make a new step by each word on it.
        Err(why) if self.wrong != why.to_string() => {
          self.wrong = why.to_string();
          self.next.add(&("note", format!("a window cannot do {}: {why}", call.0)))?;
        }
        _ => {}
      }
    }
    if tree == "null" {
      return Ok(());
    }
    self.painter.time = now();
    self.picture = self.painter.time + self.pace;
    self.term.shows(self.painter.frame(Tree::of(tree, arena)?, self.size, arena)?)?;
    self.page.due = self.page.due.min(now() + LEAVES);
    self.news = self.painter.tells().then(|| now() + STILL);
    if self.painter.moved() {
      self.pointer.still = Some(now() + STILL);
    }
    self.redraw = false;
    Ok(())
  }

  /// A step that has no answer: shut the kit whose widget ran, or begin again in a new sandbox.
  fn failed(&mut self, why: Stopped) -> Result<()> {
    self.faults = if now() - self.failed < CALM { self.faults + 1 } else { 1 };
    self.failed = now();
    if self.faults > 1 {
      self.memory.drops(self.failed);
    }
    let (guilty, why) = match why {
      Stopped::Cut { program, why } => (program, why),
      Stopped::Raised(why) => (String::new(), why),
    };
    if let Some((_, code)) = self.texts.kits.get(&guilty) {
      self.shut.insert(guilty.clone(), code.clone());
      self.faults = 0;
      return self.again(&format!("window.py of {guilty} computed too long, so it is off until its text changes: {why}"));
    }
    // Without its own widgets a window shows nothing, so they are not shut: those from before come back.
    if let Some((_, code)) = self.before.take() && let Some((_, own)) = self.texts.kits.get_mut("furb") {
      *own = code;
      self.faults = 0;
      return self.again(&format!("the widgets of furb computed too long, so those from before stand until a file of them changes: {}", why.lines().last().unwrap_or_default()));
    }
    if self.here.trial {
      return Err(Fault(why.lines().last().unwrap_or_default().to_owned()));
    }
    if self.faults >= FAULTS {
      return Err(Fault(format!("the window failed {FAULTS} times in a row: {why}")));
    }
    self.again(&format!("the window failed and began again: {}", why.lines().last().unwrap_or_default()))
  }

  fn call(&mut self, acting: bool, (kind, one, more): Ask<'_>, arena: &Bump) -> Result<()> {
    let (one, tree) = (one.get(), |json| Tree::of(json, arena));
    match tree(kind.get())?.text() {
      "send" => {
        let line: Value = serde_json::from_str(one)?;
        if self.sent.takes(acting, &line, now()) {
          let why = self.sent.file.keep(f64::INFINITY);
          self.tell(why)?;
          // What was judged goes, and not the text of the widget: that can hold a line within it.
          self.link.give(&line.to_string());
        } else {
          self.next.add(&("line", json!({"refused": line.get("key"), "why": "a widget tried to speak for you with no key or click of yours"})))?;
        }
      }
      "promise" => self.sent.promises(acting, &serde_json::from_str(one)?, now()),
      "keep" => {
        self.sent.keeps(one, arena)?;
        let state = &mut self.slot.state;
        one.clone_into(&mut state.text);
        state.due = state.due.min(now() + PAUSE);
        if more.get() == "true" { self.keep(f64::INFINITY)? }
      }
      "parts" => (self.parts, self.page.due) = (one.to_owned(), now()),
      "theme" => self.painter.dress(tree(one)?),
      "hands" => self.hands = match tree(one)?.text() { "wait" => Hands::Wait, "full" => Hands::Full, _ => Hands::Free },
      "open" if acting => self.opens(tree(one)?.text())?,
      "session" if acting && !self.here.trial && self.here.far.is_none() => self.goes = Goes::To(tree(one)?.text().to_owned()),
      // What this window remembers can be why he asks, so the next one reads the session itself.
      "anew" if acting && !self.here.trial => { self.memory.drops(now()); (self.link.heard, self.goes) = (None, Goes::Over); }
      "anew" if !acting => return Err(Fault("only a key or a press of yours begins this window anew".to_owned())),
      "editor" if acting && !self.here.trial => self.edits(tree(one)?.text())?,
      // no text of a widget can say more to the terminal than these
      kind @ ("copy" | "title") => self.term.write(text!(arena, "\x1b]{}{}\x07", if kind == "copy" { "52;c;" } else { "2;" }, plain(tree(one)?.text())))?,
      "image" => {
        let (number, wide, high): (u32, usize, usize) = serde_json::from_str(one)?;
        self.term.image(number, (wide, high), tree(more.get())?.text())?;
      }
      "notify" => self.term.calls(text!(arena, "{}", plain(tree(one)?.text())))?,
      "status" => {
        let (state, said) = (tree(one)?.text(), tree(more.get())?.text());
        self.term.write(text!(arena, "\x1b]7501;app=furb:state={}{}:msg={}\x07", plain(state), if state == "blocked" { ":kind=question" } else { "" }, plain(said)))?;
      }
      "quit" => {
        // With words it ends as something that failed, and keeps nothing.
        let why = tree(one)?.text();
        self.goes = Goes::Out;
        if !why.is_empty() {
          self.slot.state.due = f64::INFINITY;
          return Err(Fault(why.to_owned()));
        }
      }
      "kit" => if self.taken.insert(tree(one)?.text().to_owned()) { self.watch = 0.0 },
      // A trial starts nothing beside it: the window that tries it has all that a person uses now.
      "start" if self.here.trial => {}
      "start" => {
        let name = tree(one)?.text();
        match self.start(acting, tree(more.get())?) {
          Ok(program) => drop(self.programs.insert(name.to_owned(), (program, false))),
          Err(why) => self.next.add(&("ended", name, why.to_string()))?,
        }
      }
      "give" => if let Some((program, _)) = self.programs.get_mut(tree(one)?.text()) {
        if more.get() == "null" { program.end() } else { program.give(more.get()) }
      },
      _ => return Err(Fault("nothing here has that name".to_owned())),
    }
    Ok(())
  }

  /// Let a person write a text in his own editor, which has the terminal until it ends. All else goes on meanwhile.
  #[expect(clippy::disallowed_methods, reason = "each round of the window looks whether it ended")]
  fn edits(&mut self, text: &str) -> Result<()> {
    let name = ["VISUAL", "EDITOR"].into_iter().filter_map(|name| env::var(name).ok()).find(|editor| !editor.trim().is_empty()).unwrap_or_else(|| "vi".to_owned());
    let place = self.here.shipped.home.join("state");
    let path = place.join(format!("draft-{}.md", process::id()));
    fs::create_dir_all(&place).and_then(|()| fs::write(&path, text)).map_err(Fault::at(&path))?;
    self.term.lends()?;
    // It stands in words of a shell, since people set it with options, as `code --wait`.
    let runs = Command::new("/bin/sh").arg("-c").arg(format!("{name} \"$1\"")).arg("furb").arg(&path).spawn().map_err(Fault::at("/bin/sh"))?;
    self.editor = Some(Editor { name, runs, path, text: text.to_owned() });
    Ok(())
  }

  /// Take the terminal back from an editor that ended. What he saved comes as `edited`, or stays in a file that he is told of, when the editor failed.
  fn edited(&mut self) -> Result<()> {
    let Some(Editor { name, runs, path, text }) = &mut self.editor else { return Ok(()) };
    let Some(end) = runs.try_wait().map_err(Fault::at(&*name))? else { return Ok(()) };
    let said = fs::read(&*path).map(String::from_utf8);
    let same = said.as_ref().map_or_else(|why| why.kind() == io::ErrorKind::NotFound, |said| said.as_ref().is_ok_and(|said| said == text));
    let why = format!("{name} {}, so your message is as it was", if end.success() { "saved no plain text" } else { "ended with a fault" });
    match said {
      Ok(Ok(said)) if end.success() => self.next.add(&("edited", said.trim_end_matches('\n')))?,
      _ if same => self.next.add(&("note", why))?,
      _ => {
        let kept = files::aside(path).map_err(Fault::at(&*path))?;
        self.next.add(&("note", format!("{why}. What you saved there stands in {}", kept.display())))?;
      }
    }
    drop(fs::remove_file(path));
    self.editor = None;
    self.term.takes()?;
    self.painter.forget();
    self.redraw = true;
    Ok(())
  }


  /// Opens what a person pressed. A link goes to the program that `BROWSER` names, since a terminal that he uses from elsewhere names one there that
  /// opens it where he sits. When that one fails, and for a file, it is the program with which this machine opens things.
  #[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
  fn opens(&mut self, what: &str) -> Result<()> {
    let web = what.starts_with("https://") || what.starts_with("http://");
    let path = if web { PathBuf::from(what) } else {
      let path = self.here.places.real(".", what);
      if !path.exists() {
        return self.next.add(&("note", format!("there is no {}", path.display())));
      }
      path
    };
    let program = if cfg!(target_os = "macos") { "open" } else { "xdg-open" };
    let named = env::var_os("BROWSER").filter(|_| web);
    let opened = move |by: &OsString| Command::new(by).arg(&path).stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).status().is_ok_and(|end| end.success());
    thread::spawn(move || named.into_iter().chain([program.into()]).any(|by| opened(&by)));
    Ok(())
  }

  /// Start a program of a kit beside this window, in a folder where it can keep what it needs and in a group of its own, so the end of the
  /// terminal does not cut it.
  #[expect(clippy::disallowed_methods, reason = "the window waits only for one that ended")]
  fn start(&self, acting: bool, asked: Tree<'_>) -> Result<Program> {
    let kit = asked.get("kit").text();
    // All kits share one sandbox, so each can say the name of furb, or of a kit that nobody trusted. That of furb gives the list of the sessions here, and begins this one again when the person presses for it. It does no more.
    let session = self.here.site.session.file_name().and_then(OsStr::to_str).unwrap_or_default();
    let (program, words) = if kit == "furb" {
      match asked.get("file").text() {
        "restart" if acting && self.here.far.is_none() => (self.program.clone(), vec!["--in", session, "restart"]),
        "restart" => return Err(Fault("only a key or a press of yours restarts this session, and only on its own machine".to_owned())),
        _ => (self.program.clone(), vec!["sessions", "--json", "--watch"]),
      }
    } else {
      let (folder, file) = (&self.config.trusts(kit).map_err(Fault)?.folder, asked.get("file").text());
      let (program, real) = (folder.join(file), |path: &Path| fs::canonicalize(path).map_err(Fault::at(path)));
      if !real(&program)?.starts_with(real(folder)?) {
        return Err(Fault(format!("{file} stands outside of the folder of {kit}")));
      }
      (program, asked.get("words").list().iter().map(|word| word.text()).collect())
    };
    let place = self.here.shipped.home.join("state").join(kit);
    fs::create_dir_all(&place).map_err(Fault::at(&place))?;
    let mut command = Command::new(&program);
    command.args(words).envs(furb_protocol::path(None, &self.program).map(|path| ("PATH", path))).current_dir(place).process_group(0);
    Program::start(command).map_err(Fault::at(&program))
  }

  /// Write what must outlive this window once its time came, and with no end of the time all of it before this returns.
  fn keep(&mut self, now: f64) -> Result<()> {
    if self.page.due.is_finite() && now >= self.page.due && !self.here.trial {
      self.page.text = format!("{}{}\n{}", sized(self.size), self.parts, self.painter.page());
    }
    // Nobody misses a page that the disk refuses: the next window begins on an empty one.
    let _refused = self.page.keep(now);
    let all = [self.slot.state.keep(now), self.sent.file.keep(now)];
    all.into_iter().try_for_each(|why| self.tell(why))
  }

  /// He reads it when the disk begins to refuse something.
  fn tell(&mut self, why: Option<String>) -> Result<()> {
    why.map_or(Ok(()), |why| self.next.add(&("note", format!("what you write here is not kept until the disk takes it: {why}"))))
  }

  /// Why the disk does not take what must outlive this window.
  fn refused(&self) -> Option<&String> {
    [&self.slot.state, &self.sent.file].into_iter().find_map(|one| one.refused.as_ref())
  }
}
