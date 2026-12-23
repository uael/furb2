//! window: what a person sees when he types `furb`. Its parts are Python in a heap of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod draw;
mod sent;
mod term;

use crate::{Here, fault::{Fault, Result}, shipped::Shipped, talk};
use furb_machine::files;
use furb_agent::{Guest, Heap, Stopped};
use compio::runtime::Runtime;
use draw::Painter;
use sent::Sent;
use rustix::{event::{PollFd, PollFlags, Timespec, poll}, io::Errno};
use serde_json::{Value, json};
use std::{collections::BTreeMap, env, fs, io::{ErrorKind, Read as _, Write as _}, mem, os::unix::{net::UnixStream, process::CommandExt as _}, path::Path, process::{self, Child, Command}, time::{Duration, SystemTime, UNIX_EPOCH}};
use term::{Input, Term};

/// How often it looks for a new text of a part, and for the size of a terminal that does not tell it.
const WATCH: f64 = 0.25;
/// How long a changed draft may stand in memory alone.
const PAUSE: f64 = 0.5;
/// How long the pointer rests on a thing before its parts hear of it.
const REST: f64 = 0.35;
/// How long two presses in one place count as one of two.
const TWICE: f64 = 0.4;
/// How often the feed moves by a row while a drag stands at its edge.
const PULL: f64 = 0.04;
/// How long after an escape the rest of a key can come.
const ESCAPE: f64 = 0.03;
/// The most that it reads of the session before it draws.
const MOST: usize = 1 << 20;
/// A step of the parts that computes longer than this is cut: about half a second.
const FUEL: u64 = 2_000_000_000;
/// After so many faults of its heap in a row, a window ends and says why.
const FAULTS: u32 = 3;

enum Link {
  Down { child: Option<Child>, next: f64 },
  Up { stream: UnixStream, rest: Vec<u8>, out: Vec<u8> },
}

/// What the heap of a window is made of: its kernel and its engine, and then each kit by its name.
#[derive(PartialEq, Eq)]
struct Texts {
  base: String,
  /// Each with its place: furb first, then as the setting `order` says, then by name. A later one stands over those before it.
  kits: BTreeMap<String, (usize, String)>,
}

#[derive(PartialEq, Eq)]
enum Goes {
  On,
  Out,
  /// A newer build stands in the place of this one.
  Over,
}

/// The pointer of the mouse, which keys can move too.
#[derive(Default)]
struct Pointer {
  /// Its column and its row.
  at: (usize, usize),
  rest: Rest,
  /// It goes by keys: alt with up and down take it to each thing that takes a press.
  by_key: bool,
  /// The shape that it has.
  shape: &'static str,
}

/// Whether the pointer rests on a thing, and whether the parts know.
#[derive(Default)]
enum Rest {
  #[default]
  Nowhere,
  /// The parts hear of it at this time.
  Due(f64),
  Told,
}

struct Window<'a> {
  here: &'a Here,
  runtime: Runtime,
  guest: Guest,
  heap: Heap,
  texts: Texts,
  term: Term,
  painter: Painter,
  link: Link,
  size: (usize, usize),
  id: String,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  /// What the parts keep, and when it goes to the disk.
  state: Option<(Value, f64)>,
  next: Vec<String>,
  faults: u32,
  /// Where a button of the mouse went down, as a row and a column, with the name that stands there.
  held: Option<(usize, usize, String)>,
  /// The presses that came one after another in one place: how many, where and when.
  presses: (u32, (usize, usize), f64),
  pointer: Pointer,
  /// The color of the paper, which a new heap must know too.
  paper: Option<String>,
  /// How the feed moves while a drag stands at an edge of it, and when it moves next.
  pull: Option<(i32, f64)>,
  /// The pointer changed what a frame shows, and no part has to run for it.
  redraw: bool,
  /// The file that holds what the parts of this person keep.
  kept: String,
  sent: Sent,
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

/// Whether an event is something that a person did. A pointer that moves, a wheel, a focus or an answer of the terminal says nothing for him.
fn presses(event: &str) -> bool {
  ["[\"key\",", "[\"type\",", "[\"paste\",", "[\"click\",", "[\"menu\","].iter().any(|kind| event.starts_with(kind)) && !event.starts_with("[\"key\",\"wheel")
}

fn who() -> String {
  env::var("USER").unwrap_or_else(|_| "somebody".to_owned())
}

