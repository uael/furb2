//! window: what a person sees when he types `furb`. Its parts are Python in a heap of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod draw;
mod program;
mod term;

use crate::{Here, fault::{Fault, Result}, shipped::Shipped, talk};
use furb_machine::files;
use furb_agent::{Guest, Heap, Stopped};
use compio::runtime::Runtime;
use draw::Painter;
use program::Program;
use rustix::{event::{PollFd, PollFlags, Timespec, poll}, io::Errno};
use serde_json::{Value, json};
use std::{collections::BTreeMap, env, fs, io::{ErrorKind, Read as _, Write as _}, mem, os::unix::{net::UnixStream, process::CommandExt as _}, path::Path, process::{self, Child, Command}, time::{Duration, SystemTime, UNIX_EPOCH}};
use term::{Input, Term};

/// How often it looks for a new text of a part, and for the size of a terminal that does not tell it.
const WATCH: f64 = 0.25;
/// How long a changed draft may stand in memory alone.
const PAUSE: f64 = 0.5;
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
  kits: BTreeMap<String, String>,
}

#[derive(PartialEq, Eq)]
enum Goes {
  On,
  Out,
  /// A newer build stands in the place of this one.
  Over,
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
  /// Where a button of the mouse went down, as a row and a column.
  held: Option<(usize, usize)>,
  /// The file that holds what the parts of this person keep.
  kept: String,
  /// The text of each kit that was cut. It stays out until it has another text.
  shut: BTreeMap<String, String>,
  goes: Goes,
  /// What the parts of the kits started here, by the name that they gave it.
  programs: BTreeMap<String, Program>,
  /// The build that this process runs, by the time of its file.
  build: Option<SystemTime>,
}

