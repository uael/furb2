//! window: what a person sees when he types `furb`. Its widgets are Python in a sandbox of their own, and this holds what they cannot reach:
//! the terminal, the socket of the session, the clock and the disk. It blocks on one `poll`, since it serves one person.
mod counts;
mod draw;
mod link;
mod program;
mod sent;
mod slot;

use crate::{Fault, Here, Result, tree::Tree};
use bumpalo::Bump;
use furb_config::{Config, Mark, stamp};
use furb_agent::{Interpreter, Sandbox, Start, Stopped};
use furb_machine::{files, job, now};
use futures_executor::block_on;
use draw::{Painter, still};
use crate::face::{Act, Face, HANDED, Input, Room};
use link::Link;
use program::{Program, wait};
use sent::Sent;
use slot::{Left, Slot};
use notify::{Event, PathOp, RecommendedWatcher, Watcher as _, recommended_watcher};
use rustix::event::{PollFd, PollFlags, Timespec};
use serde::{Deserialize as _, Serialize};
use serde_json::{Value, json, value::RawValue};
use std::{cmp::Reverse, collections::{BTreeMap, BTreeSet}, env, ffi::{OsStr, OsString}, fs, io::{Read as _, Write as _}, iter, mem, os::unix::{net::UnixStream, process::CommandExt as _}, path::{Path, PathBuf}, process::{self, Command}, time::{Duration, SystemTime}};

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
/// After so many faults of its sandbox in a row, a window ends and says why.
const FAULTS: u32 = 3;
/// A fault that comes this many seconds after another one is of the same row.
const CALM: f64 = 30.0;
/// After so many seconds with no key and no move of the pointer he is taken to have left what he was at.
const LEFT: f64 = 300.0;
/// Names to a newer build the kits that agents took. It then makes the snapshot of its texts and opens no window.
const READY: &str = "FURB_READY";

/// What the sandbox of a window is made of, each text by its name: its kernel, its engine and furb, which are [`OWN`], and then each kit. A later one stands over
/// those before it.
type Texts = Vec<(String, String)>;
const OWN: usize = 3;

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
    self.0.push(b',');
    Ok(serde_json::to_writer(&mut self.0, event)?)
  }

  /// Put one before all others.
  fn first(&mut self, event: &str) {
    self.0.splice(..0, iter::once(b',').chain(event.bytes()));
  }

  fn whole(&mut self) -> &[u8] {
    // The comma before the first one keeps the place of the bracket.
    if let Some(first) = self.0.first_mut() { *first = b'['; } else { self.0.push(b'['); }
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
  /// The number of the thing on which it rests, as the widgets heard it, or 0. They hear too when it leaves, whatever a press or a drag did meanwhile.
  rests: u32,
  /// It stood still since the feed moved under it, and stands on nothing until this moment.
  still: Option<f64>,
}

struct Window<'a> {
  here: &'a Here<'a>,
  interpreter: Interpreter,
  sandbox: Sandbox,
  texts: Texts,
  config: Config,
  face: Box<dyn Face>,
  painter: Painter,
  link: Link,
  room: Room,
  row: i64,
  clock: Option<f64>,
  watch: f64,
  told: notify::Result<RecommendedWatcher>,
  /// What wakes this window beside its face, its session and its programs: it reads the first one, and who has news for it writes into the second.
  wakes: (UnixStream, UnixStream),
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
  /// The pointer changed what a frame shows, and no widget has to run for it.
  redraw: bool,
  /// When what moves by itself, such as a light over a word, is drawn next.
  picture: f64,
  /// The seconds between two pictures of what moves: a way through ssh gets fewer of them, since a minute of them costs more than the session.
  pace: f64,
  slot: Slot,
  /// What the widgets keep, in JSON, which goes to the disk with the lines of `sent`.
  kept: String,
  /// The page as they gave it last, in JSON.
  tree: String,
  /// The page as the next window has it at once: in its parts, by which its widgets draw it until the session has told them the page anew, and that `tree`
  /// beside them, which stands on the screen until they give one.
  left: Left,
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
  stands: Option<Stands>,
  newer: Newer,
}

