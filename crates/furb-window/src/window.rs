//! window: what a person sees when he types `furb`. Its widgets are Python in a sandbox of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
#[cfg(test)]
mod counts;
mod draw;
mod lines;
mod program;
mod term;

use crate::{Far, Fault, Here, Result, arena::Arena, far::{self, PING, Ssh}, tree::Tree};
use bumpalo::Bump;
use furb_config::{Config, Known, Mark, Shipped, stamp};
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_machine::files;
use futures_executor::block_on;
use draw::Painter;
use lines::Lines;
use program::Program;
use rustix::{event::{PollFd, PollFlags, Timespec, poll}, io::Errno};
use serde::Serialize;
use serde_json::{Value, json, value::{RawValue, to_raw_value}};
use std::{collections::BTreeMap, env, fmt::{self, Write as _}, fs, io::{self, Write as _}, mem, os::unix::{net::UnixStream, process::CommandExt as _}, path::{Path, PathBuf}, process::{self, Child, Command}, time::{Duration, SystemTime, UNIX_EPOCH}};
use term::{Input, Term};

/// How often it looks for a new text of a widget, and for the size of a terminal that does not tell it.
const WATCH: f64 = 0.25;
/// How long a changed draft may stand in memory alone.
const PAUSE: f64 = 0.5;
/// How long after an escape the rest of a key can come.
const ESCAPE: f64 = 0.03;
/// A step of the widgets that computes longer than this is cut: about a second, since the first step after an open takes the whole past.
const FUEL: u64 = 10_000_000_000;
/// After so many faults of its sandbox in a row, a window ends and says why.
const FAULTS: u32 = 3;
/// A fault that comes this many seconds after another one is of the same row.
const CALM: f64 = 30.0;

enum Link {
  Down { child: Option<Child>, next: f64 },
  Up { lines: Lines, ssh: Option<Ssh> },
}

/// What the sandbox of a window is made of: its kernel and its engine, and then each kit by its name.
#[derive(PartialEq, Eq)]
struct Texts {
  base: String,
  kits: BTreeMap<String, String>,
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
  fn made(&mut self, event: &[&[u8]]) {
    self.0.push(if self.0.is_empty() { b'[' } else { b',' });
    for part in event {
      self.0.extend_from_slice(part);
    }
  }

  fn whole(&mut self) -> &[u8] {
    if self.0.is_empty() {
      self.0.push(b'[');
    }
    self.0.push(b']');
    &self.0
  }
}

#[derive(PartialEq, Eq)]
enum Goes {
  On,
  Out,
  /// A newer build stands in the place of this one.
  Over,
}

/// The names under which the widgets keep what one window alone types, what it sent and what was typed before.
const DRAFT: &str = "draft";
const SENT: &str = "sent";
const PAST: &str = "past";
/// What names the slot of a window that goes on as a newer build.
const SLOT: &str = "FURB_SLOT";

/// Where one window keeps what its widgets keep. Each open window holds one alone by a lock, so two windows of one person have two drafts. The
/// lock stands beside the state, since a file that is replaced can hold none.
struct Slot {
  name: String,
  path: PathBuf,
  _lock: fs::File,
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
  painter: Painter,
  link: Link,
  size: (usize, usize),
  id: String,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  /// What the widgets keep, as JSON, and when it goes to the disk.
  state: String,
  due: f64,
  next: Events,
  faults: u32,
  /// When its sandbox failed last. A new sandbox lives a few steps before it meets the same fault, so a step that holds proves nothing.
  failed: f64,
  /// Where a button of the mouse went down, as a row and a column.
  held: Option<(usize, usize)>,
  slot: Slot,
  /// When it next says to its session that it still stands, and how often in a row that machine was not reached.
  ping: f64,
  missed: u32,
  /// The text of each kit that was cut. It stays out until it has another text.
  shut: BTreeMap<String, String>,
  goes: Goes,
  /// What the widgets of the kits started here, by the name that they gave it.
  programs: BTreeMap<String, Program>,
  /// The build that this process runs, by the time of its file.
  program: PathBuf,
  build: Option<SystemTime>,
}

