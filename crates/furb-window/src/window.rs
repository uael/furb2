//! window: what a person sees when he types `furb`. Its widgets are Python in a sandbox of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod counts;
mod draw;
mod link;
mod program;
mod sent;
mod slot;
mod term;

use crate::{Fault, Here, Result, tree::Tree};
use bumpalo::Bump;
use furb_config::{Config, Mark, stamp};
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_machine::{files::{self, Kind}, job, now};
use futures_executor::block_on;
use draw::{Painter, still};
use link::Link;
use program::{Program, wait};
use sent::Sent;
use slot::{Found, Slot, Stored};
use notify::{Event, PathOp, RecommendedWatcher, Watcher as _, recommended_watcher};
use rustix::event::{PollFd, PollFlags, Timespec};
use serde::{Deserialize as _, Serialize};
use serde_json::{Value, json, value::{RawValue, to_raw_value}};
use std::{cmp::Reverse, collections::{BTreeMap, BTreeSet}, env, ffi::{OsStr, OsString}, fmt::{self, Write as _}, fs, io::{self, Write as _}, iter, mem, os::unix::process::CommandExt as _, path::{Path, PathBuf}, process::{self, Command, Stdio}, thread, time::{Duration, SystemTime}};
pub(crate) use term::gives_back;
use term::{Input, SIGUSR1, Term, raise};

/// How often it looks for a newer furb, and for the size of a terminal that does not tell it. Of a text that changes the system tells, and a look at all
/// of them four times a second was most of what a window at rest computed.
const WATCH: f64 = 5.0;
/// So long after the system told of a change the file is whole. A landing of several files has ten times as long.
const WHOLE: f64 = 0.02;
/// The seconds between two pictures of what moves, where the terminal stands behind ssh.
const FAR: f64 = 0.1;
/// How long a changed draft may stand in memory alone, since a kill takes what stands there.
const PAUSE: f64 = 0.1;
/// How long the pointer rests on a thing before its widgets hear of it.
const REST: f64 = 0.35;
/// The seconds between two pictures of what moves by itself.
const PICTURE: f64 = 1.0 / 30.0;
/// So many snapshots of windows stay, those that were used last. Each is some 25 MB, and serves each session with the same kits.
const SNAPSHOTS: usize = 12;
/// How long two presses in one place count as one of two.
const TWICE: f64 = 0.4;
/// How often the feed moves by a row while a drag stands at its edge.
const PULL: f64 = 0.04;
/// How long the text of the feed must rest before what it brought under a pointer that did not move lights up, and before the widgets hear alone
/// how tall things are. While a hand goes on, its next input brings that along, so no step runs that changes nothing.
const STILL: f64 = 0.06;
/// A step of the widgets that computes longer than this is cut: about a second, since the first step after an open takes the whole past.
const FUEL: u64 = 10_000_000_000;
/// Names to the window that takes the place of this one the page that stands on the screen, so another session with no page of its own begins below it.
const UNDER: &str = "FURB_LEFT";
const PAGE: Kind = Kind { name: "window-page", version: 1 };
/// After so many faults of its sandbox in a row, a window ends and says why.
const FAULTS: u32 = 3;
/// A fault that comes this many seconds after another one is of the same row.
const CALM: f64 = 30.0;
/// After so many seconds with no key and no move of the pointer he is taken to have left what he was at.
const LEFT: f64 = 300.0;
/// Names to a newer build the kits that agents took. It then makes the snapshot of its texts and opens no window.
const READY: &str = "FURB_READY";

/// What the sandbox of a window is made of: its kernel and its engine, and then each kit by its name, furb first. A later one stands over those before it.
struct Texts {
  kernel: String,
  engine: String,
  kits: Vec<(String, String)>,
}

/// What a window stands on: its program, the file of it behind each link, and each file of its texts with the kit that it is of. Once one of them
/// differs, something newer stands there.
#[derive(PartialEq, Eq)]
struct Stands {
  build: Option<SystemTime>,
  program: PathBuf,
  texts: Vec<(String, PathBuf, Mark)>,
}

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
  /// The page of the window before stands here, and knows less than it shows: a press waits, and what he does after it.
  Early,
}