#[expect(clippy::disallowed_methods, reason = "the one place where a window reads the clock")]
fn now() -> f64 {
  SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |since| since.as_secs_f64())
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
  let kits = [("furb".to_owned(), text("window/parts.py")?)].into_iter().chain(Shipped::windows(&here.config())?).collect();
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
  let mut window = Window { here, runtime, guest, heap, texts, term, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0, state: None, next: early.into_iter().collect(), faults: 0, held: None, kept, shut: BTreeMap::new(), goes: Goes::On, programs: BTreeMap::new(), build: built() };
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
fn last(here: &Here) -> String {
  let said = fs::read_to_string(here.session.join("daemon.log")).unwrap_or_default();
  said.lines().last().map_or_else(|| "the daemon ended and said nothing".to_owned(), |line| format!("the daemon ended: {line}"))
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
    let mut kits: Vec<_> = self.texts.kits.iter().filter(|(name, code)| self.shut.get(*name) != Some(code)).collect();
    kits.sort_by_key(|(name, _)| *name != "furb"); // each kit builds on the parts of furb
    events.extend(kits.into_iter().map(|(name, code)| json!(["kit", name, code]).to_string()));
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
    if self.programs.values().any(|one| one.output().is_none()) {
      due = due.min(now + program::ENDS);
    }
    let wait = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault::Refused(why.to_string()))?;
    let mut both = vec![PollFd::new(self.term.stdin(), PollFlags::IN)];
    if let Link::Up { stream, out, .. } = &self.link {
      both.push(PollFd::new(stream, if out.is_empty() { PollFlags::IN } else { PollFlags::IN | PollFlags::OUT }));
    }
    let linked = both.len();
    for one in self.programs.values() {
      both.extend(one.output().map(|output| PollFd::new(output, PollFlags::IN)));
      both.extend(one.input().map(|input| PollFd::new(input, PollFlags::OUT)));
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
    let mut heard = if linked > 1 && ready.get(1) == Some(&true) { self.hear() } else { Vec::new() };
    heard.extend(self.programs.iter_mut().flat_map(|(name, one)| one.hear(name)));
    self.programs.retain(|_, one| !one.ended());
    Ok((typed, heard))
  }

  fn said(&mut self, input: Input) -> Value {
    match input {
      Input::Key(name) => json!(["key", name]),
      Input::Release(name) => json!(["release", name]),
      Input::Text(text) => json!(["type", text]),
      Input::Paste(text) => json!(["paste", text]),
      Input::Mouse { what, x, y } => self.moused(what, x, y),
      Input::Focus(here) => json!(["focused", here]),
      Input::Paper(color) => json!(["paper", color]),
      Input::Turned | Input::Again | Input::Nothing => json!(["nothing"]),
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
    let busy = self.programs.values().any(Program::busy);
    if new.is_some_and(|new| Some(new) != self.build && new.elapsed().is_ok_and(|age| age.as_secs() >= 1)) {
      if !busy {
        self.goes = Goes::Over;
        return Ok(());
      }
      self.next.push(json!(["newer"]).to_string());
    }
    let size = self.term.size();
    if size != self.size {
      self.size = size;
      self.painter.forget();
      self.next.push(json!(["size", size.0, size.1]).to_string());
    }
    let new = match texts(self.here) {
      Ok(new) if new != self.texts && (!busy || new.base == self.texts.base) => new,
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

  /// Begin again in a new heap, which reads the session anew. What the parts kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    let old = fs::read(self.here.session.join(&self.kept)).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or(Value::Null);
    self.heap = fresh(self.here, &self.runtime, &self.guest, &self.texts)?;
    self.next.clear();
    self.programs.clear();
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
    self.faults = 0;
    self.clock = said.clock;
    for act in &said.acts {
      self.act(acting, &serde_json::from_str(act.get())?)?;
    }
    let bytes = self.painter.frame(&said.waits, self.size.0, self.size.1);
    self.term.write(&bytes)?;
    self.next.extend(self.painter.news().map(|news| news.to_string()));
    Ok(())
  }

  fn act(&mut self, acting: bool, act: &Value) -> Result<()> {
    let one = act.get(1).unwrap_or(&Value::Null);
    match act.get(0).and_then(Value::as_str).unwrap_or_default() {
      "send" => {
        // An event has a key. One that the state holds already began with a key press of an earlier step.
        let key = one.get("key").and_then(Value::as_str).unwrap_or_default();
        let known = self.state.as_ref().and_then(|(state, _)| state.pointer("/sent")?.get(key)).is_some();
        if !key.is_empty() && !acting && !known {
          self.next.push(json!(["note", "a part tried to speak for you with no key or click of yours"]).to_string());
        } else if let Link::Up { out, .. } = &mut self.link {
          out.extend_from_slice(format!("{one}\n").as_bytes());
        }
      }
      "keep" => {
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
      "start" | "give" | "end" => self.program(act),
      other => self.next.push(json!(["note", format!("a window cannot do {other}")]).to_string()),
    }
    Ok(())
  }

  /// Start a program of a kit beside this window, give it a line, or end it by the end of what it reads.
  fn program(&mut self, act: &Value) {
    let word = |at: usize| act.get(at).and_then(Value::as_str).unwrap_or_default();
    let name = word(1).to_owned();
    match word(0) {
      "start" => {
        let words = act.get(4).and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str);
        let (shipped, config) = (&self.here.shipped, self.here.config());
        let kit = config.trusts(shipped, &self.here.home, word(2)).map_err(Fault::Refused);
        match kit.and_then(|kit| Program::start(&kit.folder, word(3), words, &shipped.home.join("state").join(word(2)))) {
          Ok(one) => { self.programs.insert(name, one); }
          Err(why) => self.next.push(json!(["ended", name, why.to_string()]).to_string()),
        }
      }
      "give" => if let Some(one) = self.programs.get_mut(&name) { one.give(act.get(2).unwrap_or(&Value::Null)) },
      _ => if let Some(one) = self.programs.get_mut(&name) { one.end() },
    }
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
