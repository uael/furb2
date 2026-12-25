//! build: which furb serves a session. A furb is one folder, its program with its texts, and `build.json` in the folder of the session names the one
//! that it runs on and the one before. A newer one simply begins: this process becomes it between two steps, while all goes on. When the session does
//! not open in that one, or a step fails in furb itself, it goes back to the one before, whole. The log is the truth, so it loses nothing on either way.
use crate::{Fault, Result, disk, look};
use furb_machine::{files::{self, Outcome, there}, job::Supervisor, now};
use serde::{Deserialize, Serialize};
use std::{env, fs, mem, os::unix::{fs::symlink, process::CommandExt as _}, path::{Path, PathBuf}, process::Command, sync::{Arc, OnceLock}, time::{Duration, UNIX_EPOCH}};

/// So many times a furb may begin and end before the session is open.
const STARTS: u32 = 5;
const NOTE: &str = "build.json";
/// The one path by which a session has the texts of its furb. The name of an agent holds no dot, so none has this one.
const TEXTS: &str = ".build";
const ENGINE: &str = "crates/furb-agent/text/engine.py";
/// How far apart, in seconds, the furbs are that a session keeps to go back to. In three sessions at work each event of an agent came again within 36
/// minutes in 95 of 100 times, so by then a fault has shown itself.
const PROVED: f64 = 3600.0;
/// A program that is younger can be a part of one.
const WHOLE: Duration = Duration::from_secs(1);

/// What the note says of a furb that a person went back from, and what people read in the session.
pub(crate) const ROLLED: &str = "This session went back to the furb before the newest one. `furb restart` tries that one again, and a newer one comes by itself";

static OWN: OnceLock<Arc<Own>> = OnceLock::new();

/// What names the build of furb in a file: when it was written, and its size.
fn id(program: &Path) -> Option<String> {
  let file = fs::metadata(program).ok()?;
  Some(format!("{:x}-{:x}", file.modified().ok()?.duration_since(UNIX_EPOCH).ok()?.as_nanos(), file.len()))
}

/// What stays the same while this process lives.
struct Own {
  /// The folder of the session.
  place: PathBuf,
  /// Where a newer furb appears.
  link: PathBuf,
}

/// A furb: its program, what names the build of that, and the folder of its texts.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(default)]
struct Furb {
  good: String,
  program: PathBuf,
  root: PathBuf,
}

impl Furb {
  /// The one whose program is this file, with the texts in `root`.
  fn of(program: &Path, root: &Path) -> Result<Self> {
    let program = fs::canonicalize(program).map_err(Fault::at(program))?;
    Ok(Self { good: id(&program).unwrap_or_default(), root: fs::canonicalize(root).map_err(Fault::at(root))?, program })
  }

  /// Whether it still stands, whole and as it was. A link at its path can lead to a copy of the same time and size, which is another one.
  fn stands(&self) -> bool {
    fs::canonicalize(&self.program).is_ok_and(|now| now == self.program) && id(&self.program).is_some_and(|now| now == self.good) && self.root.join(ENGINE).is_file()
  }
}

/// Why a furb does not serve the session.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
struct Left {
  furb: Furb,
  /// Nothing when it was not to blame, so it may begin again.
  why: String,
  /// The file that is at fault, or the folder of that furb.
  path: PathBuf,
  at: f64,
}

/// What a session keeps of its furbs.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
struct Note {
  /// The one that it runs on.
  #[serde(flatten)]
  now: Furb,
  /// Whether the session was open in it, and how often it began before that.
  opened: bool,
  starts: u32,
  /// The one to go back to, in which the session was open, the one that is next in its place, and when that last changed.
  before: Option<Furb>,
  later: Option<Furb>,
  moved: f64,
  left: Option<Left>,
  /// What failed in the furb that it left. What fails in the one before as well is the fault of no furb.
  events: Vec<String>,
  /// Where newer ones appear, for a daemon that something of the session starts by a path within its folder.
  link: PathBuf,
  /// When this one was first seen, and in how many seconds from there it had the session open.
  since: f64,
  took: Option<f64>,
}

impl Note {
  fn read(place: &Path) -> Self {
    fs::read(place.join(NOTE)).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default()
  }