#[derive(PartialEq, Eq)]
enum Goes {
  On,
  Out,
  /// The build that stands there now takes the place of this window, a newer one or as he asked.
  Over,
  /// The person goes on in the session of this id, with the agent of this name or the one that he saw there last, in this terminal. For one on another machine
  /// that and its folder stand behind the id, as `furb` takes them.
  To([String; 2]),
  /// He writes his text in his own editor, in this file, and the window begins again behind it.
  Edits(PathBuf),
}

/// How far a window is with what newer stands in its place.
enum Newer {
  /// There is none, it does not run, or it still makes the snapshot of its texts, which takes seconds.
  Out,
  /// It stands there since the last look. A landing changes several files, so it counts once the next one finds the same.
  Stands,
  Ready,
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
  /// The thing on which it rests, as the widgets heard it. They hear too when it leaves, whatever a press or a drag did meanwhile.
  rests: String,
  /// It stood still since the feed moved under it, and stands on nothing until this moment.
  still: Option<f64>,
}

struct Window<'a> {
  here: &'a Here<'a>,
  interpreter: Interpreter,
  sandbox: Sandbox,
  texts: Texts,
  config: Config,
  term: Term,
  painter: Painter,
  link: Link,
  size: (usize, usize),
  id: String,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  told: notify::Result<RecommendedWatcher>,
  next: Events,
  faults: u32,
  /// When its sandbox failed last. A new sandbox lives a few steps before it meets the same fault, so a step that holds proves nothing.
  failed: f64,
  /// The name that stands where a button of the mouse went down.
  held: Option<String>,
  /// The presses that came one after another in one place: how many, where and when.
  presses: (usize, (usize, usize), f64),
  pointer: Pointer,
  /// What time alone brings, and when: the pointer rests on a thing, or a drag at an edge pulls the feed on.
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
  /// What closed windows kept, until the widgets here saw it.
  others: Vec<Value>,
  sent: Sent,
  goes: Goes,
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
  /// The path by which this furb was started. A landing puts another one there.
  program: PathBuf,
  stands: Option<Stands>,
  newer: Newer,
}