/// Hears of the folders in which its texts and the settings stand, for as long as this value lives. It then writes into `wakes`. Where the
/// system has no more of it to give, the looks by the clock stay. On Linux a file that is only read is told too, and the window reads them itself.
/// Who begins this anew looks once more soon after, since what was written before it hears a folder is not told.
fn told(stands: Option<&Stands>, config: &Config, wakes: &UnixStream) -> notify::Result<RecommendedWatcher> {
  let mut wakes = wakes.try_clone()?;
  // One that is full wakes it already.
  let mut told = recommended_watcher(move |said: notify::Result<Event>| if said.is_ok_and(|it| !it.kind.is_access()) { let _full = wakes.write(&[1]); })?;
  let paths = stands.iter().flat_map(|one| &one.texts).map(|(_, path, _)| &**path).chain(config.stands_on());
  let folders = paths.filter_map(|path| if path.is_dir() { Some(path) } else { path.parent().filter(|it| it.is_dir()) });
  drop(told.update_paths(folders.map(PathOp::watch_non_recursive).collect()));
  Ok(told)
}

impl Stands {
  /// What stands there now, or nothing while a landing moves the link.
  fn now(program: &Path, root: &Path, config: &Config, taken: &BTreeSet<String>) -> Option<Self> {
    let folder = root.join("crates/furb-client/widgets");
    let first = [root.join("crates/furb-agent/interpreter/kernel.py"), folder.join("kernel.py"), folder.join("window.py"), folder.join("widgets.py")];
    let mut own: Vec<PathBuf> = fs::read_dir(&folder).into_iter().flatten().flatten().map(|one| one.path()).filter(|path| path.extension().is_some_and(|end| end == "py") && !first.contains(path)).collect();
    own.sort_unstable();
    let own = ["kernel", "kernel", "engine"].into_iter().chain(iter::repeat("furb")).map(str::to_owned).zip(first.into_iter().chain(own));
    let kits = config.windows(taken).filter(|(_, path)| path.exists()).map(|(name, path)| (name.to_owned(), path));
    let texts = own.chain(kits).map(|(name, path)| { let mark = stamp(&path); (name, path, mark) }).collect();
    Some(Self { build: fs::metadata(program).ok()?.modified().ok(), program: fs::canonicalize(program).ok()?, texts })
  }

  /// What stands there, with its texts. Files that are away for a moment, as while a pull or a landing moves them, end no window: it says that it
  /// waits for them, for a minute at most, and what is typed meanwhile stays to be read.
  fn comes(looks: impl Fn() -> Option<Self>, face: &mut dyn Face) -> Result<(Self, Texts)> {
    let late = now() + 60.0;
    loop {
      let stands = looks().ok_or_else(|| Fault("a landing moves this furb, so open it again".to_owned()));
      let found = stands.and_then(|stands| stands.texts().map(|texts| (stands, texts)));
      if found.is_ok() || now() > late || face.read(false, &Bump::new()).is_none() { return found; }
      face.does(Act::Waits("Waiting up to a minute for the files of furb, which are away".to_owned()))?;
      wait(&mut face.waits().map(|end| PollFd::from_borrowed_fd(end, PollFlags::empty())), Some(&Timespec { tv_sec: 0, tv_nsec: 100_000_000 }))?;
    }
  }

  /// Files of one name, which stand beside each other, are one text.
  fn texts(&self) -> Result<Texts> {
    let mut all = Texts::new();
    for (name, path, _) in &self.texts {
      let mut text = fs::read_to_string(path).map_err(Fault::at(path))?;
      // Each file of furb begins with its name, so a fault says where it stands.
      if name == "furb" { text = format!("\u{c}{}\n{text}", path.file_name().unwrap_or_default().display()); }
      match all.last_mut() {
        Some((last, whole)) if last == name => whole.push_str(&text),
        _ => all.push((name.clone(), text)),
      }
    }
    Ok(all)
  }
}