  fn keep(&self, place: &Path) -> Result<()> {
    let path = place.join(NOTE);
    files::replace(&path, &serde_json::to_vec(self)?).map_err(Fault::at(&path))
  }

  /// The furb that must not serve the session.
  fn bad(&self) -> Option<&Left> {
    self.left.as_ref().filter(|left| !left.why.is_empty())
  }

  /// Name another furb as the one of now. However fast they come, the way back leads to one that was open some time before, since a fault can stand in
  /// each of the last ones.
  fn takes(&mut self, new: Furb, since: f64) {
    let was = mem::take(self);
    let events = if was.left.is_some_and(|left| left.furb == new) { was.events } else { Vec::new() };
    let known = Some(was.now).filter(|one| was.opened && one.stands());
    let [mut before, mut later] = [was.before, was.later].map(|one| one.filter(Furb::stands));
    let mut moved = was.moved;
    if known.is_some() && (before.is_none() || (since - moved).abs() > PROVED) {
      (before, later, moved) = (later.or_else(|| known.clone()), known, since);
    }
    *self = Self { now: new, before, later, moved, events, link: was.link, since, ..Self::default() };
  }
}

/// The folder of a furb: the nearest one above its program that holds the engine. That is the repository for a build in it, and the folder of the
/// program for a folder that was copied anywhere.
pub(crate) fn folder(program: &Path) -> Option<&Path> {
  program.ancestors().find(|folder| folder.join(ENGINE).is_file())
}

/// What keeps a job.
pub(crate) fn supervisor() -> Outcome<Supervisor> {
  let runs = env::current_exe().map_err(|why| format!("the program of furb: {why}"))?;
  // Its folder can be gone, and then the newest one keeps the jobs.
  Ok(Supervisor(OWN.get().filter(|_| !runs.is_file()).map_or(runs, |own| own.link.clone())))
}

/// The PATH of what runs for a session. A daemon that no terminal started, as over ssh or from an app, has none that finds the tools of the person, so
/// that of his login shell goes before it. Its caller stands on a thread that may block.
pub(crate) fn path() -> Option<String> {
  let program = OWN.get().map_or_else(|| env::current_exe().ok(), |own| Some(own.link.clone()))?;
  furb_protocol::path(env::var_os("TERM").is_none().then(look::login).flatten(), &program)
}

/// The program of the furb to which a session went back, until a newer one begins.
pub(crate) fn rolled(place: &Path) -> Option<PathBuf> {
  let note = Note::read(place);
  note.bad().is_some().then_some(note.now).filter(Furb::stands).map(|furb| furb.program)
}

/// Give a session to the furb before, or once more to the one that it went back from. One that never had another takes the newest in which another
/// session was open. Each daemon that starts from here on becomes that one. It gives its program, or nothing when none stands there.
pub(crate) fn roll(place: &Path) -> Result<Option<PathBuf>> {
  let was = Note::read(place);
  let other = || {
    let notes = fs::read_dir(place.parent()?).ok()?.flatten().map(|one| Note::read(&one.path()));
    let all = notes.flat_map(|note| [note.opened.then_some(note.now), note.before]).flatten().filter(|one| *one != was.now && one.stands());
    all.max_by_key(|one| fs::metadata(&one.program).and_then(|about| about.modified()).ok())
  };
  let Some(to) = [was.before.clone(), was.left.clone().map(|left| left.furb)].into_iter().flatten().find(Furb::stands).or_else(other) else { return Ok(None) };
  let left = Left { path: was.now.root.clone(), furb: was.now, why: ROLLED.to_owned(), at: now() };
  Note { now: to.clone(), opened: true, left: Some(left), link: was.link, ..Note::default() }.keep(place)?;
  Ok(Some(to.program))
}

/// Let the furb that a session left be tried again.
pub(crate) fn again(place: &Path) -> Result<()> {
  let mut note = Note::read(place);
  note.events.clear();
  if note.left.take().is_some() { note.keep(place) } else { Ok(()) }
}

/// The loop ended with a fault. When the session was not open yet, the furb before may do better, and this process becomes that one.
pub(crate) fn failed(why: &str) -> Result<()> {
  let Some(own) = OWN.get() else { return Ok(()) };
  let note = Note::read(&own.place);
  if note.opened { Ok(()) } else { Build::of(Arc::clone(own), note).back(why, None, None) }
}