/// Hears of the folders in which its texts and the settings stand, for as long as this value lives. A signal to itself wakes the window, as those that end it. Where the
/// system has no more of it to give, the looks by the clock stay. On Linux a file that is only read is told too, and the window reads them itself.
/// Who begins this anew looks once more soon after, since what was written before it hears a folder is not told.
fn told(stands: Option<&Stands>, config: &Config) -> notify::Result<RecommendedWatcher> {
  let mut told = recommended_watcher(|said: notify::Result<Event>| if said.is_ok_and(|it| !it.kind.is_access()) { drop(raise(SIGUSR1)) })?;
  let paths = stands.iter().flat_map(|one| &one.texts).map(|(_, path, _)| &**path).chain(config.stands_on());
  let folders = paths.filter_map(|path| if path.is_dir() { Some(path) } else { path.parent().filter(|it| it.is_dir()) });
  drop(told.update_paths(folders.map(PathOp::watch_non_recursive).collect()));
  Ok(told)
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

impl Stands {
  /// What stands there now, or nothing while a landing moves the link.
  fn now(program: &Path, root: &Path, config: &Config, taken: &BTreeSet<String>) -> Option<Self> {
    let folder = root.join("crates/furb-window/widgets");
    let first = [root.join("crates/furb-agent/interpreter/kernel.py"), folder.join("kernel.py"), folder.join("window.py"), folder.join("widgets.py")];
    let mut own: Vec<PathBuf> = fs::read_dir(&folder).into_iter().flatten().flatten().map(|one| one.path()).filter(|path| path.extension().is_some_and(|end| end == "py") && !first.contains(path)).collect();
    own.sort_unstable();
    let own = first.into_iter().chain(own).map(|path| ("furb".to_owned(), path));
    let kits = config.windows(taken).filter(|(_, path)| path.exists()).map(|(name, path)| (name.to_owned(), path));
    let texts = own.chain(kits).map(|(name, path)| { let mark = stamp(&path); (name, path, mark) }).collect();
    Some(Self { build: fs::metadata(program).ok()?.modified().ok(), program: fs::canonicalize(program).ok()?, texts })
  }

  /// What stands there, with its texts. Files that are away for a moment, as while a pull or a landing moves them, end no window: it says that it
  /// waits for them, for a minute at most, and what is typed meanwhile stays to be read.
  fn comes(looks: impl Fn() -> Option<Self>, term: &mut Term) -> Result<(Self, Texts)> {
    let late = now() + 60.0;
    loop {
      let stands = looks().ok_or_else(|| Fault("a landing moves this furb, so open it again".to_owned()));
      let found = stands.and_then(|stands| stands.texts().map(|texts| (stands, texts)));
      if found.is_ok() || now() > late || term.read(false, &Bump::new()).is_none() { return found; }
      term.begins(&format!("\x1b[{}H\x1b[0mWaiting up to a minute for the files of furb, which are away\x1b[K", term.size().1))?;
      wait(&mut [PollFd::new(term.ends(), PollFlags::IN)], Some(&Timespec { tv_sec: 0, tv_nsec: 100_000_000 }))?;
    }
  }

  fn texts(&self) -> Result<Texts> {
    let mut all = self.texts.iter().map(|(name, path, _)| Ok::<_, Fault>((name, path, fs::read_to_string(path).map_err(Fault::at(path))?)));
    let mut next = || all.next().map_or(Ok(String::new()), |one| one.map(|(.., text)| text));
    let (kernel, engine) = (next()? + &next()?, next()?);
    let mut kits = vec![("furb".to_owned(), String::new())];
    for one in all {
      let (name, path, text) = one?;
      match kits.first_mut() {
        // Each file of furb begins with its name, so a fault says where it stands.
        Some((furb, code)) if furb == name => code.extend(["\u{c}", &path.file_name().unwrap_or_default().to_string_lossy(), "\n", &text]),
        _ => kits.push((name.clone(), text)),
      }
    }
    Ok(Texts { kernel, engine, kits })
  }
}

/// A sandbox of these texts out of their snapshot, one for all sessions. One that is missing is made, which takes seconds.
fn opens(here: &Here<'_>, interpreter: &Interpreter, texts: &Texts) -> Result<Sandbox> {
  let text = json!([texts.kernel, texts.engine, texts.kits]).to_string();
  let folder = here.shipped.snapshots();
  let path = folder.join(format!("{}.window.{}", files::digest(text.as_bytes()), interpreter.name()));
  let sandbox = block_on(interpreter.open(&Start { memory: None, snapshot: &path, texts: &text, chance: 0 }))?;
  drop(fs::File::open(&path).and_then(|file| file.set_modified(SystemTime::UNIX_EPOCH + Duration::from_secs_f64(now()))));
  tidies(&folder);
  Ok(sandbox)
}

/// What stands there once a kit of this text never ended as it was read.
fn never(here: &Here<'_>, code: &str) -> PathBuf {
  here.shipped.snapshots().join(format!("{}.window.never", files::digest(code.as_bytes())))
}

/// A sandbox that has seen nothing yet. A kit that never ends as it is read lets no snapshot be made: it is found once, by the name that a step gives, and stays off for as long as its text is the same.
fn fresh(here: &Here<'_>, interpreter: &Interpreter, texts: &mut Texts, next: &mut Events) -> Result<Sandbox> {
  loop {
    let (off, kits) = mem::take(&mut texts.kits).into_iter().partition(|(_, code)| never(here, code).exists());
    texts.kits = kits;
    for (name, _) in off {
      next.add(&("note", format!("window.py of {name} computed too long, so it is off until it changes")))?;
    }
    let why = match opens(here, interpreter, texts) {
      Err(why) if texts.kits.len() > 1 => why,
      done => return done,
    };
    let kits = texts.kits.split_off(1);
    let (alone, mut all) = (opens(here, interpreter, texts), Events::default());
    kits.iter().try_for_each(|(name, code)| all.add(&("kit", name, code)))?;
    texts.kits.extend(kits);
    let Err(Stopped::Cut { program, .. }) = block_on(alone?.step(0.0, 0, all.whole())) else { return Err(why) };
    let Some((_, code)) = texts.kits.iter().find(|(name, _)| *name == program) else { return Err(why) };
    files::replace(&never(here, code), b"").map_err(Fault::at("the snapshots"))?;
  }
}

/// Take away the snapshots that no window used for the longest time. One that is open keeps what it holds.
fn tidies(folder: &Path) {
  let mut all: Vec<_> = fs::read_dir(folder).into_iter().flatten().flatten().filter(|one| one.file_name().to_string_lossy().contains(".window.")).map(|one| (Reverse(one.metadata().and_then(|file| file.modified()).ok()), one.path())).collect();
  all.sort_unstable();
  for (_, path) in all.into_iter().skip(SNAPSHOTS) {
    drop(fs::remove_file(path));
  }
}

/// Make the snapshot of what stands here, for a window that goes over to it, and draw one page of it: a widget that never ends would leave him in his shell.
fn readies(here: &Here<'_>, program: &Path, config: &Config, kits: &str) -> Result<()> {
  let Some(stands) = Stands::now(program, &here.shipped.root, config, &serde_json::from_str(kits)?) else { return Ok(()) };
  let mut first = Events::default();
  let mut sandbox = fresh(here, &Interpreter::new(here.interpreter, here.cache)?.with_fuel(FUEL), &mut stands.texts()?, &mut first)?;
  block_on(sandbox.step(now(), 0, first.whole())).map_err(|why| Fault(why.to_string()))
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here<'_>) -> Result<()> {
  // The build before this one started programs that ended, and only this process can take their end. No child of its own stands yet.
  job::reap().map_err(Fault::at("the programs that ended"))?;
  let (config, program) = (Config::read(here.shipped, here.places), furb_protocol::program()?);
  if let Ok(kits) = env::var(READY) {
    return readies(here, &program, &config, &kits);
  }
  let (mut link, mut next) = (Link::default(), Events::default());
  link.holds(here, &mut next, now())?;
  if let Some(name) = here.far {
    gives_back();
    writeln!(io::stderr(), "furb: reaching {name}").map_err(Fault::at("the terminal"))?;
    link.enter(&mut next)?;
  }
  let mut term = Term::enter()?;
  let (size, Found { slot, state: old, others }) = (term.size(), Slot::open(&here.site.session, here.agent.unwrap_or_default())?);
  // One that stays is tried again by his next word there.
  if !slot.mine { let _none = fs::remove_file(here.site.session.join(furb_protocol::ARCHIVED)); }
  let edit = edited(&slot, &mut next)?;
  let page = Stored::new(slot.file("left"), PAGE);
  let left = page.left().or_else(|| Stored::new(env::var_os(UNDER)?.into(), PAGE).left()).unwrap_or_default();
  let (parts, shown) = left.strip_prefix(&sized(size)).and_then(|left| left.split_once('\n')).unwrap_or_default();
  if shown.is_empty() {
    // Where the widgets say it too. To make the first sandbox of a new build takes seconds, and a screen with nothing on it reads as a crash.
    let word = "Loading the session";
    term.begins(&format!("\x1b[2J\x1b[{};{}H\x1b[2m{word}\x1b[0m", (size.1 / 2).max(1), (size.0.saturating_sub(word.len()) / 2).max(1)))?;
  } else {
    term.begins(shown)?;
  }
  // The kits that agents took stand in what the widgets kept, so a window that goes on has them from its start.
  let taken = old.pointer("/taken/names").and_then(|names| BTreeSet::deserialize(names).ok()).unwrap_or_default();
  let (stands, mut texts) = Stands::comes(|| Stands::now(&program, &here.shipped.root, &config, &taken), &mut term)?;
  let told = told(Some(&stands), &config);
  let interpreter = Interpreter::new(here.interpreter, here.cache)?.with_fuel(FUEL);
  let sandbox = fresh(here, &interpreter, &mut texts, &mut next)?;
  let sent = Sent::open(slot.file("sent"))?;
  let id = format!("{:x}{:x}", process::id(), now().to_bits() >> 12);
  let mut window = Window {
    here, interpreter, sandbox, texts, config, page, parts: parts.to_owned(), term, painter: Painter::default(), link, size, id, row: 0, clock: None, watch: 0.0, told,
    next, faults: 0, failed: 0.0, held: None, presses: (0, (0, 0), 0.0), pointer: Pointer::default(), later: None, news: None, redraw: false, picture: 0.0, pace: if env::var_os("SSH_CONNECTION").is_some() { FAR } else { PICTURE }, slot, others, sent,
    goes: Goes::On, wrong: String::new(), taken, programs: BTreeMap::new(), hands: Hands::Free, touched: 0.0, program, stands: Some(stands), newer: Newer::Out,
  };
  let done = window.begin(&to_raw_value(&old)?).and_then(|()| window.keep(f64::INFINITY));
  if done.is_ok() && window.refused().is_none() && let Some(edit) = edit {
    drop(fs::remove_file(edit));
  }
  let done = done.and_then(|()| window.live()).and_then(|()| window.leaves());
  window.keep(f64::INFINITY)?;
  window.link.end();
  let lost = window.refused().map(|why| Fault(format!("what you wrote last is not kept: {why}. It stands here alone:\n{}", serde_json::from_str::<Value>(&window.slot.state.text).ok().as_ref().and_then(|all| all.pointer("/draft/text")?.as_str()).unwrap_or_default())));
  let (goes, slot) = window.left();
  done?;
  lost.map_or(Ok(()), Err)?;
  if matches!(goes, Goes::Over | Goes::Edits(_)) { slot.leave()?; }
  match goes {
    Goes::Over => again(env::args_os().skip(1), &slot.file("left")),
    Goes::To([id, agent]) => again(["--agent", &agent, "--in"].into_iter().chain(id.splitn(2, ' ')).map(Into::into), &slot.file("left")),
    Goes::Edits(path) => edits(&path),
    Goes::On | Goes::Out => Ok(()),
  }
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

/// Let a person write a text in his own editor. It takes the place of this window, and a new one comes behind it.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn edits(path: &Path) -> Result<()> {
  // Its name stands in words of a shell, since people set it with options, as `code --wait`. An interrupt is for the editor alone.
  let runs = r#"trap : INT; eval "${VISUAL:-${EDITOR:-vi}} \"\$1\""; echo $? > "$1.end"; shift; exec "$@""#;
  Err(Fault::at("/bin/sh")(Command::new("/bin/sh").args(["-c", runs, "furb"]).arg(path).arg(furb_protocol::program()?).args(env::args_os().skip(1)).exec()))
}

/// What he saved there, also when the terminal closed over the editor. It gives the file, which goes once a window keeps that text. When the editor
/// failed, it stays in a file that he is told of.
fn edited(slot: &Slot, next: &mut Events) -> Result<Option<PathBuf>> {
  let path = slot.file("edit").with_extension("md");
  let ended = path.with_extension("md.end");
  let end = fs::read_to_string(&ended).unwrap_or_else(|_| "0".to_owned());
  drop(fs::remove_file(ended));
  if !path.exists() {
    return Ok(None);
  }
  if end.trim() == "0" && let Ok(said) = fs::read_to_string(&path) {
    return next.add(&("edited", said.trim_end_matches('\n'))).map(|()| Some(path));
  }
  let kept = files::aside(&path).map_err(Fault::at(&path))?;
  next.add(&("note", format!("your editor {}, so your message is as it was. What you saved there stands in {}", if end.trim() == "0" { "saved no plain text" } else { "ended with a fault" }, kept.display())))?;
  Ok(None)
}

impl Window<'_> {
  /// Give the terminal back and end all that ran beside it. A newer build needs these two.
  fn left(mut self) -> (Goes, Slot) {
    if matches!(self.goes, Goes::Over | Goes::To(_)) {
      self.term.goes_over();
    }
    (self.goes, self.slot)
  }

  /// Let the widgets keep the page as it stands, which the next sandbox shows until it knows the session.
  fn leaves(&mut self) -> Result<()> {
    let mut events = Events::default();
    events.add(&["goes"])?;
    self.step(false, &mut events, &Bump::new())
  }

  /// Give a new sandbox what it needs before its first frame.
  fn begin(&mut self, old: &RawValue) -> Result<()> {
    let folder = self.here.site.folder.strip_prefix(&self.here.places.home).map_or_else(|_| self.here.site.folder.display().to_string(), |rest| format!("~/{}", rest.display()));
    let folder = self.here.far.map_or(folder, str::to_owned);
    // A sandbox counts what it sends from one, so each sandbox needs a name of its own: two events with one key are one event to a session.
    let id = format!("{}.{}", self.id, self.row);
    (self.slot.state.text, self.hands) = (old.get().to_owned(), Hands::Free);
    // A person opens it now, unless a newer build or a new sandbox goes on where he was.
    let (opened, anew, words) = (self.here.agent.unwrap_or_default(), self.row == 0 && !self.slot.mine, self.here.words);
    let session = self.here.site.session.file_name().and_then(OsStr::to_str);
    self.term.ask()?;
    let about = json!({"id": id, "session": session, "far": self.here.far.is_some(), "folder": folder, "offset": offset(), "width": self.size.0, "height": self.size.1, "cell": self.term.cell(), "opened": opened, "anew": anew, "words": words});
    let mut events = mem::take(&mut self.next);
    events.first(&format!("[\"open\",{about},{old},{}]", Value::from(mem::take(&mut self.others))));
    if !self.parts.is_empty() {
      events.first(&format!("[\"left\",{}]", self.parts));
    }
    self.step(false, &mut events, &Bump::new())
  }

  fn live(&mut self) -> Result<()> {
    let (mut bump, mut events, mut typed, mut acting) = (Bump::new(), Events::default(), Events::default(), false);
    while self.goes == Goes::On {
      bump.reset();
      let (arena, now) = (&bump, now());
      self.link.holds(self.here, &mut self.next, now)?;
      if now >= self.watch {
        self.look(now)?;
      }
      self.keep(now)?;
      acting |= self.wait(now, &mut typed, arena)?;
      mem::swap(&mut events, &mut self.next);
      if let Some(said) = self.passed(self::now()) {
        events.add(&said)?;
      }
      // What a session says and what a person does never share a step, since only the second one may speak for him.
      if !events.0.is_empty() || [self.clock, self.news].into_iter().flatten().any(|due| due <= self::now()) {
        self.step(false, &mut events, arena)?;
      }
      if !typed.0.is_empty() && self.hands != Hands::Wait {
        let acts = mem::take(&mut acting);
        if acts {
          self.sent.moves();
        }
        self.step(acts, &mut typed, arena)?;
      }
      self.painter.time = self::now();
      if mem::take(&mut self.redraw) || self.painter.lives() && self.picture <= self.painter.time {
        self.picture = self.painter.time + self.pace;
        self.term.shows(self.painter.again())?;
      }
    }
    Ok(())
  }

  /// Wait for a key, for the session or for the next moment at which something is due. It says whether a person did something.
  fn wait(&mut self, now: f64, typed: &mut Events, arena: &Bump) -> Result<bool> {
    let times = [self.clock, self.news, self.pointer.still, self.link.due(), self.later.as_ref().map(|(_, at)| *at), self.term.due(), (!self.next.0.is_empty()).then_some(now), self.painter.lives().then_some(self.picture), Some(self.slot.state.due), Some(self.sent.file.due)];
    let due = times.into_iter().flatten().fold(self.watch, f64::min);
    let most = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault(why.to_string()))?;
    let mut all = bumpalo::vec![in arena; PollFd::new(self.term.stdin(), if self.hands == Hands::Wait { PollFlags::empty() } else { PollFlags::IN }), PollFd::new(self.term.ends(), PollFlags::IN)];
    all.extend(self.link.waits().into_iter().chain(self.programs.values().map(|(one, _)| one.waits())));
    wait(&mut all, Some(&most))?;
    let [key, told] = [0, 1].map(|at| all.get(at).is_some_and(|one| !one.revents().is_empty()));
    drop(all);
    self.watch = if told { self.watch.min(now + WHOLE) } else { self.watch };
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
      let press = self.hands == Hands::Early && matches!(input.what, "up" | "menu");
      let acts = self.said(input, typed)?;
      acting |= acts;
      if acts && press { self.hands = Hands::Wait }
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
        gone.push((name.clone(), one.ended()));
      }
    }
    for (name, why) in gone {
      self.programs.remove(&name);
      match (name.as_str(), why.as_str()) {
        (READY, "") => (self.newer, self.watch) = (Newer::Ready, 0.0),
        (READY, _) => self.stays(&why)?,
        _ => self.next.add(&("ended", name, why))?,
      }
    }
    self.link.receive(&mut self.next, now)?;
    Ok(acting)
  }

  /// Let the program that stands there now make the snapshot of its texts, which takes seconds, while this window goes on.
  #[expect(clippy::disallowed_methods, reason = "the window waits for it with all else")]
  fn makes(&mut self) -> Result<()> {
    self.newer = Newer::Out;
    let mut command = Command::new(&self.program);
    command.args(env::args_os().skip(1)).env(READY, json!(self.taken).to_string());
    let program = Program::start(command).map_err(Fault::at(&self.program))?;
    self.programs.insert(READY.to_owned(), (program, false));
    Ok(())
  }

  fn stays(&mut self, why: &str) -> Result<()> {
    self.next.add(&("note", format!("what is newer does not run, so this window stays as it is: {why}")))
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
      "key" | "type" | "paste" | "release" | "focused" | "paper" => {}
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
    if new {
      self.redraw = true;
      self.later = (!name.is_empty() && !caret).then(|| (json!(["rest", name]), now() + REST));
    }
    let left = !self.pointer.rests.is_empty() && self.pointer.rests != name;
    Ok(left.then(|| { self.pointer.rests.clear(); json!(["rest", ""]) }))
  }

  /// What time alone brings: the pointer rests on something, or a drag at an edge pulls the feed on.
  fn passed(&mut self, now: f64) -> Option<Value> {
    let (said, at) = self.later.take_if(|(_, at)| *at <= now)?;
    if said.get(0) == Some(&json!("pull")) {
      self.later = Some((said.clone(), at.max(now - PULL) + PULL));
    } else {
      said.get(1).and_then(Value::as_str).unwrap_or_default().clone_into(&mut self.pointer.rests);
    }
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

  /// What changed in a kit alone shows here at once. The window that goes over some seconds later has it from its start.
  fn lives(&mut self) -> Result<()> {
    let Some(Ok(mut new)) = self.stands.as_ref().map(Stands::texts) else { return Ok(()) };
    if (&new.kernel, &new.engine, new.kits.first()) != (&self.texts.kernel, &self.texts.engine, self.texts.kits.first()) {
      return Ok(());
    }
    new.kits.retain(|(_, code)| !never(self.here, code).exists());
    for (name, _) in self.texts.kits.iter().filter(|(name, _)| new.kits.iter().all(|(one, _)| one != name)) {
      self.next.add(&("kit", name, ""))?;
    }
    for (name, code) in new.kits.iter().filter(|one| !self.texts.kits.contains(one)) {
      self.next.add(&("kit", name, code))?;
    }
    self.texts = new;
    Ok(())
  }

  /// Whether a newer build would cut something now: a program that is busy, or what he is at and no restart brings back, such as a menu, a question
  /// of the window, a paste that is under way or a text that he marked. He can also have left that, so it holds nothing for ever. What the disk refuses stands here alone.
  /// With its own folder gone the rest holds it no more, since each program that it starts from there fails.
  fn cuts(&self, now: f64) -> bool {
    self.refused().is_some() || self.here.shipped.root.is_dir() && (self.programs.values().any(|(_, busy)| *busy) || self.held.is_some() || self.term.due().is_some() || (self.hands == Hands::Full || self.painter.marked()) && now - self.touched < LEFT)
  }

  /// Whether something newer stands where this window came from: its program, the folder that holds it, a text or a setting. It goes over once that
  /// stood for a moment and is ready, and once nothing here would be cut.
  fn look(&mut self, now: f64) -> Result<()> {
    self.watch = now + WATCH;
    self.sized()?;
    if self.config.stale() {
      self.config = self.config.again();
      (self.told, self.watch) = (told(self.stands.as_ref(), &self.config), now + 10.0 * WHOLE);
    }
    let stands = Stands::now(&self.program, &self.here.shipped.root, &self.config, &self.taken);
    if stands.is_some() && stands != self.stands {
      (self.stands, self.newer, self.watch) = (stands, Newer::Stands, now + 10.0 * WHOLE);
      self.programs.remove(READY);
      return self.lives();
    }
    match self.newer {
      Newer::Stands => if let Err(why) = self.makes() { self.stays(&why.to_string())? },
      Newer::Ready if self.cuts(now) => self.next.add(&["newer"])?,
      Newer::Ready if stands.is_some() => self.goes = Goes::Over,
      Newer::Out | Newer::Ready => {}
    }
    Ok(())
  }

  /// Begin again in a new sandbox, which reads the session anew. What the widgets kept goes over.
  fn again(&mut self, why: &str) -> Result<()> {
    self.keep(f64::INFINITY)?;
    self.next.0.clear();
    let old = RawValue::from_string(mem::take(&mut self.slot.state.text))?;
    self.sandbox = fresh(self.here, &self.interpreter, &mut self.texts, &mut self.next)?;
    self.programs.retain(|name, _| name == READY);
    self.link.end();
    self.next.add(&("note", why))?;
    self.begin(&old)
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
    let (guilty, why) = match why {
      Stopped::Cut { program, why } => (program, why),
      Stopped::Raised(why) => (String::new(), why),
    };
    // Without its own widgets a window shows nothing, so they stay.
    if let Some(at) = self.texts.kits.iter().skip(1).position(|(name, _)| *name == guilty) {
      self.faults = 0;
      self.texts.kits.remove(at + 1);
      return self.again(&format!("window.py of {guilty} computed too long, so it is off until something here changes: {why}"));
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
      "hands" => self.hands = match tree(one)?.text() { "wait" => Hands::Wait, "early" => Hands::Early, "full" => Hands::Full, _ => Hands::Free },
      "open" if acting => self.opens(tree(one)?.text())?,
      kind @ ("session" | "anew" | "editor") if (kind != "session" || self.here.far.is_none()) && (acting || kind == "session" && self.sent.takes(false, &json!({"key": kind, "say": tree(one)?.text()}), now())) => self.goes_to(kind, [tree(one)?.text(), tree(more.get())?.text()])?,
      "anew" => return Err(Fault("only a key or a press of yours begins this window anew".to_owned())),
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

  /// Something else takes this terminal, unless the disk refuses what he wrote last, since that stands here alone.
  fn goes_to(&mut self, kind: &str, to: [&str; 2]) -> Result<()> {
    if let Some(why) = self.refused() {
      return self.next.add(&("note", format!("this window stays, or what you wrote last would be lost: {why}")));
    }
    self.goes = match kind {
      "anew" => Goes::Over,
      "editor" => {
        let path = self.slot.file("edit").with_extension("md");
        files::replace(&path, to[0].as_bytes()).map_err(Fault::at(&path))?;
        Goes::Edits(path)
      }
      _ => Goes::To(to.map(str::to_owned)),
    };
    Ok(())
  }

  /// Opens what a person pressed. A link goes to the program that `BROWSER` names, since a terminal that he uses from elsewhere names one there that
  /// opens it where he sits. When that one fails, and for a file, it is the program with which this machine opens things.
  #[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
  fn opens(&mut self, what: &str) -> Result<()> {
    let web = what.starts_with("https://") || what.starts_with("http://");
    if !web && let Some(far) = self.here.far {
      return self.next.add(&("note", format!("{what} stands on {far}, and this machine opens only its own files")));
    }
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
    if self.page.due.is_finite() && now >= self.page.due {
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