/// A sandbox of these texts out of their snapshot, one for all sessions. One that is missing is made, which takes seconds.
fn opens(here: &Here<'_>, interpreter: &Interpreter, texts: &Texts) -> Result<Sandbox> {
  let [(_, kernel), (_, engine), kits @ ..] = &**texts else { return Err(Fault("furb has no widgets here".to_owned())) };
  let text = json!([kernel, engine, kits]).to_string();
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
    let off: Texts = texts.extract_if(OWN.., |(_, code)| never(here, code).exists()).collect();
    for (name, _) in off {
      next.add(&("note", format!("window.py of {name} computed too long, so it is off until it changes")))?;
    }
    let why = match opens(here, interpreter, texts) {
      Err(why) if texts.len() > OWN => why,
      done => return done,
    };
    let kits = texts.split_off(OWN);
    let (alone, mut all) = (opens(here, interpreter, texts), Events::default());
    kits.iter().try_for_each(|(name, code)| all.add(&("kit", name, code)))?;
    texts.extend(kits);
    let Err(Stopped::Cut { program, .. }) = block_on(alone?.step(0.0, 0, all.whole())) else { return Err(why) };
    let Some((_, code)) = texts.iter().skip(OWN).find(|(name, _)| *name == program) else { return Err(why) };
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
fn readies(here: &Here<'_>, config: &Config, kits: &str) -> Result<()> {
  let Some(stands) = Stands::now(&(here.runs)(), &here.shipped.root, config, &serde_json::from_str(kits)?) else { return Ok(()) };
  let mut first = Events::default();
  let mut sandbox = fresh(here, &Interpreter::new(here.interpreter, here.cache)?.with_fuel(FUEL), &mut stands.texts()?, &mut first)?;
  block_on(sandbox.step(now(), 0, first.whole())).map_err(|why| Fault(why.to_string()))
}

/// Open the window of a folder, until the person closes it.
pub(crate) fn open(here: &Here<'_>) -> Result<()> {
  // The build before this one started programs that ended, and only this process can take their end. No child of its own stands yet.
  job::reap().map_err(Fault::at("the programs that ended"))?;
  let config = Config::read(here.shipped, here.places);
  if let Ok(kits) = env::var(READY) {
    return readies(here, &config, &kits);
  }
  let (mut link, mut next) = (Link::default(), Events::default());
  link.holds(here, &mut next, now())?;
  if here.far.is_some() { link.enter(&mut next)?; }
  let mut face = (here.face)()?;
  // One that only looks at the session of a person keeps its own state elsewhere, so none of his windows meets it.
  let slots = env::var_os("FURB_SLOTS").map_or_else(|| here.site.session.clone(), PathBuf::from);
  let (room, (slot, (old, lines, own), others)) = (face.room(), Slot::open(&slots, here.agent.unwrap_or_default())?);
  // One that stays is tried again by his next word there.
  if !slot.mine { let _none = fs::remove_file(here.site.session.join(furb_protocol::ARCHIVED)); }
  let edit = edited(&slot, &mut next)?;
  let handed = env::var_os(HANDED).filter(|_| own == Left::default()).and_then(|path| slot::kept(Path::new(&path)).ok());
  let (arena, mut painter) = (Bump::new(), Painter::default());
  // One that this build cannot read or draw is as none.
  let left = Some(handed.map_or(own, |all| all.2)).filter(|(parts, ..)| Tree::of(parts, &arena).is_ok()).unwrap_or_default();
  painter.dress(Tree::of(&left.0, &arena).unwrap_or_default().get("theme"));
  painter.empty = left.2;
  if let Ok(page) = Tree::of(&left.1, &arena).and_then(|tree| painter.frame(tree, (room, &mut |text, marks, tell| face.measure(text, marks, tell)), &arena)) {
    face.shows(&page)?;
  } else {
    // Where the widgets say it too. To make the first sandbox of a new build takes seconds, and a screen with nothing on it reads as a crash.
    face.does(Act::Waits("Loading the session".to_owned()))?;
  }
  // The kits that agents took stand in what the widgets kept, so a window that goes on has them from its start.
  let taken = old.pointer("/taken/names").and_then(|names| BTreeSet::deserialize(names).ok()).unwrap_or_default();
  let (stands, mut texts) = Stands::comes(|| Stands::now(&(here.runs)(), &here.shipped.root, &config, &taken), &mut *face)?;
  let wakes = UnixStream::pair().and_then(|pair| pair.0.set_nonblocking(true).and_then(|()| pair.1.set_nonblocking(true)).map(|()| pair)).map_err(Fault::at("the window"))?;
  let told = told(Some(&stands), &config, &wakes.1);
  let interpreter = Interpreter::new(here.interpreter, here.cache)?.with_fuel(FUEL);
  let sandbox = fresh(here, &interpreter, &mut texts, &mut next)?;
  let mut window = Window {
    here, interpreter, sandbox, texts, config, tree: String::new(), left, face, painter: Painter::default(), link, room, row: 0, clock: None, watch: 0.0, told, wakes,
    next, faults: 0, failed: 0.0, held: None, presses: (0, (0, 0), 0.0), pointer: Pointer::default(), later: None, redraw: false, picture: 0.0, pace: if env::var_os("SSH_CONNECTION").is_some() { FAR } else { PICTURE }, slot, kept: old.to_string(), sent: Sent { lines, promise: None },
    goes: Goes::On, wrong: String::new(), taken, programs: BTreeMap::new(), hands: Hands::Free, touched: 0.0, stands: Some(stands), newer: Newer::Out,
  };
  window.painter.empty = window.left.2;
  let done = window.begin(others).and_then(|()| window.keep(f64::INFINITY));
  if done.is_ok() && window.slot.refused.is_none() && let Some(edit) = edit {
    drop(fs::remove_file(edit));
  }
  let done = done.and_then(|()| window.live());
  window.keep(f64::INFINITY)?;
  window.link.end();
  let lost = window.slot.refused.as_ref().map(|why| Fault(format!("what you wrote last is not kept: {why}. It stands here alone:\n{}", serde_json::from_str::<Value>(&window.kept).ok().as_ref().and_then(|all| all.pointer("/draft/text")?.as_str()).unwrap_or_default())));
  let Window { goes, slot, mut face, programs, .. } = window;
  if matches!(goes, Goes::Over | Goes::To(_)) { face.does(Act::Over)?; }
  // It gives the terminal back, which a newer build needs.
  drop((face, programs));
  done?;
  lost.map_or(Ok(()), Err)?;
  if matches!(goes, Goes::Over | Goes::Edits(_)) { slot.leave()?; }
  match goes {
    Goes::Over => again(here.program, env::args_os().skip(1), &slot.path),
    Goes::To([id, agent]) => again(here.program, ["--agent", &agent, "--in"].into_iter().chain(id.splitn(2, ' ')).map(Into::into), &slot.path),
    Goes::Edits(path) => again(Path::new("/bin/sh"), ["-c", EDITS, "furb"].map(OsString::from).into_iter().chain([path.into(), here.program.into()]).chain(env::args_os().skip(1)), &slot.path),
    Goes::On | Goes::Out => Ok(()),
  }
}

/// Go on with these words as the build that stands there now. The state of the widgets stands on the disk, so the draft goes over.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn again(program: &Path, words: impl IntoIterator<Item = OsString>, left: &Path) -> Result<()> {
  Err(Fault::at(program)(Command::new(program).args(words).env(HANDED, left).exec()))
}

