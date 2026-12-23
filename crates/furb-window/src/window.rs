//! window: what a person sees when he types `furb`. Its widgets are Python in a sandbox of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod draw;
mod term;

use crate::{Far, Fault, Here, Result, far::{self, PING, Ssh}};
use furb_config::{Config, Known, Shipped};
use furb_machine::files;
use furb_agent::{Interpreter, Sandbox, Stopped};
use compio::runtime::Runtime;
use draw::Painter;
use rustix::{event::{PollFd, PollFlags, Timespec, poll}, io::Errno};
use serde_json::{Value, json};
use std::{collections::BTreeMap, env, fs, io::{self, ErrorKind, Read as _, Write as _}, mem, os::unix::{net::UnixStream, process::CommandExt as _}, path::{Path, PathBuf}, process::{self, Child, Command}, time::{Duration, SystemTime, UNIX_EPOCH}};
use term::{Input, Term};

/// How often it looks for a new text of a widget, and for the size of a terminal that does not tell it.
const WATCH: f64 = 0.25;
/// How long a changed draft may stand in memory alone.
const PAUSE: f64 = 0.5;
/// How long after an escape the rest of a key can come.
const ESCAPE: f64 = 0.03;
/// The most that it reads of the session before it draws.
const MOST: usize = 1 << 20;
/// A step of the widgets that computes longer than this is cut: about a second, since the first step after an open takes the whole past.
const FUEL: u64 = 10_000_000_000;
/// After so many faults of its sandbox in a row, a window ends and says why.
const FAULTS: u32 = 3;
/// A fault that comes this many seconds after another one is of the same row.
const CALM: f64 = 30.0;

enum Link {
  Down { child: Option<Child>, next: f64 },
  Up { stream: UnixStream, rest: Vec<u8>, out: Vec<u8>, ssh: Option<Ssh> },
}

/// What the sandbox of a window is made of: its kernel and its engine, and then each kit by its name.
#[derive(PartialEq, Eq)]
struct Texts {
  base: String,
  kits: BTreeMap<String, String>,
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
  runtime: Runtime,
  interpreter: Interpreter,
  sandbox: Sandbox,
  texts: Texts,
  term: Term,
  painter: Painter,
  link: Link,
  size: (usize, usize),
  id: String,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  /// What the widgets keep, and when it goes to the disk.
  state: Option<(Value, f64)>,
  next: Vec<String>,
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
  /// The build that this process runs, by the time of its file.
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

  fn write(&self, state: &Value) -> Result<()> {
    files::replace(&self.path, state.to_string().as_bytes()).map_err(Fault::at(&self.path))
  }

  /// The slot of a window that opens, with what it finds there: that of the window which closed last, or a new one beside those that are open.
  /// What another closed window never sent goes along, and its draft stands among what was typed before.
  fn open(folder: &Path) -> Result<(Self, Value)> {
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
        own.write(&state)?;
        other.write(&old)?;
      }
    }
    Ok((own, state))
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

fn texts(here: &Here<'_>) -> Result<Texts> {
  let text = |name: &str| {
    let path = here.shipped.root.join(name);
    fs::read_to_string(&path).map_err(Fault::at(&path))
  };
  let base = json!([text("interpreter/kernel.py")? + &text("window/kernel.py")?, text("window/window.py")?, []]).to_string();
  let kits = [("furb".to_owned(), text("window/widgets.py")?)].into_iter().chain(Shipped::windows(&Config::read(here.shipped, here.places, &Known::new()))?).collect();
  Ok(Texts { base, kits })
}