#[expect(clippy::disallowed_methods, reason = "the one place where a window reads the clock")]
fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
}

impl Slot {
  /// Take a slot that no other window holds.
  fn take(folder: &Path, name: &str) -> Option<Self> {
    let lock = fs::OpenOptions::new().create(true).truncate(false).write(true).open(folder.join(format!("window.{name}.lock"))).ok()?;
    lock.try_lock().ok()?;
    Some(Self { name: name.to_owned(), path: folder.join(format!("window.{name}.json")), _lock: lock })
  }

  fn read(&self) -> Value {
    fs::read(&self.path).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or(Value::Null)
  }

  fn write(&self, state: &str) -> Result<()> {
    files::replace(&self.path, state.as_bytes()).map_err(Fault::at(&self.path))
  }

  /// The slot of a window that opens, with what it finds there: that of the window which closed last, or a new one beside those that are open.
  /// What another closed window never sent goes along, and its draft stands among what was typed before.
  fn open(folder: &Path) -> Result<(Self, Box<RawValue>)> {
    let mut names: Vec<(Option<SystemTime>, String)> = fs::read_dir(folder).map_err(Fault::at(folder))?.flatten().filter_map(|one| {
      let name = one.file_name().to_str()?.strip_prefix("window.")?.strip_suffix(".json")?.to_owned();
      Some((one.metadata().and_then(|file| file.modified()).ok(), name))
    }).collect();
    names.sort_unstable_by(|one, two| two.cmp(one));
    let before = env::var(SLOT).ok();
    names.sort_by_key(|(_, name)| Some(name) != before.as_ref());
    let latest = names.first().map(|(_, name)| folder.join(format!("window.{name}.json")));
    let mut free = names.iter().filter_map(|(_, name)| Self::take(folder, name));
    let (own, mut state) = if let Some(own) = free.next() { let state = own.read(); (own, state) } else {
      let own = (1..=names.len() + 64).map(|n| n.to_string()).filter(|name| names.iter().all(|(_, known)| known != name)).find_map(|name| Self::take(folder, &name));
      let own = own.ok_or_else(|| Fault::Refused(format!("no window can keep its draft in {}", folder.display())))?;
      let mut state = latest.and_then(|path| fs::read(path).ok()).and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or(Value::Null);
      if let Some(all) = state.as_object_mut() {
        all.retain(|name, _| name != DRAFT && name != SENT);
      }
      (own, state)
    };
    for other in free {
      let mut old = other.read();
      if adopt(&mut state, &mut old) {
        // First here and then there: a kill between the two leaves an event twice, and its key makes it count once.
        own.write(&state.to_string())?;
        other.write(&old.to_string())?;
      }
    }
    Ok((own, to_raw_value(&state)?))
  }
}

/// Take what a closed window never sent, and a copy of its draft. It says whether the other state changed.
fn adopt(state: &mut Value, old: &mut Value) -> bool {
  if state.is_null() {
    *state = json!({});
  }
  let draft = old.pointer("/draft/text").and_then(Value::as_str).filter(|text| !text.trim().is_empty()).map(str::to_owned);
  let sent = old.get_mut(SENT).and_then(Value::as_object_mut).map_or_default(mem::take);
  let Some(state) = state.as_object_mut() else { return false };
  if let Some(draft) = draft && let Some(past) = state.entry(PAST).or_insert_with(|| json!({"said": []})).get_mut("said").and_then(Value::as_array_mut) && !past.iter().any(|one| *one == draft) {
    past.push(json!(draft));
  }
  let moved = !sent.is_empty();
  if let Some(own) = state.entry(SENT).or_insert_with(|| json!({})).as_object_mut() {
    own.extend(sent);
  }
  moved
}

/// How far the clock of the wall stands from that of the world, in seconds.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
fn offset() -> i64 {
  let said = Command::new("date").arg("+%z").output();
  let clock: i64 = said.ok().and_then(|done| String::from_utf8_lossy(&done.stdout).trim().parse().ok()).unwrap_or(0);
  (clock / 100 * 60 + clock % 100) * 60
}