/// Lets a person write a text in his own editor, and begins a window behind it. Its name stands in words of a shell, since people set it with
/// options, as `code --wait`. An interrupt is for the editor alone. The window hears how it ended.
const EDITS: &str = r#"trap : INT; eval "${VISUAL:-${EDITOR:-vi}} \"\$1\""; export FURB_EDITED=$?; shift; exec "$@""#;

/// Opens a thing by the program with which this machine does so. An address goes to the one that `BROWSER` names first, since a terminal that he uses
/// from elsewhere names one there that opens it where he sits. What it starts can write for as long as it lives.
const OPENS: &str = r#"exec </dev/null >/dev/null 2>&1; case $1 in http*) [ "$BROWSER" ] && "$BROWSER" "$1" && exit;; esac; exec "$0" "$1""#;

/// What he saved there, also when the terminal closed over the editor. It gives the file, which goes once a window keeps that text. When the editor
/// failed, it stays in a file that he is told of.
fn edited(slot: &Slot, next: &mut Events) -> Result<Option<PathBuf>> {
  let path = slot.edit();
  let failed = env::var("FURB_EDITED").is_ok_and(|end| end != "0");
  if !path.exists() {
    return Ok(None);
  }
  if !failed && let Ok(said) = fs::read_to_string(&path) {
    return next.add(&("edited", said.trim_end_matches('\n'))).map(|()| Some(path));
  }
  let kept = files::aside(&path).map_err(Fault::at(&path))?;
  next.add(&("note", format!("your editor {}, so your message is as it was. What you saved there stands in {}", if failed { "ended with a fault" } else { "saved no plain text" }, kept.display())))?;
  Ok(None)
}