/// A sandbox that has seen nothing yet. The first one of a text takes a second, and each later one comes from its snapshot.
fn fresh(here: &Here<'_>, runtime: &Runtime, interpreter: &Interpreter, texts: &Texts) -> Result<Sandbox> {
  let path = here.shipped.home.join("snapshots").join(format!("{}.window.{}", files::digest(texts.base.as_bytes()), interpreter.name()));
  runtime.block_on(async {
    let snapshot = match fs::read(&path) {
      Ok(snapshot) => snapshot,
      Err(_) => {
        let snapshot = interpreter.boot(&texts.base).await?;
        files::replace(&path, &snapshot).map_err(Fault::at(&path))?;
        snapshot
      }
    };
    Ok(interpreter.wake(&snapshot, 0).await?.with_fuel(FUEL))
  })
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here<'_>) -> Result<()> {
  let texts = texts(here)?;
  let first = match here.far {
    None => None,
    Some(far) => {
      writeln!(io::stderr(), "furb: reaching {}", far.host).map_err(|why| Fault::File("the terminal".to_owned(), why))?;
      let (stream, ssh) = far.enter(here)?;
      stream.set_nonblocking(true).map_err(Fault::at(&here.site.session))?;
      Some(Link::Up { stream, rest: Vec::new(), out: Vec::new(), ssh: Some(ssh) })
    }
  };
  let term = Term::enter()?;
  let runtime = Runtime::new().map_err(Fault::at(&here.site.session))?;
  let (mut link, early) = first.map_or((Link::Down { child: None, next: 0.0 }, None), |link| (link, Some(json!(["linked"]).to_string())));
  let early = early.or_else(|| join(here, &mut link, now()));
  let interpreter = Interpreter::new(here.interpreter, here.cache)?;
  let sandbox = fresh(here, &runtime, &interpreter, &texts)?;
  let (slot, old) = Slot::open(&here.site.session)?;
  let id = format!("{:x}{:x}", process::id(), now().to_bits() >> 12);
  let size = term.size();
  let mut window = Window { here, runtime, interpreter, sandbox, texts, term, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0, state: None, next: early.into_iter().collect(), faults: 0, failed: 0.0, held: None, slot, ping: 0.0, missed: 0, shut: BTreeMap::new(), goes: Goes::On, build: built() };
  let done = window.begin(&old).and_then(|()| window.live());
  window.keep(f64::INFINITY)?;
  let newer = (window.goes == Goes::Over).then(|| window.slot.name.clone());
  drop(window);
  done?;
  newer.map_or(Ok(()), |slot| again(&slot))
}