/// The settings, as the files say them now.
fn settings(here: &Here<'_>) -> Config {
  Config::read(here.shipped, here.places, &Known::new())
}

/// The texts of a window, with each file of them as it stood before it was read. A kit whose `window.py` is missing can still get one.
fn texts(here: &Here<'_>, config: &Config) -> Result<(Texts, Vec<Stamp>)> {
  let base = ["interpreter/kernel.py", "window/kernel.py", "window/window.py", "window/widgets.py"].map(|name| here.shipped.root.join(name));
  let stamps = base.iter().cloned().chain(config.running().map(|kit| kit.folder.join("window.py"))).map(|path| (stamp(&path), path)).map(|(was, path)| (path, was)).collect();
  let [kernel, over, window, parts] = base.map(|path| fs::read_to_string(&path).map_err(Fault::at(&path)));
  let base = json!([kernel? + &over?, window?, []]).to_string();
  let kits = [("furb".to_owned(), parts?)].into_iter().chain(Shipped::windows(config)?).collect();
  Ok((Texts { base, kits }, stamps))
}

/// A sandbox that has seen nothing yet. The first one of a text takes a second, and each later one comes from its snapshot.
fn fresh(here: &Here<'_>, interpreter: &Interpreter, texts: &Texts) -> Result<Sandbox> {
  let path = here.shipped.home.join("snapshots").join(format!("{}.window.{}", files::digest(texts.base.as_bytes()), interpreter.name()));
  Ok(block_on(interpreter.open(&Start { snapshot: &path, texts: &texts.base, size: 0, chance: 0 }))?.with_fuel(FUEL))
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here<'_>) -> Result<()> {
  let config = settings(here);
  let (texts, stamps) = texts(here, &config)?;
  let mut link = Link::Down { child: None, next: 0.0 };
  if let Some(far) = here.far {
    writeln!(io::stderr(), "furb: reaching {}", far.host).map_err(|why| Fault::File("the terminal".to_owned(), why))?;
    let (stream, ssh) = far.enter(here)?;
    link = Link::Up { lines: Lines::of(stream).map_err(Fault::at(&here.site.session))?, ssh: Some(ssh) };
  }
  let term = Term::enter()?;
  let early = if here.far.is_some() { Some(json!(["linked"]).to_string()) } else { join(here, &mut link, now()) };
  let interpreter = Interpreter::new(here.interpreter, here.cache)?;
  let sandbox = fresh(here, &interpreter, &texts)?;
  let (slot, old) = Slot::open(&here.site.session)?;
  let id = format!("{:x}{:x}", process::id(), now().to_bits() >> 12);
  let size = term.size();
  let program = env::current_exe().map_err(Fault::at(Path::new("furb")))?;
  let build = built(&program);
  let mut window = Window {
    here, interpreter, sandbox, texts, config, stamps, term, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0, state: String::new(), due: f64::INFINITY,
    next: Events::default(), faults: 0, failed: 0.0, held: None, slot, ping: 0.0, missed: 0, shut: BTreeMap::new(), goes: Goes::On, programs: BTreeMap::new(), program, build,
  };
  if let Some(said) = early {
    window.next.made(&[said.as_bytes()]);
  }
  let done = window.begin(&old).and_then(|()| window.live());
  window.keep(f64::INFINITY)?;
  let newer = (window.goes == Goes::Over).then(|| window.slot.name.clone());
  drop(window);
  done?;
  newer.map_or(Ok(()), |slot| again(&slot))
}

/// When the file of this program was built. A file that is not old enough can still be half written.
fn built(program: &Path) -> Option<SystemTime> {
  fs::metadata(program).ok().and_then(|file| file.modified().ok())
}

/// The signs of a text that fit.
fn only(text: &str, fits: impl Fn(char) -> bool) -> impl fmt::Display {
  fmt::from_fn(move |to| text.chars().filter(|sign| fits(*sign)).try_for_each(|sign| to.write_char(sign)))
}