impl Window<'_> {
  /// Give a new sandbox what it needs before its first frame. `others` is what closed windows kept, which the widgets see once.
  fn begin(&mut self, others: Vec<Value>) -> Result<()> {
    let folder = self.here.far.map_or_else(|| self.here.places.short(&self.here.site.folder), str::to_owned);
    // A sandbox counts what it sends from one, so each sandbox needs a name of its own: two events with one key are one event to a session.
    let id = format!("{:x}{:x}.{}", process::id(), now().to_bits() >> 12, self.row);
    self.hands = Hands::Free;
    // A person opens it now, unless a newer build or a new sandbox goes on where he was.
    let (opened, anew, words) = (self.here.agent.unwrap_or_default(), self.row == 0 && !self.slot.mine, self.here.words);
    let session = self.here.site.session.file_name().and_then(OsStr::to_str);
    self.face.does(Act::Asks)?;
    #[expect(clippy::disallowed_methods, reason = "it ends at once, and no session waits for this process")]
    let zone = Command::new("date").arg("+%z").output().map_or_default(|done| String::from_utf8_lossy(&done.stdout).trim().to_owned());
    let about = json!({"id": id, "session": session, "far": self.here.far.is_some(), "folder": folder, "zone": zone, "width": self.room.wide / self.room.column, "height": self.room.high, "cell": self.room.cell, "opened": opened, "anew": anew, "words": words});
    let mut events = mem::take(&mut self.next);
    events.first(&format!("[\"open\",{about},{},{}]", self.kept, Value::from(others)));
    if let (parts, ..) = &self.left && !parts.is_empty() {
      events.first(&format!("[\"left\",{parts}]"));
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
      if !events.0.is_empty() || [self.clock, self.painter.tells].into_iter().flatten().any(|due| due <= self::now()) {
        self.step(false, &mut events, arena)?;
      }
      if !typed.0.is_empty() && self.hands != Hands::Wait {
        let acts = mem::take(&mut acting);
        if acts {
          self.sent.promise = None;
        }
        self.step(acts, &mut typed, arena)?;
      }
      self.painter.time = self::now();
      if mem::take(&mut self.redraw) || self.painter.lives() && self.picture <= self.painter.time {
        self.picture = self.painter.time + self.pace;
        self.face.shows(&self.painter.again())?;
      }
    }
    // The widgets keep the page as it stands, which the next sandbox shows until it knows the session.
    events.add(&["goes"])?;
    self.step(false, &mut events, &bump)
  }

  /// Wait for a key, for the session or for the next moment at which something is due. It says whether a person did something.
  fn wait(&mut self, now: f64, typed: &mut Events, arena: &Bump) -> Result<bool> {
    let times = [self.clock, self.painter.tells, self.pointer.still, self.link.due(), self.later.as_ref().map(|(_, at)| *at), self.face.due(), (!self.next.0.is_empty()).then_some(now), self.painter.lives().then_some(self.picture), Some(self.slot.due)];
    let due = times.into_iter().flatten().fold(self.watch, f64::min);
    let most = Timespec::try_from(Duration::from_secs_f64((due - now).clamp(0.0, 1.0))).map_err(|why| Fault(why.to_string()))?;
    let [keys, ends] = self.face.waits();
    let hears = if self.hands == Hands::Wait { PollFlags::empty() } else { PollFlags::IN };
    let mut all = bumpalo::vec![in arena; PollFd::from_borrowed_fd(keys, hears), PollFd::from_borrowed_fd(ends, PollFlags::IN), PollFd::new(&self.wakes.0, PollFlags::IN)];
    all.extend(self.link.waits().into_iter().chain(self.programs.values().map(|(one, _)| one.waits())));
    wait(&mut all, Some(&most))?;
    let key = all.first().is_some_and(|one| !one.revents().is_empty());
    drop(all);
    if self.wakes.0.read(&mut [0; 64]).is_ok() {
      self.watch = self.watch.min(now + WHOLE);
    }
    let inputs = self.face.read(key, arena);
    if inputs.is_none() {
      self.goes = Goes::Out;
    }
    let mut acting = false;
    for input in inputs.into_iter().flatten() {
      self.touched = now;
      // A terminal that does not tell when it turns light or dark is asked each time that a person comes back to it.
      if input.what == "turned" || input.what == "focused" && !input.text.is_empty() {
        self.face.does(Act::Asks)?;
      }
      let press = self.hands == Hands::Early && matches!(input.what, "up" | "menu");
      let acts = self.said(input, typed)?;
      acting |= acts;
      if acts && press { self.hands = Hands::Wait }
    }
    if let Some(said) = self.moved()? {
      typed.add(&said)?;
    }
    // One whose words cannot be passed on ends too.
    let gone: Vec<_> = self.programs.extract_if(.., |name, (one, busy)| one.receive(|line| {
      let Some(said) = line.and_then(|line| serde_json::from_str::<Value>(line.get()).ok()) else { return Ok(()) };
      *busy = said.get("busy").and_then(Value::as_bool).unwrap_or(*busy);
      self.next.add(&("said", name, said))
    }).unwrap_or(true)).collect();
    for (name, (mut one, _)) in gone {
      match (&*name, &*one.ended()) {
        (READY, "") => (self.newer, self.watch) = (Newer::Ready, 0.0),
        (READY, why) => self.stays(why)?,
        (_, why) => self.next.add(&("ended", name.as_str(), why))?,
      }
    }
    self.link.receive(&mut self.next, now)?;
    Ok(acting)
  }

  /// Let the program that stands there now make the snapshot of its texts, which takes seconds, while this window goes on.
  #[expect(clippy::disallowed_methods, reason = "the window waits for it with all else")]
  fn makes(&mut self) -> Result<()> {
    self.newer = Newer::Out;
    let mut command = Command::new(self.here.program);
    command.args(env::args_os().skip(1)).env(READY, json!(self.taken).to_string());
    let program = Program::start(command).map_err(Fault::at(self.here.program))?;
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
          typed.add(&(if text == "enter" { "click" } else { "menu" }, self.painter.named(self.painter.at(x, y)), x / self.room.column, y))?;
          return Ok(true);
        }
        // The hand is at the keys, so nothing stays lit under a pointer that rests where it was left.
        _ => self.pointer.at = None,
      }
      if by && text == "esc" {
        return Ok(false);
      }
    }
    match what {
      "turned" => return Ok(false),
      "draws" | "resized" => return self.sized().map(|()| false),
      "key" | "type" | "paste" | "release" | "releases" | "focused" | "paper" => {}
      _ => return self.moused(what, (at.0, at.1 / self.room.row), typed),
    }
    typed.add(&(what, text)).map(|()| acts)
  }

  /// A press that goes nowhere is a click on what it met, also when a hand slips by one cell. One that moves marks a text, and its end
  /// gives that text. The text that a person types is the exception: there a press sets the caret, and its widgets mark what a drag went over.
  fn moused(&mut self, what: &str, (x, y): (usize, usize), typed: &mut Events) -> Result<bool> {
    if what != "wheelup" && what != "wheeldown" {
      self.pointer.still = None;
    }
    self.pointer.at = Some((x, y));
    let name = self.painter.named(self.painter.at(x, y)).to_owned();
    let caret = name.strip_prefix("caret ").and_then(|at| at.parse::<usize>().ok());
    let held = if what == "up" { self.held.take() } else { self.held.clone() };
    let slips = self.presses.1.0 == y && self.presses.1.1.abs_diff(x) < 2 * self.room.column;
    match (what, held.as_deref()) {
      ("down", _) => {
        let (many, place, at) = self.presses;
        let many = if place.0 == y && place.1.abs_diff(x) < self.room.column && now() - at < TWICE { many % 3 + 1 } else { 1 };
        self.presses = (many, (y, x), now());
        self.painter.mark(None);
        if many > 1 && still(&name) {
          self.painter.take(y, x, many == 3);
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
      ("drag" | "up", Some("bar")) if let Some((at, of)) = self.painter.along(y) => typed.add(&("bar", at, of))?,
      ("drag", Some(_)) if !slips || self.painter.marked() => {
        if !self.painter.marked() {
          self.painter.mark(Some(self.presses.1));
        }
        let pull = self.painter.drag(y, x);
        self.later = (pull != 0).then(|| (json!(["pull", pull]), self.later.as_ref().map_or_else(now, |(_, at)| at.min(now() + PULL))));
        self.redraw = true;
      }
      ("up", Some(from)) if !from.starts_with("caret ") => {
        let rows = self.painter.picked();
        (self.later, self.redraw) = (None, true);
        if rows.iter().all(|(row, ..)| row.is_empty()) {
          self.painter.mark(None);
          return if slips { typed.add(&("click", from, x / self.room.column, y)).map(|()| true) } else { Ok(false) };
        }
        typed.add(&("marked", rows))?;
      }
      ("menu", _) => return typed.add(&("menu", name, x / self.room.column, y)).map(|()| true),
      ("wheelup" | "wheeldown", _) => typed.add(&("wheel", what, name))?,
      _ => {}
    }
    Ok(false)
  }

  /// What follows from where the pointer is now: how it looks, what it stands on, and what the widgets hear of it.
  fn moved(&mut self) -> Result<Option<Value>> {
    self.pointer.still.take_if(|until| *until <= now());
    let over = self.pointer.at.filter(|_| self.held.is_none() && self.pointer.still.is_none()).map_or(0, |(x, y)| self.painter.at(x, y));
    let new = mem::replace(&mut self.painter.over, over) != over;
    let name = self.painter.named(self.painter.over);
    let caret = name.starts_with("caret ");
    let cursor = if caret { "text" } else if still(name) { "default" } else { "pointer" };
    if self.held.is_none() && cursor != self.pointer.cursor {
      self.pointer.cursor = cursor;
      self.face.does(Act::Pointer(cursor.to_owned()))?;
    }
    if new {
      self.redraw = true;
      self.later = (!name.is_empty() && !caret).then(|| (json!(["rest", name]), now() + REST));
    }
    let left = self.pointer.rests != 0 && self.pointer.rests != self.painter.over;
    Ok(left.then(|| { self.pointer.rests = 0; json!(["rest", ""]) }))
  }

  /// What time alone brings: the pointer rests on something, or a drag at an edge pulls the feed on.
  fn passed(&mut self, now: f64) -> Option<Value> {
    let (said, at) = self.later.take_if(|(_, at)| *at <= now)?;
    if said.get(0) == Some(&json!("pull")) {
      self.later = Some((said.clone(), at.max(now - PULL) + PULL));
    } else {
      self.pointer.rests = self.painter.over;
    }
    Some(said)
  }

  /// Take the size of the terminal, which most of them tell at once when it changes.
  fn sized(&mut self) -> Result<()> {
    let room = self.face.room();
    let had = mem::replace(&mut self.room, room);
    if (Room { cell: room.cell, ..had }) != room { self.next.add(&("size", room.wide / room.column, room.high))?; }
    // Told after the first frames, when it draws images, and that moves nothing.
    if had.cell != room.cell { self.next.add(&("cell", room.cell))?; }
    Ok(())
  }

  /// What changed in a kit alone shows here at once. The window that goes over some seconds later has it from its start.
  fn lives(&mut self) -> Result<()> {
    let Some(Ok(mut new)) = self.stands.as_ref().map(Stands::texts) else { return Ok(()) };
    if new.iter().take(OWN).ne(self.texts.iter().take(OWN)) {
      return Ok(());
    }
    new.retain(|(_, code)| !never(self.here, code).exists());
    for (name, _) in self.texts.iter().filter(|(name, _)| new.iter().all(|(one, _)| one != name)) {
      self.next.add(&("kit", name, ""))?;
    }
    for (name, code) in new.iter().filter(|one| !self.texts.contains(one)) {
      self.next.add(&("kit", name, code))?;
    }
    self.texts = new;
    Ok(())
  }

  /// Whether a newer build would cut something now: a program that is busy, or what he is at and no restart brings back, such as a menu, a question
  /// of the window, a paste that is under way or a text that he marked. He can also have left that, so it holds nothing for ever. What the disk refuses stands here alone.
  /// With its own folder gone the rest holds it no more, since each program that it starts from there fails.
  fn cuts(&self, now: f64) -> bool {
    self.slot.refused.is_some() || self.here.shipped.root.is_dir() && (self.programs.values().any(|(_, busy)| *busy) || self.held.is_some() || self.face.due().is_some() || (self.hands == Hands::Full || self.painter.marked()) && now - self.touched < LEFT)
  }

  /// Whether something newer stands where this window came from: its program, the folder that holds it, a text or a setting. It goes over once that
  /// stood for a moment and is ready, and once nothing here would be cut.
  fn look(&mut self, now: f64) -> Result<()> {
    self.watch = now + WATCH;
    self.sized()?;
    if self.config.stale() {
      self.config = self.config.again();
      (self.told, self.watch) = (told(self.stands.as_ref(), &self.config, &self.wakes.1), now + 10.0 * WHOLE);
    }
    let stands = Stands::now(&(self.here.runs)(), &self.here.shipped.root, &self.config, &self.taken);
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
    self.sandbox = fresh(self.here, &self.interpreter, &mut self.texts, &mut self.next)?;
    self.programs.retain(|name, _| name == READY);
    self.link.end();
    self.next.add(&("note", why))?;
    self.begin(Vec::new())
  }

  /// Give the events of one moment to the widgets, do what they ask, and show what they give.
  fn step(&mut self, acting: bool, events: &mut Events, arena: &Bump) -> Result<()> {
    self.row += 1;
    if let Some(news) = self.painter.news() {
      events.first(news);
    }
    let done = block_on(self.sandbox.step(now(), self.row, events.whole()));
    events.0.clear();
    let said = done.and_then(|()| self.sandbox.said()).map(|said| (said.clock, &*arena.alloc_str(said.calls.get()), &*arena.alloc_str(said.waits.get())));
    let said = said.and_then(|(clock, calls, tree)| Ok((clock, serde_json::from_str::<Vec<Ask>>(calls).map_err(|why| Stopped::Raised(why.to_string()))?, tree)));
    let (clock, calls, tree) = match said {
      Ok(said) => said,
      Err(why) => return self.failed(why),
    };
    self.clock = clock;
    if tree != "null" { tree.clone_into(&mut self.tree); }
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
    let page = self.painter.frame(Tree::of(tree, arena)?, (self.room, &mut |text, marks, tell| self.face.measure(text, marks, tell)), arena)?;
    self.face.shows(&page)?;
    if self.left.1 == tree { self.left.2 = self.painter.empty; } // the widgets left it before it was laid out
    if self.painter.moved != 0 {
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
    if let Some(at) = self.texts.iter().skip(OWN).position(|(name, _)| *name == guilty) {
      self.faults = 0;
      self.texts.remove(at + OWN);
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
          if self.sent.lines.last() == Some(&line) {
            self.slot.due = 0.0;
            self.keep(f64::INFINITY)?;
          }
          // What was judged goes, and not the text of the widget: that can hold a line within it.
          self.link.give(&line.to_string());
        } else {
          self.next.add(&("line", json!({"refused": line.get("key"), "why": "a widget tried to speak for you with no key or click of yours"})))?;
        }
      }
      "promise" => self.sent.promises(acting, &serde_json::from_str(one)?, now()),
      "keep" => {
        self.sent.keeps(one, arena)?;
        one.clone_into(&mut self.kept);
        self.slot.due = self.slot.due.min(now() + PAUSE);
        if more.get() == "true" { self.keep(f64::INFINITY)? }
      }
      "parts" => (self.left, self.slot.due) = ((one.to_owned(), self.tree.clone(), self.painter.empty), now()),
      "theme" => self.painter.dress(tree(one)?),
      "hands" => self.hands = match tree(one)?.text() { "wait" => Hands::Wait, "early" => Hands::Early, "full" => Hands::Full, _ => Hands::Free },
      "open" if acting => self.opens(tree(one)?.text())?,
      kind @ ("session" | "anew" | "editor") if acting || kind == "session" && self.sent.takes(false, &json!({"key": kind, "say": tree(one)?.text()}), now()) => self.goes_to(kind, [tree(one)?.text(), tree(more.get())?.text()])?,
      "anew" => return Err(Fault("only a key or a press of yours begins this window anew".to_owned())),
      "quit" => {
        // With words it ends as something that failed, and keeps nothing.
        let why = tree(one)?.text();
        self.goes = Goes::Out;
        if !why.is_empty() {
          self.slot.due = f64::INFINITY;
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
      "act" => self.face.does(serde_json::from_str(one)?)?,
      _ => return Err(Fault("nothing here has that name".to_owned())),
    }
    Ok(())
  }

  /// Something else takes this terminal, unless the disk refuses what he wrote last, since that stands here alone.
  fn goes_to(&mut self, kind: &str, to: [&str; 2]) -> Result<()> {
    if let Some(why) = &self.slot.refused {
      return self.next.add(&("note", format!("this window stays, or what you wrote last would be lost: {why}")));
    }
    self.goes = match kind {
      "anew" => Goes::Over,
      "editor" => {
        let path = self.slot.edit();
        files::replace(&path, to[0].as_bytes()).map_err(Fault::at(&path))?;
        Goes::Edits(path)
      }
      _ => Goes::To(to.map(str::to_owned)),
    };
    Ok(())
  }

  /// Opens what a person pressed: an address, or a file of this machine.
  #[expect(clippy::disallowed_methods, reason = "no session waits for this process")]
  fn opens(&mut self, what: &str) -> Result<()> {
    let web = what.starts_with("https://") || what.starts_with("http://");
    let path = if web { what.into() } else { self.here.places.real(".", what) };
    let why = match self.here.far {
      Some(far) if !web => format!("{what} stands on {far}, and this machine opens only its own files"),
      _ if !web && !path.exists() => format!("there is no {}", path.display()),
      _ => {
        let mut command = Command::new("/bin/sh");
        command.args(["-c", OPENS, if cfg!(target_os = "macos") { "open" } else { "xdg-open" }]).arg(path);
        return Program::start(command).map(drop).map_err(Fault::at("/bin/sh"));
      }
    };
    self.next.add(&("note", why))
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
        "restart" if acting && self.here.far.is_none() => (self.here.program.to_owned(), vec!["--in", session, "restart"]),
        "restart" => return Err(Fault("only a key or a press of yours restarts this session, and only on its own machine".to_owned())),
        _ => (self.here.program.to_owned(), vec!["sessions", "--json", "--watch"]),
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
    command.args(words).envs(furb_protocol::path(None, self.here.program).map(|path| ("PATH", path))).current_dir(place).process_group(0);
    Program::start(command).map_err(Fault::at(&program))
  }

  /// Write what must outlive this window once its time came, and with no end of the time all of it before this returns.
  fn keep(&mut self, now: f64) -> Result<()> {
    // He reads it when the disk begins to refuse something.
    self.slot.keep((&self.kept, &self.sent.lines, &self.left), now).map_or(Ok(()), |why| self.next.add(&("note", format!("what you write here is not kept until the disk takes it: {why}"))))
  }
}