/// The furb that serves the session, and what comes after it.
pub(crate) struct Build {
  own: Arc<Own>,
  texts: PathBuf,
  note: Note,
  next: Next,
  /// When the next one was first seen.
  seen: f64,
  /// Whether people must hear why the session left a furb.
  tells: bool,
}

/// What people hear of a furb that the session left, by its key, and the file and the fault for who repairs it.
type Told = (String, String, Option<(PathBuf, String)>);

enum Next {
  Stays,
  /// This one is made ready in a process of its own.
  Readies(Furb),
  /// This one takes over once no step runs.
  Begins(Furb),
}

impl Build {
  fn of(own: Arc<Own>, note: Note) -> Self {
    Self { texts: own.place.join(TEXTS), tells: note.bad().is_some(), own, note, next: Next::Stays, seen: 0.0 }
  }

  /// Say that this furb begins, with its texts in `root`. When the session left it, this process becomes the one that the note names.
  pub(crate) fn begin(place: &Path, root: &Path) -> Result<Self> {
    let (home, runs) = (fs::canonicalize(place).map_err(Fault::at(place))?, env::current_exe().map_err(Fault::at(place))?);
    let mut note = Note::read(place);
    // Within the session only the furb that it runs on ever stands, so there a daemon would wait for a newer one for ever.
    let within = |path: &Path| path.ancestors().any(|above| fs::canonicalize(above).is_ok_and(|above| above == home));
    let called = env::args_os().next().map(PathBuf::from).filter(|called| called.is_absolute() && called.exists() && !within(called));
    note.link = called.or_else(|| Some(mem::take(&mut note.link)).filter(|link| link.exists())).unwrap_or_else(|| runs.clone());
    let mut mine = Furb::of(&runs, root)?;
    if note.left.is_some() && mine.program == note.now.program {
      // FURB_ROOT names the texts of the one that it left.
      mine.root.clone_from(&note.now.root);
    }
    let own = Arc::new(Own { place: place.to_owned(), link: note.link.clone() });
    OWN.get_or_init(|| Arc::clone(&own));
    let mut build = Self::of(own, note);
    if build.note.bad().is_some_and(|left| left.furb == mine) && build.note.now != mine && build.note.now.stands() {
      disk::note(&build.becomes().to_string());
    }
    if build.note.now != mine {
      build.note.takes(mine, now());
      build.tells = false;
    }
    build.note.starts += u32::from(!build.note.opened);
    if build.note.starts > STARTS {
      build.back(&format!("it ended {STARTS} times before the session was open"), None, None)?;
    }
    build.keep()?;
    Ok(build)
  }

  /// The folder of the session.
  pub(crate) fn place(&self) -> PathBuf {
    self.own.place.clone()
  }

  pub(crate) fn texts(&self) -> &Path {
    &self.texts
  }

  pub(crate) fn root(&self) -> &Path {
    &self.note.now.root
  }

  /// The folder of its texts, when that is another one than the folder of its program.
  pub(crate) fn lent(&self) -> Option<PathBuf> {
    folder(&self.note.now.program).is_none_or(|own| own != self.root()).then(|| self.root().to_owned())
  }

  /// Keep the note, and let the one path that the session has for its texts lead to those of now.
  fn keep(&self) -> Result<()> {
    self.note.keep(&self.own.place)?;
    let new = self.own.place.join(".build.new");
    there(fs::remove_file(&new)).map_err(Fault::at(&new))?;
    symlink(self.root(), &new).and_then(|()| fs::rename(&new, &self.texts)).map_err(Fault::at(&self.texts))
  }

  /// Become the furb that the note names. It gives why that cannot be. The first word says where newer ones appear.
  #[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
  fn becomes(&self) -> Fault {
    let program = &self.note.now.program;
    Fault::at(program)(Command::new(program).arg0(&self.own.link).args(env::args_os().skip(1)).exec())
  }