/// How far the clock of the wall stands from that of the world, in seconds.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
fn offset() -> i64 {
  let said = Command::new("date").arg("+%z").output();
  let clock: i64 = said.ok().and_then(|done| String::from_utf8_lossy(&done.stdout).trim().parse().ok()).unwrap_or(0);
  (clock / 100 * 60 + clock % 100) * 60
}

fn texts(here: &Here) -> Result<Texts> {
  let text = |name: &str| {
    let path = here.shipped.root.join(name);
    fs::read_to_string(&path).map_err(Fault::at(&path))
  };
  let base = json!([text("guest/kernel.py")? + &text("window/kernel.py")?, text("window/window.py")?, []]).to_string();
  let kits = [("furb".to_owned(), text("window/parts.py")?)].into_iter().chain(Shipped::windows(&here.config())?).enumerate().map(|(at, (name, code))| (name, (at, code))).collect();
  Ok(Texts { base, kits })
}

/// A heap that has seen nothing yet. The first one of a text takes a second, and each later one comes from its image.
fn fresh(here: &Here, runtime: &Runtime, guest: &Guest, texts: &Texts) -> Result<Heap> {
  let path = here.shipped.home.join("images").join(format!("{}.window.{}", files::digest(texts.base.as_bytes()), guest.name()));
  runtime.block_on(async {
    let image = match fs::read(&path) {
      Ok(image) => image,
      Err(_) => {
        let image = guest.boot(&texts.base).await?;
        files::replace(&path, &image).map_err(Fault::at(&path))?;
        image
      }
    };
    Ok(guest.wake(&image, 0).await?.with_fuel(FUEL))
  })
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here) -> Result<()> {
  let texts = texts(here)?;
  let term = Term::enter()?;
  let runtime = Runtime::new().map_err(Fault::at(&here.session))?;
  let mut link = Link::Down { child: None, next: 0.0 };
  let early = join(here, &mut link, now());
  let guest = here.guest()?;
  let heap = fresh(here, &runtime, &guest, &texts)?;
  let kept = format!("window.{}.json", who());
  let id = format!("{:x}{:x}", process::id(), now().to_bits() >> 12);
  let size = term.size();
  let old = fs::read(here.session.join(&kept)).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or(Value::Null);
  let mut window = Window { here, runtime, guest, heap, texts, term, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0, state: None, next: early.into_iter().collect(), faults: 0, held: None, presses: (0, (0, 0), 0.0), pointer: Pointer::default(), paper: None, pull: None, redraw: false, kept, shut: BTreeMap::new(), goes: Goes::On, build: built(), sent: Sent::open(here.session.join(format!("sent.{}.json", who())), who()) };
  let done = window.begin(&old).and_then(|()| window.live());
  window.keep(f64::INFINITY)?;
  let newer = window.goes == Goes::Over;
  drop(window);
  done?;
  if newer { again() } else { Ok(()) }
}

/// When the file of this program was built. A file that is not old enough can still be half written.
fn built() -> Option<SystemTime> {
  env::current_exe().ok().and_then(|path| fs::metadata(path).ok()).and_then(|file| file.modified().ok())
}

/// Go on as the build that stands there now. The state of the parts stands on the disk, so the draft goes over.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn again() -> Result<()> {
  let program = env::current_exe().map_err(Fault::at(Path::new("furb")))?;
  Err(Fault::at(&program)(Command::new(&program).exec()))
}

/// Try to reach the daemon, and start one when none answers. It gives what the parts must hear.
fn join(here: &Here, link: &mut Link, now: f64) -> Option<String> {
  let Link::Down { child, next } = link else { return None };
  if *next > now {
    return None;
  }
  *next = now + 0.05;
  if let Ok(stream) = UnixStream::connect(here.door()) && stream.set_nonblocking(true).is_ok() {
    *link = Link::Up { stream, rest: Vec::new(), out: Vec::new() };
    return Some(json!(["linked"]).to_string());
  }
  let ended = match child {
    None => None,
    Some(child) => match child.try_wait() {
      Ok(None) => return None,
      Ok(Some(_)) | Err(_) => Some(()),
    },
  };
  let started = talk::start(here);
  let why = match (&started, ended) {
    (Err(why), _) => Some(why.to_string()),
    (Ok(_), Some(())) => last(here),
    (Ok(_), None) => None,
  };
  *child = started.ok();
  if ended.is_some() {
    *next = now + 1.0;
  }
  why.map(|why| json!(["lost", why]).to_string())
}