/// Go on as the build that stands there now. The state of the widgets stands on the disk, so the draft goes over.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn again(slot: &str) -> Result<()> {
  let program = env::current_exe().map_err(Fault::at(Path::new("furb")))?;
  Err(Fault::at(&program)(Command::new(&program).args(env::args_os().skip(1)).env(SLOT, slot).exec()))
}

/// Try to reach the daemon, and start one when none answers. It gives what the widgets must hear.
fn join(here: &Here<'_>, link: &mut Link, now: f64) -> Option<String> {
  let Link::Down { child, next } = link else { return None };
  if *next > now {
    return None;
  }
  if let Some(far) = here.far {
    let got = far.reach(here, false).and_then(|(stream, ssh)| Lines::of(stream).map(|lines| (lines, ssh)).map_err(Fault::at(&here.site.session)));
    return match got {
      Ok((lines, ssh)) => {
        *link = Link::Up { lines, ssh: Some(ssh) };
        None
      }
      Err(why) => {
        *next = now + 5.0;
        Some(json!(["lost", why.to_string()]).to_string())
      }
    };
  }
  *next = now + 0.05;
  if let Ok(lines) = UnixStream::connect(here.site.socket()).and_then(Lines::of) {
    *link = Link::Up { lines, ssh: None };
    return Some(json!(["linked"]).to_string());
  }
  let ended = match child {
    None => None,
    Some(child) => match child.try_wait() {
      Ok(None) => return None,
      Ok(Some(_)) | Err(_) => Some(()),
    },
  };
  let started = here.site.start();
  let why = match (&started, ended) {
    (Err(why), _) => Some(why.to_string()),
    (Ok(_), Some(())) => Some(last(here)),
    (Ok(_), None) => None,
  };
  *child = started.ok();
  if ended.is_some() {
    *next = now + 1.0;
  }
  why.map(|why| json!(["lost", why]).to_string())
}

/// What a daemon that ended wrote last.
fn last(here: &Here<'_>) -> String {
  let said = fs::read_to_string(here.site.session.join("daemon.log")).unwrap_or_default();
  said.lines().last().map_or_else(|| "the daemon ended and said nothing".to_owned(), |line| format!("the daemon ended: {line}"))
}