  /// Go back to the furb before, whole. It returns only when none stands there, or when that one does not begin.
  pub(crate) fn back(&mut self, why: &str, path: Option<PathBuf>, event: Option<String>) -> Result<()> {
    let Some(before) = self.note.before.clone().filter(Furb::stands) else { return Ok(()) };
    let mut was = self.note.clone();
    // The path of the session for its texts leads to the other furb from here on.
    let path = path.map(|path| path.strip_prefix(&self.texts).map_or_else(|_| path.clone(), |within| was.now.root.join(within)));
    let left = Left { path: path.unwrap_or_else(|| was.now.root.clone()), furb: was.now.clone(), why: why.trim().to_owned(), at: now() };
    self.note = Note { now: before, opened: true, left: Some(left), events: was.events.iter().cloned().chain(event).collect(), link: was.link.clone(), ..Note::default() };
    self.keep()?;
    disk::note(&self.becomes().to_string());
    was.before = None;
    self.note = was;
    self.keep()
  }

  /// Whether this failed in the furb that the session left too. Then that one is not to blame, and may begin again.
  pub(crate) fn excuses(&mut self, event: &str) -> Result<bool> {
    if !self.note.events.iter().any(|known| known == event) {
      return Ok(false);
    }
    if let Some(left) = &mut self.note.left && !mem::take(&mut left.why).is_empty() {
      self.keep()?;
    }
    Ok(true)
  }

  pub(crate) fn tells(&mut self) -> Option<Told> {
    let left = self.note.bad().filter(|_| mem::take(&mut self.tells))?;
    let key = format!("went back {:?}", left.at);
    if left.why == ROLLED {
      return Some((key, ROLLED.to_owned(), None));
    }
    let told = format!("A newer furb cannot serve this session, so the one before it goes on. Nothing is lost and you need not do anything: what is new comes with the next one, by itself. Why {} did not hold: {}", left.furb.root.display(), left.why);
    Some((key, told, Some((left.path.clone(), left.why.clone()))))
  }

  /// The session is open, so this furb is one to go back to.
  pub(crate) fn opened(&mut self) -> Result<()> {
    if self.note.opened {
      return Ok(());
    }
    (self.note.opened, self.note.starts, self.note.took) = (true, 0, Some(now() - self.note.since));
    self.keep()
  }

  /// The program of another furb that stands there now, unless the session left that one. It has to be made ready first.
  pub(crate) fn newer(&mut self) -> Option<PathBuf> {
    let link = &self.own.link;
    let old = fs::metadata(link).ok()?.modified().ok()?.elapsed().ok()? >= WHOLE;
    if !old || !matches!(self.next, Next::Stays) {
      return None;
    }
    let program = fs::canonicalize(link).ok()?;
    let new = Furb::of(&program, env::var_os("FURB_ROOT").as_deref().map(Path::new).or_else(|| folder(&program))?).ok()?;
    if new == self.note.now || self.note.bad().is_some_and(|left| left.furb == new) {
      return None;
    }
    (self.next, self.seen) = (Next::Readies(new), now());
    Some(program)
  }

  /// The other furb is ready, or cannot run here.
  pub(crate) fn ready(&mut self, got: Outcome<()>) -> Result<()> {
    match (mem::replace(&mut self.next, Next::Stays), got) {
      (Next::Readies(new), Ok(())) => { self.next = Next::Begins(new); Ok(()) }
      (Next::Readies(new), Err(why)) => self.refuse(new, why),
      _ => Ok(()),
    }
  }

  fn refuse(&mut self, furb: Furb, why: String) -> Result<()> {
    self.note.left = Some(Left { path: furb.root.clone(), furb, why, at: now() });
    self.tells = true;
    self.keep()
  }

  /// Whether another furb takes over once no step runs.
  pub(crate) fn comes(&self) -> bool {
    matches!(self.next, Next::Begins(_))
  }

  /// Go on as the furb that is ready. One whose folder is gone by now is passed over, and what stands there then comes next.
  pub(crate) fn over(&mut self) -> Result<()> {
    let Next::Begins(new) = mem::replace(&mut self.next, Next::Stays) else { return Ok(()) };
    if !new.stands() {
      return Ok(());
    }
    let was = self.note.clone();
    self.note.takes(new.clone(), self.seen);
    self.keep()?;
    // The same program finds other texts by the same path, as after a landing that changed no Rust, so nothing begins again.
    if new.good == was.now.good {
      return Ok(());
    }
    let why = self.becomes();
    self.note = was;
    self.refuse(new, why.to_string())
  }
}