/// What a daemon that ended wrote last. One that met another at work ended for it, so the window waits for that one and tells no fault.
fn last(here: &Here) -> Option<String> {
  let said = fs::read_to_string(here.session.join("daemon.log")).unwrap_or_default();
  let line = said.lines().last();
  if line.is_some_and(|line| line.ends_with("another daemon serves this session")) {
    return None;
  }
  Some(line.map_or_else(|| "the daemon ended and said nothing".to_owned(), |line| format!("the daemon ended: {line}")))
}

/// Give a link or a file to the program that this machine opens it with.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
fn opened(what: &str) {
  let program = if cfg!(target_os = "macos") { "open" } else { "xdg-open" };
  let _started = Command::new(program).arg(what).stdin(process::Stdio::null()).stdout(process::Stdio::null()).stderr(process::Stdio::null()).spawn();
}

impl Window<'_> {
  /// Give a new heap what it needs before its first frame.
  fn begin(&mut self, old: &Value) -> Result<()> {
    let folder = self.here.folder.strip_prefix(&self.here.home).map_or_else(|_| self.here.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    // A heap counts what it sends from one, so each heap needs a name of its own: two events with one key are one event to a session.
    let id = format!("{}.{}", self.id, self.row);
    self.state = Some((old.clone(), f64::INFINITY));
    let about = json!({"who": who(), "id": id, "folder": folder, "offset": offset(), "width": self.size.0, "height": self.size.1});
    let mut events = vec![json!(["open", about, old]).to_string()];
    events.extend(self.texts.kits.iter().filter(|(name, (_, code))| self.shut.get(*name) != Some(code)).map(|(name, (at, code))| json!(["kit", name, code, at]).to_string()));
    events.extend(self.paper.as_ref().map(|color| json!(["paper", color]).to_string()));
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
      self.keep(now)?;
      let (typed, heard) = self.wait(now)?;
      let mut events = mem::take(&mut self.next);
      events.extend(heard);
      let time = self::now();
      events.extend(self.passed(time).map(|said| said.to_string()));
      // What a session says and what a person does never share a step, since only the second one may speak for him.
      if !events.is_empty() || self.clock.is_some_and(|due| due <= self::now()) {
        self.step(false, &events)?;
      }
      if !typed.is_empty() {
        let acting = typed.iter().any(|event| presses(event));
        if acting {
          self.sent.moves();
        }
        self.step(acting, &typed)?;
      }
      if mem::take(&mut self.redraw) {
        let bytes = self.painter.again();
        self.term.write(bytes.as_bytes())?;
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
    if let Rest::Due(at) = self.pointer.rest {
      due = due.min(at);
    }
    if let Some((_, at)) = self.pull {
      due = due.min(at);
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
    let mut said: Vec<String> = typed.into_iter().filter_map(|input| self.said(input)).map(|said| said.to_string()).collect();
    said.extend(self.moved().map(|said| said.to_string()));
    let typed = said;
    Ok((typed, if ready.get(1) == Some(&true) { self.hear() } else { Vec::new() }))
  }

  fn said(&mut self, input: Input) -> Option<Value> {
    if matches!(input, Input::Key(_) | Input::Text(_) | Input::Paste(_)) {
      self.painter.mark(None);
    }
    if let Input::Key(name) = &input {
      let by = mem::take(&mut self.pointer.by_key);
      match name.as_str() {
        "alt+up" | "alt+down" => {
          self.pointer.by_key = true;
          let (x, y) = if by { self.pointer.at } else { (0, if name == "alt+up" { self.painter.end() } else { 0 }) };
          let found = self.painter.beside(x, y, name == "alt+down");
          self.pointer.at = found.unwrap_or(self.pointer.at);
          return found.is_none().then(|| json!(["pull", if name == "alt+up" { 3 } else { -3 }]));
        }
        "enter" if by => return Some(json!(["click", self.painter.at(self.pointer.at.0, self.pointer.at.1), self.pointer.at.0, self.pointer.at.1])),
        "tab" if by => return Some(json!(["menu", self.painter.at(self.pointer.at.0, self.pointer.at.1), self.pointer.at.0, self.pointer.at.1])),
        _ if by => {
          self.pointer.at = (usize::MAX, usize::MAX);
          if name == "esc" {
            return None;
          }
        }
        _ => {}
      }
    }
    Some(match input {
      Input::Key(name) => json!(["key", name]),
      Input::Text(text) => json!(["type", text]),
      Input::Paste(text) => json!(["paste", text]),
      Input::Mouse { what, x, y } => return self.moused(what, x, y),
      Input::Focus(here) => json!(["focused", here]),
      Input::Paper(color) => {
        self.paper = Some(color.clone());
        json!(["paper", color])
      }
      Input::Turned | Input::Nothing => return None,
    })
  }

  /// A press that goes nowhere is a click. One that moves marks a text, and its end gives that text. The text that a person types is
  /// the exception: there a press sets the caret, and its parts mark what a drag went over.
  fn moused(&mut self, what: &str, x: usize, y: usize) -> Option<Value> {
    self.pointer.at = (x, y);
    let name = self.painter.at(x, y).to_owned();
    match (what, self.held.clone()) {
      ("down", _) => {
        let (many, place, at) = self.presses;
        self.presses = (if place == (y, x) && now() - at < TWICE { many % 3 + 1 } else { 1 }, (y, x), now());
        self.held = Some((y, x, name.clone()));
        self.redraw = true;
        if let Some(at) = name.strip_prefix("caret ") {
          self.painter.mark(None);
          return Some(json!(["caret", at.parse::<usize>().unwrap_or(0), (["down", "word", "line"]).get(self.presses.0 as usize - 1)]));
        }
        if self.presses.0 > 1 && (name.is_empty() || name.starts_with("tell ")) {
          self.painter.take(y, x, self.presses.0 == 3);
        } else {
          self.painter.mark(Some((y, x)));
        }
      }
      ("drag", Some((_, _, from))) if from.starts_with("caret ") => return name.strip_prefix("caret ").map(|at| json!(["caret", at.parse::<usize>().unwrap_or(0), "drag"])),
      ("drag", Some((_, _, from))) if from == "bar" => return self.painter.along(y).map(|(at, of)| json!(["bar", at, of])),
      ("drag", Some(_)) => {
        let pull = self.painter.drag(y, x);
        self.pull = (pull != 0).then(|| (pull, self.pull.map_or_else(now, |(_, at)| at)));
        self.redraw = true;
      }
      ("up", Some((_, _, from))) => {
        (self.held, self.pull) = (None, None);
        if from.starts_with("caret ") {
          return None;
        }
        if from == "bar" {
          return self.painter.along(y).map(|(at, of)| json!(["bar", at, of]));
        }
        let text = self.painter.picked();
        self.redraw = true;
        if text.trim().is_empty() {
          self.painter.mark(None);
          return Some(json!(["click", name, x, y]));
        }
        return Some(json!(["marked", text]));
      }
      ("menu", _) => return Some(json!(["menu", name, x, y])),
      ("wheelup" | "wheeldown", _) => return Some(json!(["wheel", what, name])),
      _ => {}
    }
    None
  }

  /// What follows from where the pointer is now: how it looks, what it stands on, and what the parts hear of it.
  fn moved(&mut self) -> Option<Value> {
    let (x, y) = self.pointer.at;
    let name = if self.held.is_some() { String::new() } else { self.painter.at(x, y).to_owned() };
    let shape = if name.starts_with("caret ") { "text" } else if name.is_empty() || name.starts_with("tell ") { "default" } else { "pointer" };
    if self.held.is_none() && shape != self.pointer.shape {
      self.pointer.shape = shape;
      self.term.write(format!("\x1b]22;{shape}\x1b\\").as_bytes()).ok()?;
    }
    if !self.painter.hover(&name) {
      return None;
    }
    self.redraw = true;
    let rest = if name.is_empty() || name.starts_with("caret ") { Rest::Nowhere } else { Rest::Due(now() + REST) };
    matches!(mem::replace(&mut self.pointer.rest, rest), Rest::Told).then(|| json!(["rest", ""]))
  }

  /// What time alone brings: the pointer rests on something, or a drag at an edge pulls the feed on.
  fn passed(&mut self, now: f64) -> Option<Value> {
    if let Rest::Due(at) = self.pointer.rest && at <= now {
      self.pointer.rest = Rest::Told;
      return Some(json!(["rest", self.painter.at(self.pointer.at.0, self.pointer.at.1)]));
    }
    let (rows, at) = self.pull.filter(|(_, at)| *at <= now)?;
    self.pull = Some((rows, at.max(now - PULL) + PULL));
    Some(json!(["pull", rows]))
  }

  /// Send what waits, and read what the session said.
  fn hear(&mut self) -> Vec<String> {
    let Link::Up { stream, rest, out } = &mut self.link else { return Vec::new() };
    let mut lost = false;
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
    let mut events: Vec<String> = String::from_utf8_lossy(&lines).lines().map(|line| format!("[\"line\",{line}]")).collect();
    if lost {
      self.link = Link::Down { child: None, next: 0.0 };
      events.push(json!(["lost", "connecting again"]).to_string());
    }
    events
  }

  /// Take each text of a part that changed, and the size of the terminal.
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
    for (name, kit) in self.texts.kits.iter().filter(|(name, kit)| old.kits.get(*name) != Some(kit)) {
      self.next.push(json!(["kit", name, kit.1, kit.0]).to_string());
    }
    for name in old.kits.keys().filter(|name| !self.texts.kits.contains_key(*name)) {
      self.next.push(json!(["kit", name, "", 0]).to_string());
    }
    Ok(())
  }

  /// Begin again in a new heap, which reads the session anew. What the parts kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    let old = fs::read(self.here.session.join(&self.kept)).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or(Value::Null);
    self.heap = fresh(self.here, &self.runtime, &self.guest, &self.texts)?;
    self.next.clear();
    if matches!(self.link, Link::Up { .. }) {
      self.link = Link::Down { child: None, next: 0.0 };
    }
    if !why.is_empty() {
      self.next.push(json!(["note", why]).to_string());
    }
    self.begin(&old)
  }

  /// Give the events of one moment to the parts, do what they ask, and show what they give.
  fn step(&mut self, acting: bool, events: &[String]) -> Result<()> {
    self.row += 1;
    let said = match self.runtime.block_on(self.heap.step(now(), self.row, &format!("[{}]", events.join(",")))) {
      Ok(said) => said,
      Err(why) => {
        self.faults += 1;
        let (guilty, why) = match why {
          Stopped::Cut { program, why } => (program, why),
          Stopped::Raised(why) => (String::new(), why),
        };
        if let Some((_, code)) = self.texts.kits.get(&guilty) {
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
    self.faults = 0;
    self.clock = said.clock;
    for act in &said.acts {
      self.act(acting, &serde_json::from_str(act.get())?)?;
    }
    let bytes = self.painter.frame(&said.waits, self.size.0, self.size.1);
    self.redraw = false;
    self.term.write(&bytes)?;
    self.next.extend(self.painter.news().map(|news| news.to_string()));
    Ok(())
  }

  fn act(&mut self, acting: bool, act: &Value) -> Result<()> {
    let one = act.get(1).unwrap_or(&Value::Null);
    match act.get(0).and_then(Value::as_str).unwrap_or_default() {
      "send" => {
        if !self.sent.takes(acting, one, now())? {
          self.next.push(json!(["line", {"refused": one.get("key"), "why": "a part tried to speak for you with no key or click of yours"}]).to_string());
        } else if let Link::Up { out, .. } = &mut self.link {
          out.extend_from_slice(format!("{one}\n").as_bytes());
        }
      }
      "promise" => self.sent.promises(acting, one, now()),
      "keep" => {
        self.sent.keeps(one.get("sent"));
        let at = if act.get(2) == Some(&Value::Bool(true)) { 0.0 } else { now() + PAUSE };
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
      // It opens only what a person pressed, and only what a browser or the program of a file shows.
      "open" if acting => {
        let what = one.as_str().unwrap_or_default();
        let known = what.starts_with("https://") || what.starts_with("http://");
        let what = if known { what.to_owned() } else { self.here.folder.join(what.strip_prefix("~/").map_or_else(|| what.to_owned(), |rest| self.here.home.join(rest).display().to_string())).display().to_string() };
        if known || Path::new(&what).exists() {
          opened(&what);
        } else {
          self.next.push(json!(["note", format!("there is no {what}")]).to_string());
        }
      }
      "title" | "status" => {
        let plain: String = one.as_str().unwrap_or_default().chars().filter(|sign| !sign.is_control()).collect();
        let said = if act.get(0) == Some(&json!("title")) {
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

  /// Write what the parts keep once its time came. It stays in memory too, since it says what a person sent.
  fn keep(&mut self, now: f64) -> Result<()> {
    if let Some((state, at)) = &mut self.state && *at <= now && at.is_finite() {
      *at = f64::INFINITY;
      let path = self.here.session.join(&self.kept);
      files::replace(&path, state.to_string().as_bytes()).map_err(Fault::at(&path))?;
    }
    Ok(())
  }
}