impl Window<'_> {
  /// Give a new sandbox what it needs before its first frame.
  fn begin(&mut self, old: &RawValue) -> Result<()> {
    let folder = self.here.site.folder.strip_prefix(&self.here.places.home).map_or_else(|_| self.here.site.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    let folder = self.here.far.map_or(folder, Far::name);
    // A sandbox counts what it sends from one, so each sandbox needs a name of its own: two events with one key are one event to a session.
    let id = format!("{}.{}", self.id, self.row);
    (self.state, self.due) = (old.get().to_owned(), f64::INFINITY);
    let about = json!({"id": id, "folder": folder, "offset": offset(), "width": self.size.0, "height": self.size.1});
    let mut events = Events::default();
    events.add(&("open", about, old))?;
    let mut kits: Vec<_> = self.texts.kits.iter().filter(|(name, code)| self.shut.get(*name) != Some(code)).collect();
    kits.sort_by_key(|(name, _)| *name != "furb"); // each kit builds on the widgets of furb
    for (name, code) in kits {
      events.add(&("kit", name, code))?;
    }
    let next = mem::take(&mut self.next);
    if let Some(next) = next.0.get(1..) {
      events.made(&[next]);
    }
    self.step(false, &mut events, Arena::of(&Bump::new()))
  }

  fn live(&mut self) -> Result<()> {
    let (mut bump, mut events, mut typed) = (Bump::new(), Events::default(), Events::default());
    while self.goes == Goes::On {
      bump.reset();
      let (arena, now) = (Arena::of(&bump), now());
      if let Some(said) = join(self.here, &mut self.link, now) {
        self.next.made(&[said.as_bytes()]);
      }
      if now >= self.watch {
        self.look(now)?;
      }
      if now >= self.ping && let Link::Up { lines, .. } = &mut self.link {
        lines.give("{}");
        self.ping = now + PING;
      }
      self.keep(now)?;
      self.wait(now, &mut typed, arena)?;
      mem::swap(&mut events, &mut self.next);
      // What a session says and what a person does never share a step, since only the second one may speak for him.
      if !events.0.is_empty() || self.clock.is_some_and(|due| due <= self::now()) {
        self.step(false, &mut events, arena)?;
      }
      if !typed.0.is_empty() {
        self.step(true, &mut typed, arena)?;
      }
    }
    Ok(())
  }

  /// Wait for a key, for the session or for the next moment at which something is due.
  fn wait(&mut self, now: f64, typed: &mut Events, arena: Arena<'_>) -> Result<()> {
    let mut due = self.clock.unwrap_or(f64::INFINITY).min(self.watch);
    if !self.next.0.is_empty() {
      due = now;
    }
    if self.term.halves() {
      due = due.min(now + ESCAPE);
    }
    if let Link::Down { next, .. } = &self.link {
      due = due.min(*next);
    }
    let wait = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault::Refused(why.to_string()))?;
    let mut both = arena.all([PollFd::new(self.term.stdin(), PollFlags::IN)]);
    if let Link::Up { lines, .. } = &self.link {
      both.push(lines.waits());
    }
    both.extend(self.programs.values().map(|one| one.lines.waits()));
    match poll(&mut both, Some(&wait)) {
      Ok(_) | Err(Errno::INTR) => {}
      Err(why) => return Err(Fault::File("the terminal".to_owned(), why.into())),
    }
    let mut ready = both.iter().map(|one| !one.revents().is_empty());
    let (key, line) = (ready.next() == Some(true), ready.next() == Some(true));
    drop(both);
    let inputs = if key {
      self.term.read(arena).unwrap_or_else(|| {
        self.goes = Goes::Out;
        arena.list()
      })
    } else if self.term.halves() {
      arena.all([self.term.escape()])
    } else {
      arena.list()
    };
    // A terminal that does not tell when it turns light or dark is asked each time that a person comes back to it.
    if inputs.iter().any(|input| matches!(input, Input::Turned | Input::Focus(true))) {
      self.term.ask()?;
    }
    for input in inputs {
      self.said(&input, typed)?;
    }
    let mut told = Ok(());
    self.programs.retain(|name, one| match one.receive(name, &mut self.next) {
      Ok(lost) => !lost,
      Err(why) => {
        told = Err(why);
        false
      }
    });
    told?;
    if line { self.receive() } else { Ok(()) }
  }

  fn said(&mut self, input: &Input<'_>, typed: &mut Events) -> Result<()> {
    match *input {
      Input::Key(name) => typed.add(&("key", name)),
      Input::Release(name) => typed.add(&("release", name)),
      Input::Text(text) => typed.add(&("type", text)),
      Input::Paste(text) => typed.add(&("paste", text)),
      Input::Mouse { what, x, y } => self.moused(what, (x, y), typed),
      Input::Focus(here) => typed.add(&("focused", here)),
      Input::Paper(color) => typed.add(&("paper", color)),
      Input::Turned | Input::Nothing => typed.add(&["nothing"]),
    }
  }

  /// A press that goes nowhere is a click. One that moves marks a text, and its end gives that text.
  fn moused(&mut self, what: &str, (x, y): (usize, usize), typed: &mut Events) -> Result<()> {
    match (what, self.held) {
      ("down", _) => {
        self.held = Some((y, x));
        self.painter.mark(None);
      }
      ("drag", Some(from)) => self.painter.mark(Some([from, (y, x)])),
      ("up", Some(from)) => {
        self.held = None;
        let text = self.painter.picked();
        self.painter.mark(None);
        return if from == (y, x) || text.is_empty() { typed.add(&("click", self.painter.at(x, y))) } else { typed.add(&("marked", text)) };
      }
      (wheel, _) if wheel.starts_with("wheel") => return typed.add(&("key", wheel)),
      _ => {}
    }
    typed.add(&["nothing"])
  }

  /// What the session said.
  fn receive(&mut self) -> Result<()> {
    let Link::Up { lines, ssh } = &mut self.link else { return Ok(()) };
    let mut why = None;
    let gone = lines.receive(|line| {
      match ssh.as_mut().filter(|ssh| !ssh.opened).map(|ssh| (far::opened(&String::from_utf8_lossy(line)), ssh)) {
        None => self.next.made(&[b"[\"line\",", line, b"]"]),
        Some((Ok(()), ssh)) => {
          (ssh.opened, self.missed) = (true, 0);
          self.next.add(&["linked"])?;
        }
        Some((Err(shut), _)) => why = why.take().or(Some(shut)),
      }
      Ok(())
    })?;
    let lost = gone || why.is_some();
    if lost {
      let ended = ssh.as_mut().zip(self.here.far).map(|(ssh, far)| ssh.ended(far, self.here));
      // A machine that is away is tried again after 1, 2, 4, 8 and then each 15 seconds.
      let next = if ended.is_some() { now() + f64::from(1_u32 << self.missed.min(4)).min(15.0) } else { 0.0 };
      self.missed += u32::from(ended.is_some());
      self.link = Link::Down { child: None, next };
      self.next.add(&("lost", why.or(ended).unwrap_or_else(|| "connecting again".to_owned())))?;
    }
    Ok(())
  }

  /// Take each text of a widget that changed, and the size of the terminal.
  fn look(&mut self, now: f64) -> Result<()> {
    self.watch = now + WATCH;
    let new = built(&self.program);
    let busy = self.programs.values().any(|one| one.busy);
    if new.is_some_and(|new| Some(new) != self.build && new.elapsed().is_ok_and(|age| age.as_secs() >= 1)) {
      if !busy {
        self.goes = Goes::Over;
        return Ok(());
      }
      self.next.add(&["newer"])?;
    }
    let size = self.term.size();
    if size != self.size {
      self.size = size;
      self.painter.forget();
      self.next.add(&("size", size.0, size.1))?;
    }
    if !self.config.stale() && self.stamps.iter().all(|(path, was)| stamp(path) == *was) {
      return Ok(());
    }
    let config = settings(self.here);
    let new = match texts(self.here, &config) {
      Ok((new, _)) if busy && new.base != self.texts.base => return Ok(()),
      Ok((new, stamps)) => {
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
      return self.again("");
    }
    for (name, code) in self.texts.kits.iter().filter(|(name, code)| old.kits.get(*name) != Some(code)) {
      self.next.add(&("kit", name, code))?;
    }
    for name in old.kits.keys().filter(|name| !self.texts.kits.contains_key(*name)) {
      self.next.add(&("kit", name, ""))?;
    }
    Ok(())
  }

  /// Begin again in a new sandbox, which reads the session anew. What the widgets kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    let old = RawValue::from_string(mem::take(&mut self.state))?;
    self.sandbox = fresh(self.here, &self.interpreter, &self.texts)?;
    self.next.0.clear();
    self.programs.clear();
    if matches!(self.link, Link::Up { .. }) {
      self.link = Link::Down { child: None, next: 0.0 };
    }
    if !why.is_empty() {
      self.next.add(&("note", why))?;
    }
    self.begin(&old)
  }

  /// Give the events of one moment to the widgets, do what they ask, and show what they give.
  fn step(&mut self, acting: bool, events: &mut Events, arena: Arena<'_>) -> Result<()> {
    self.row += 1;
    let done = block_on(self.sandbox.step(now(), self.row, events.whole()));
    events.0.clear();
    let said = done.and_then(|()| self.sandbox.said()).map(|said| (said.clock, arena.copy(said.calls.get()), arena.copy(said.waits.get())));
    let (clock, calls, tree) = match said {
      Ok(said) => said,
      Err(why) => return self.failed(why),
    };
    self.clock = clock;
    for call in serde_json::from_str::<Vec<Ask>>(calls)? {
      self.call(acting, call, arena)?;
    }
    let text = self.painter.frame(Tree::of(tree, arena)?, self.size, arena)?;
    self.term.write(text.as_bytes())?;
    if let Some(news) = self.painter.news() {
      self.next.made(&[news]);
    }
    Ok(())
  }

  /// A step that has no answer: shut the kit whose widget ran, or begin again in a new sandbox.
  fn failed(&mut self, why: Stopped) -> Result<()> {
    self.faults = if now() - self.failed < CALM { self.faults + 1 } else { 1 };
    self.failed = now();
    let (guilty, why) = match why {
      Stopped::Cut { program, why } => (program, why),
      Stopped::Raised(why) => (String::new(), why),
    };
    if let Some(code) = self.texts.kits.get(&guilty) {
      self.shut.insert(guilty.clone(), code.clone());
      self.faults = 0;
      return self.again(&format!("window.py of {guilty} computed too long, so it is off until its text changes: {why}"));
    }
    if self.faults >= FAULTS {
      return Err(Fault::Refused(format!("the window failed {FAULTS} times in a row: {why}")));
    }
    self.again(&format!("the window failed and began again: {}", why.lines().last().unwrap_or_default()))
  }

  fn call(&mut self, acting: bool, (kind, one, more): Ask<'_>, arena: Arena<'_>) -> Result<()> {
    let (one, tree) = (one.get(), |json| Tree::of(json, arena));
    match tree(kind.get())?.text() {
      "send" => {
        // An event has a key. One that the state holds already began with a key press of an earlier step.
        let key = tree(one)?.get("key").text();
        if !key.is_empty() && !acting && matches!(tree(&self.state)?.get("sent").get(key), Tree::Nothing) {
          self.next.add(&("note", "a widget tried to speak for you with no key or click of yours"))?;
        } else if let Link::Up { lines, .. } = &mut self.link {
          lines.give(one);
        }
      }
      "keep" => {
        one.clone_into(&mut self.state);
        if more.get() == "true" {
          self.due = 0.0;
          self.keep(f64::INFINITY)?;
        } else {
          self.due = self.due.min(now() + PAUSE);
        }
      }
      "theme" => {
        self.painter.dress(tree(one)?);
        self.painter.forget();
      }
      "copy" => {
        let text = only(tree(one)?.text(), |sign| sign.is_ascii_alphanumeric() || "+/=".contains(sign));
        self.term.write(arena.text(format_args!("\x1b]52;c;{text}\x07")).as_bytes())?;
      }
      "title" => {
        let plain = only(tree(one)?.text(), |sign| !sign.is_control());
        self.term.write(arena.text(format_args!("\x1b]2;{plain}\x07")).as_bytes())?;
      }
      "status" => {
        let said = tree(one)?.text();
        let (plain, kind) = (only(said, |sign| !sign.is_control()), if said == "blocked" { ":kind=question" } else { "" });
        self.term.write(arena.text(format_args!("\x1b]7501;app=furb:state={plain}{kind}\x1b\\")).as_bytes())?;
      }
      "quit" => self.goes = Goes::Out,
      "start" => {
        let name = tree(one)?.text();
        match self.start(tree(more.get())?) {
          Ok(program) => drop(self.programs.insert(name.to_owned(), program)),
          Err(why) => self.next.add(&("ended", name, why.to_string()))?,
        }
      }
      "give" => if let Some(program) = self.programs.get_mut(tree(one)?.text()) {
        if more.get() == "null" { program.lines.end() } else { program.lines.give(more.get()) }
      },
      other => self.next.add(&("note", arena.text(format_args!("a window cannot do {other}"))))?,
    }
    Ok(())
  }

  /// Start a program of a kit beside this window.
  fn start(&self, asked: Tree<'_>) -> Result<Program> {
    let (Here { shipped, places, .. }, kit) = (self.here, asked.get("kit").text());
    let program = self.config.trusts(shipped, &places.home, kit).map_err(Fault::Refused)?.folder.join(asked.get("file").text());
    Program::start(&program, asked.get("words"), &shipped.home.join("state").join(kit)).map_err(Fault::at(&program))
  }

  /// Write what the widgets keep once its time came. It stays in memory too, since it says what a person sent.
  fn keep(&mut self, now: f64) -> Result<()> {
    if self.due <= now && self.due.is_finite() {
      self.due = f64::INFINITY;
      self.slot.write(&self.state)?;
    }
    Ok(())
  }
}