/// When the file of this program was built. A file that is not old enough can still be half written.
fn built() -> Option<SystemTime> {
  env::current_exe().ok().and_then(|path| fs::metadata(path).ok()).and_then(|file| file.modified().ok())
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
    let got = far.reach(here, false).and_then(|(stream, ssh)| stream.set_nonblocking(true).map(|()| (stream, ssh)).map_err(Fault::at(&here.site.session)));
    return match got {
      Ok((stream, ssh)) => {
        *link = Link::Up { stream, rest: Vec::new(), out: Vec::new(), ssh: Some(ssh) };
        None
      }
      Err(why) => {
        *next = now + 5.0;
        Some(json!(["lost", why.to_string()]).to_string())
      }
    };
  }
  *next = now + 0.05;
  if let Ok(stream) = UnixStream::connect(here.site.socket()) && stream.set_nonblocking(true).is_ok() {
    *link = Link::Up { stream, rest: Vec::new(), out: Vec::new(), ssh: None };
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
  fn begin(&mut self, old: &Value) -> Result<()> {
    let folder = self.here.site.folder.strip_prefix(&self.here.places.home).map_or_else(|_| self.here.site.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    let folder = self.here.far.map_or(folder, Far::name);
    // A sandbox counts what it sends from one, so each sandbox needs a name of its own: two events with one key are one event to a session.
    let id = format!("{}.{}", self.id, self.row);
    self.state = Some((old.clone(), f64::INFINITY));
    let about = json!({"id": id, "folder": folder, "offset": offset(), "width": self.size.0, "height": self.size.1});
    let mut events = vec![json!(["open", about, old]).to_string()];
    events.extend(self.texts.kits.iter().filter(|(name, code)| self.shut.get(*name) != Some(code)).map(|(name, code)| json!(["kit", name, code]).to_string()));
    events.append(&mut self.next);
    self.step(false, &events)
  }

  fn live(&mut self) -> Result<()> {
    while self.goes == Goes::On {
      let now = now();
      if let Some(said) = join(self.here, &mut self.link, now) {
        self.next.push(said);
      }
      if now >= self.watch {
        self.look(now)?;
      }
      if now >= self.ping && let Link::Up { out, .. } = &mut self.link {
        out.extend_from_slice(b"{}\n");
        self.ping = now + PING;
      }
      self.keep(now)?;
      let (typed, heard) = self.wait(now)?;
      let mut events = mem::take(&mut self.next);
      events.extend(heard);
      // What a session says and what a person does never share a step, since only the second one may speak for him.
      if !events.is_empty() || self.clock.is_some_and(|due| due <= self::now()) {
        self.step(false, &events)?;
      }
      if !typed.is_empty() {
        self.step(true, &typed)?;
      }
    }
    Ok(())
  }

  /// Wait for a key, for the session or for the next moment at which something is due.
  fn wait(&mut self, now: f64) -> Result<(Vec<String>, Vec<String>)> {
    let mut due = self.clock.unwrap_or(f64::INFINITY).min(self.watch);
    if !self.next.is_empty() {
      due = now;
    }
    if self.term.halves() {
      due = due.min(now + ESCAPE);
    }
    if let Link::Down { next, .. } = &self.link {
      due = due.min(*next);
    }
    let wait = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault::Refused(why.to_string()))?;
    let mut both = vec![PollFd::new(self.term.stdin(), PollFlags::IN)];
    if let Link::Up { stream, out, .. } = &self.link {
      both.push(PollFd::new(stream, if out.is_empty() { PollFlags::IN } else { PollFlags::IN | PollFlags::OUT }));
    }
    match poll(&mut both, Some(&wait)) {
      Ok(_) | Err(Errno::INTR) => {}
      Err(why) => return Err(Fault::File("the terminal".to_owned(), why.into())),
    }
    let ready: Vec<bool> = both.iter().map(|one| !one.revents().is_empty()).collect();
    drop(both);
    let typed = if ready.first() == Some(&true) {
      self.term.read().unwrap_or_else(|| {
        self.goes = Goes::Out;
        Vec::new()
      })
    } else if self.term.halves() {
      vec![self.term.escape()]
    } else {
      Vec::new()
    };
    // A terminal that does not tell when it turns light or dark is asked each time that a person comes back to it.
    if typed.iter().any(|input| matches!(input, Input::Turned | Input::Focus(true))) {
      self.term.ask()?;
    }
    let typed = typed.into_iter().map(|input| self.said(input).to_string()).collect();
    Ok((typed, if ready.get(1) == Some(&true) { self.receive() } else { Vec::new() }))
  }

  fn said(&mut self, input: Input) -> Value {
    match input {
      Input::Key(name) => json!(["key", name]),
      Input::Text(text) => json!(["type", text]),
      Input::Paste(text) => json!(["paste", text]),
      Input::Mouse { what, x, y } => self.moused(what, x, y),
      Input::Focus(here) => json!(["focused", here]),
      Input::Paper(color) => json!(["paper", color]),
      Input::Turned | Input::Nothing => json!(["nothing"]),
    }
  }

  /// A press that goes nowhere is a click. One that moves marks a text, and its end gives that text.
  fn moused(&mut self, what: &str, x: usize, y: usize) -> Value {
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
        if from == (y, x) || text.is_empty() {
          return json!(["click", self.painter.at(x, y)]);
        }
        return json!(["marked", text]);
      }
      (wheel, _) if wheel.starts_with("wheel") => return json!(["key", wheel]),
      _ => {}
    }
    json!(["nothing"])
  }

  /// Send what waits, and read what the session said.
  fn receive(&mut self) -> Vec<String> {
    let Link::Up { stream, rest, out, ssh } = &mut self.link else { return Vec::new() };
    let (mut lost, mut why) = (false, None);
    while !out.is_empty() && !lost {
      match stream.write(out) {
        Ok(size) => drop(out.drain(..size)),
        Err(why) if why.kind() == ErrorKind::WouldBlock => break,
        Err(_) => lost = true,
      }
    }
    let (mut bytes, mut whole) = (vec![0; 1 << 16], 0);
    while !lost && whole < MOST {
      match stream.read(&mut bytes) {
        Ok(size) if size > 0 => {
          rest.extend_from_slice(bytes.get(..size).unwrap_or_default());
          whole += size;
        }
        Err(why) if why.kind() == ErrorKind::WouldBlock => break,
        Err(why) if why.kind() == ErrorKind::Interrupted => {}
        Ok(_) | Err(_) => lost = true,
      }
    }
    let end = rest.iter().rposition(|byte| *byte == b'\n').map_or(0, |at| at + 1);
    let lines: Vec<u8> = rest.drain(..end).collect();
    let (lines, mut events) = (String::from_utf8_lossy(&lines), Vec::new());
    let mut lines = lines.lines();
    if let Some(ssh) = ssh && !ssh.opened && let Some(first) = lines.next() {
      match far::opened(first) {
        Ok(()) => {
          (ssh.opened, self.missed) = (true, 0);
          events.push(json!(["linked"]).to_string());
        }
        Err(shut) => (lost, why) = (true, Some(shut)),
      }
    }
    events.extend(lines.map(|line| format!("[\"line\",{line}]")));
    if lost {
      let ended = ssh.as_mut().zip(self.here.far).map(|(ssh, far)| ssh.ended(far, self.here));
      // A machine that is away is tried again after 1, 2, 4, 8 and then each 15 seconds.
      let next = if ended.is_some() { now() + f64::from(1_u32 << self.missed.min(4)).min(15.0) } else { 0.0 };
      self.missed += u32::from(ended.is_some());
      self.link = Link::Down { child: None, next };
      events.push(json!(["lost", why.or(ended).unwrap_or_else(|| "connecting again".to_owned())]).to_string());
    }
    events
  }

  /// Take each text of a widget that changed, and the size of the terminal.
  fn look(&mut self, now: f64) -> Result<()> {
    self.watch = now + WATCH;
    let new = built();
    if new.is_some_and(|new| Some(new) != self.build && new.elapsed().is_ok_and(|age| age.as_secs() >= 1)) {
      self.goes = Goes::Over;
      return Ok(());
    }
    let size = self.term.size();
    if size != self.size {
      self.size = size;
      self.painter.forget();
      self.next.push(json!(["size", size.0, size.1]).to_string());
    }
    let new = match texts(self.here) {
      Ok(new) if new != self.texts => new,
      Ok(_) => return Ok(()),
      Err(why) => {
        self.next.push(json!(["note", why.to_string()]).to_string());
        self.watch = now + 5.0;
        return Ok(());
      }
    };
    let old = mem::replace(&mut self.texts, new);
    if old.base != self.texts.base {
      return self.again("");
    }
    for (name, code) in self.texts.kits.iter().filter(|(name, code)| old.kits.get(*name) != Some(code)) {
      self.next.push(json!(["kit", name, code]).to_string());
    }
    for name in old.kits.keys().filter(|name| !self.texts.kits.contains_key(*name)) {
      self.next.push(json!(["kit", name, ""]).to_string());
    }
    Ok(())
  }

  /// Begin again in a new sandbox, which reads the session anew. What the widgets kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    let old = self.slot.read();
    self.sandbox = fresh(self.here, &self.runtime, &self.interpreter, &self.texts)?;
    self.next.clear();
    if matches!(self.link, Link::Up { .. }) {
      self.link = Link::Down { child: None, next: 0.0 };
    }
    if !why.is_empty() {
      self.next.push(json!(["note", why]).to_string());
    }
    self.begin(&old)
  }

  /// Give the events of one moment to the widgets, do what they ask, and show what they give.
  fn step(&mut self, acting: bool, events: &[String]) -> Result<()> {
    self.row += 1;
    let said = match self.runtime.block_on(self.sandbox.step(now(), self.row, &format!("[{}]", events.join(",")))) {
      Ok(said) => said,
      Err(why) => {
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
        return self.again(&format!("the window failed and began again: {}", why.lines().last().unwrap_or_default()));
      }
    };
    self.clock = said.clock;
    for call in &said.calls {
      self.call(acting, &serde_json::from_str(call.get())?)?;
    }
    let bytes = self.painter.frame(&said.waits, self.size.0, self.size.1);
    self.term.write(&bytes)?;
    self.next.extend(self.painter.news().map(|news| news.to_string()));
    Ok(())
  }

  fn call(&mut self, acting: bool, call: &Value) -> Result<()> {
    let one = call.get(1).unwrap_or(&Value::Null);
    match call.get(0).and_then(Value::as_str).unwrap_or_default() {
      "send" => {
        // An event has a key. One that the state holds already began with a key press of an earlier step.
        let key = one.get("key").and_then(Value::as_str).unwrap_or_default();
        let known = self.state.as_ref().and_then(|(state, _)| state.pointer("/sent")?.get(key)).is_some();
        if !key.is_empty() && !acting && !known {
          self.next.push(json!(["note", "a widget tried to speak for you with no key or click of yours"]).to_string());
        } else if let Link::Up { out, .. } = &mut self.link {
          out.extend_from_slice(format!("{one}\n").as_bytes());
        }
      }
      "keep" => {
        let at = if call.get(2) == Some(&Value::Bool(true)) { 0.0 } else { now() + PAUSE };
        let at = self.state.as_ref().map_or(at, |(_, before)| before.min(at));
        self.state = Some((one.clone(), at));
        if at == 0.0 {
          self.keep(f64::INFINITY)?;
        }
      }
      "theme" => {
        self.painter.dress(one);
        self.painter.forget();
      }
      "copy" => {
        let text: String = one.as_str().unwrap_or_default().chars().filter(|sign| sign.is_ascii_alphanumeric() || "+/=".contains(*sign)).collect();
        self.term.write(format!("\x1b]52;c;{text}\x07").as_bytes())?;
      }
      "title" | "status" => {
        let plain: String = one.as_str().unwrap_or_default().chars().filter(|sign| !sign.is_control()).collect();
        let said = if call.get(0) == Some(&json!("title")) {
          format!("\x1b]2;{plain}\x07")
        } else {
          format!("\x1b]7501;app=furb:state={plain}{}\x1b\\", if plain == "blocked" { ":kind=question" } else { "" })
        };
        self.term.write(said.as_bytes())?;
      }
      "quit" => self.goes = Goes::Out,
      other => self.next.push(json!(["note", format!("a window cannot do {other}")]).to_string()),
    }
    Ok(())
  }

  /// Write what the widgets keep once its time came. It stays in memory too, since it says what a person sent.
  fn keep(&mut self, now: f64) -> Result<()> {
    if let Some((state, at)) = &mut self.state && *at <= now && at.is_finite() {
      *at = f64::INFINITY;
      self.slot.write(state)?;
    }
    Ok(())
  }
}
