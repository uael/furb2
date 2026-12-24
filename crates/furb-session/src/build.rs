//! build: which build of furb serves a session. A newer one gets it only from the one before, which lets it open a copy of the log and then
//! becomes it, between two steps, while all goes on. The last build that opened the session stays in the folder of the session, so a start
//! of any other one begins with that one. A build is known by the time and the size of its file.
use crate::{Fault, Result, disk::note, kept, look};
use furb_machine::{files::{self, Outcome}, job::Supervisor, now};
use furb_protocol::build as id;
use serde::{Deserialize, Serialize};
use std::{collections::HashSet, env, ffi::{OsStr, OsString}, fs, io::{self, Write as _}, mem, os::unix::{fs::symlink, process::CommandExt as _}, path::{Path, PathBuf}, process::Command, sync::OnceLock};

/// So many times a build may get the session and end before it is open.
const STARTS: u32 = 5;
/// The name of an agent holds no dot, so none has one of these two.
const COPY: &str = "furb.build";
const NOTE: &str = "build.json";
pub(crate) const TEXTS: &str = ".build";

static OWN: OnceLock<Own> = OnceLock::new();

/// The build that this daemon runs.
struct Own {
  /// Where a newer build appears.
  program: PathBuf,
  id: String,
  /// The folder of the session.
  place: PathBuf,
}

/// What a session keeps of its builds.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
struct Note {
  /// The build that last opened the session, whose copy stands beside this, and the folder of its texts.
  good: Option<String>,
  root: PathBuf,
  /// The newer build that has not opened the session, how often it got it, whether it gets it now, and why it does not get it again.
  bad: String,
  starts: u32,
  comes: bool,
  why: String,
  /// When that newer build was first seen, in seconds since 1970, and in how many seconds from there the good one had the session open.
  since: Option<f64>,
  took: Option<f64>,
  /// The build that stands where newer ones appear, and since when. It can come while another one is tried, which then takes over first.
  seen: (String, f64),
}

/// A newer build that opens a copy of the session: its program there, by a path that the next one does not take, and since when it stood there.
#[derive(Default)]
struct Tried {
  id: String,
  stands: PathBuf,
  since: f64,
}

/// What the note says of a build that a person went back from, and what people read in the session. An older furb knows it by these very words, so they stay.
pub(crate) const ROLLED: &str = "This session went back to the furb before the newest one. `furb restart` tries that one again, and a newer one comes by itself";

pub(crate) struct Build {
  /// The folder of its texts, its program there, and the one path by which the session has those texts.
  root: PathBuf,
  stands: PathBuf,
  texts: PathBuf,
  note: Note,
  /// Whether this furb stands among those that a person can go back to.
  kept: bool,
  /// The key of what people must hear when a person went back to this furb.
  tells: Option<String>,
  /// The build that was tried last, and what comes of it.
  tried: Tried,
  next: Next,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Next {
  Stays,
  Tries,
  /// It takes over once no step runs.
  Comes,
}

/// What names the build of a file, once that file is old enough to be whole.
fn whole(path: &Path) -> Option<String> {
  let age = fs::metadata(path).ok()?.modified().ok()?.elapsed().ok()?;
  if age.as_secs() >= 1 { id(path) } else { None }
}

fn noted(place: &Path) -> Note {
  fs::read(place.join(NOTE)).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default()
}

fn keep(place: &Path, note: &Note) -> Result<()> {
  let path = place.join(NOTE);
  files::replace(&path, &serde_json::to_vec(note)?).map_err(Fault::at(&path))
}

/// The words after which this process came, with no word that a build before it put there.
fn words() -> impl Iterator<Item = OsString> {
  let back = env::args_os().nth(1).is_some_and(|word| word == "back");
  env::args_os().skip(if back { 4 } else { 1 })
}

/// How a build does something in a folder for the session that this daemon serves.
pub(crate) fn asks(program: &Path, what: &str, folder: &Path) -> Vec<String> {
  let head = [program.display().to_string(), what.to_owned(), folder.display().to_string()];
  head.into_iter().chain(words().map(|word| word.to_string_lossy().into_owned())).collect()
}

/// What keeps a job.
pub(crate) fn supervisor() -> Outcome<Supervisor> {
  program().map(Supervisor).map_err(|why| format!("the program of furb: {why}"))
}

/// This build, also when another file stands in its place by now.
pub(crate) fn program() -> io::Result<PathBuf> {
  let now = env::current_exe()?;
  let Some(own) = OWN.get() else { return Ok(now) };
  let copy = own.place.join(COPY);
  Ok(if id(&now).as_ref() == Some(&own.id) || !copy.exists() { now } else { copy })
}

/// The PATH of what runs for a session: that of this daemon, and behind it the folder where a newer build appears, so the furb of the person goes
/// first and a landing moves nothing. A daemon that no terminal started, as over ssh or from an app, has none that finds the tools of the person,
/// so that of his login shell goes before it. Its caller stands on a thread that may block. With none at all the system has one of its own.
/// On a machine with no python3 that fits, the installer puts one beside the program: it goes behind those of the person, and `first` before an older one.
pub(crate) fn path() -> Option<String> {
  let (login, own) = (env::var_os("TERM").is_none().then(look::login).flatten(), env::var_os("PATH"));
  let mut all: Vec<_> = login.into_iter().map(OsStr::new).chain(own.as_deref()).flat_map(env::split_paths).collect();
  let program = OWN.get().map_or_else(|| env::current_exe().ok(), |own| Some(own.program.clone())).filter(|_| !all.is_empty())?;
  let python = fs::canonicalize(&program).unwrap_or_else(|_| program.clone()).with_file_name("python");
  all.splice(0..0, Some(python.join("first")).filter(|one| one.is_dir()));
  all.extend([program.parent()?.to_owned()].into_iter().chain(Some(python.join("bin")).filter(|one| one.is_dir())));
  let mut seen = HashSet::new();
  all.retain(|one| seen.insert(one.clone()));
  env::join_paths(all).ok()?.into_string().ok()
}

/// The folder of the texts of the build that last opened a session.
pub(crate) fn root(place: &Path) -> PathBuf {
  noted(place).root
}

/// The furb that a person went back to in a session, until a newer one opened it.
pub(crate) fn rolled(home: &Path, place: &Path) -> Option<PathBuf> {
  Some(noted(place)).filter(|note| !note.why.is_empty() && kept::holds(home, &note.root)).map(|note| note.root)
}

/// Copy a program to a place where a kill can have left a part of one. No one may write into that, as into the program of a landing.
fn lay(program: &Path, new: &Path) -> io::Result<()> {
  fs::remove_file(new).or_else(|why| if why.kind() == io::ErrorKind::NotFound { Ok(()) } else { Err(why) })?;
  fs::copy(program, new).map(drop)
}

/// Give a session to the furb in `root`, in place of the program `now`. Each daemon that starts from here on becomes that one.
pub(crate) fn roll(place: &Path, root: &Path, now: &Path) -> Result<()> {
  let (program, new, copy) = (root.join("furb"), place.join("furb.new"), place.join(COPY));
  // The copy comes first: the note of before names no other build than the one that starts, so a kill in between changes nothing.
  lay(&program, &new).and_then(|()| fs::rename(&new, &copy)).map_err(Fault::at(&copy))?;
  keep(place, &Note { good: id(&program), root: root.to_owned(), bad: id(now).unwrap_or_default(), why: ROLLED.to_owned(), since: Some(furb_machine::now()), ..Note::default() })
}

/// Let the build that did not open a session be tried again.
pub(crate) fn again(place: &Path) -> Result<()> {
  let mut note = noted(place);
  if mem::take(&mut note.why).is_empty() { Ok(()) } else { keep(place, &note) }
}

/// Become the build before this one. It gives why that cannot be. As in [`go`], the lock is free for a moment then, and the note says who comes.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn back(own: &Own, note: &mut Note) -> Result<Fault> {
  let copy = own.place.join(COPY);
  note.comes = true;
  keep(&own.place, note)?;
  let why = Fault::at(&copy)(Command::new(&copy).arg("back").arg(&own.program).arg(&note.root).args(words()).exec());
  note.comes = false;
  keep(&own.place, note)?;
  Ok(why)
}

/// Become the newer build whose program this is. It gives why that cannot be. Its first word says where the next one appears, since its own path
/// stays when that comes.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn go(own: &Own, note: &mut Note, id: String, program: &Path) -> Result<Fault> {
  if note.bad != id {
    (note.bad, note.starts, note.why) = (id, 0, String::new());
  }
  (note.starts, note.comes) = (note.starts + 1, true);
  keep(&own.place, note)?;
  Ok(Fault::at(program)(Command::new(program).arg0(&own.program).args(words()).exec()))
}

/// This build cannot serve the session, so the other one does, until both have failed.
pub(crate) fn failed(why: &str) -> Result<()> {
  let Some(own) = OWN.get() else { return Ok(()) };
  let mut note = noted(&own.place);
  let now = id(&own.program).unwrap_or_default();
  if note.bad == own.id {
    why.clone_into(&mut note.why);
    return Err(back(own, &mut note)?);
  }
  if now != own.id && (note.bad != now || note.why.is_empty()) {
    return Err(go(own, &mut note, now, &own.program)?);
  }
  Ok(())
}

impl Build {
  /// Say that this build begins. `from` is the program that a newer build stands in, when this is the one before it.
  pub(crate) fn begin(place: &Path, root: &Path, from: Option<&Path>) -> Result<Self> {
    let mut note = noted(place);
    let runs = env::current_exe().map_err(Fault::at(place))?;
    let called = env::args_os().next().map(PathBuf::from).filter(|called| called.is_absolute() && called.exists());
    let program = from.map(Path::to_owned).or(called).unwrap_or_else(|| runs.clone());
    let id = if from.is_some() { note.good.clone() } else { id(&runs) }.unwrap_or_default();
    let own = OWN.get_or_init(|| Own { program, id, place: place.to_owned() });
    // It holds the lock by now, so nobody waits for it any more.
    let comes = mem::take(&mut note.comes);
    if comes {
      keep(place, &note)?;
    }
    if note.good.as_ref().is_some_and(|good| *good != own.id) && !(comes && note.bad == own.id) {
      writeln!(io::stderr(), "furb: {}", back(own, &mut note)?).map_err(Fault::at(place))?;
    }
    let stands = if from.is_some() { &own.program } else { &runs };
    let stands = fs::canonicalize(stands).map_err(Fault::at(stands))?;
    let tells = (note.why == ROLLED).then(|| format!("went back {:?}", note.since));
    let mut build = Self { root: PathBuf::new(), stands, texts: place.join(TEXTS), note, kept: false, tells, tried: Tried::default(), next: Next::Stays };
    build.settles(own, root)?;
    Ok(build)
  }

  pub(crate) fn texts(&self) -> &Path {
    &self.texts
  }

  /// Name the texts in this folder by the one path that the session has for them.
  fn settles(&mut self, own: &Own, root: &Path) -> Result<()> {
    let (new, root) = (own.place.join(".build.new"), fs::canonicalize(root).map_err(Fault::at(root))?);
    fs::remove_file(&new).or_else(|why| if why.kind() == io::ErrorKind::NotFound { Ok(()) } else { Err(why) }).map_err(Fault::at(&new))?;
    symlink(&root, &new).and_then(|()| fs::rename(&new, &self.texts)).map_err(Fault::at(&self.texts))?;
    self.root = root;
    // The folder of before can go, and the build after this one may have to give the session back to these texts.
    if self.note.good.as_ref() == Some(&own.id) && self.note.root != self.root {
      self.note.root.clone_from(&self.root);
      keep(&own.place, &self.note)?;
    }
    Ok(())
  }

  /// Take the texts of the furb that stands there now, when it is this very build in another folder, as after a landing that changed no Rust.
  /// Nothing begins again: a trial opens a copy of each log, which takes a large session half a minute, and most landings are of this kind.
  pub(crate) fn moves(&mut self) -> Result<()> {
    let Some(own) = OWN.get() else { return Ok(()) };
    let Ok(stands) = fs::canonicalize(&own.program) else { return Ok(()) };
    if stands == self.stands || id(&stands).as_ref() != Some(&own.id) {
      return Ok(());
    }
    // With texts from elsewhere, as FURB_ROOT names them, no folder of a program tells where they stand.
    if let Ok(inside) = self.stands.strip_prefix(&self.root) && let Some(root) = stands.ancestors().nth(inside.components().count()) {
      self.settles(own, root)?;
    }
    self.stands = stands;
    Ok(())
  }

  /// What people hear once in a session that went back to this furb, with its key.
  pub(crate) fn back(&mut self) -> Option<(String, &'static str)> {
    self.tells.take().map(|key| (key, ROLLED))
  }

  /// Each agent opened here, so this build is the one that the next one gets the session from. `well` says that the first one goes on, and only
  /// such a furb is one to go back to.
  pub(crate) fn opened(&mut self, well: bool) -> Result<()> {
    let Some(own) = OWN.get() else { return Ok(()) };
    // It serves a later way back alone, so a full disk there ends no session.
    if well && !mem::replace(&mut self.kept, true) && let Some(home) = own.place.ancestors().nth(2) && let Err(why) = kept::keep(home, &self.root, &self.stands) {
      note(&format!("no copy of this furb stands below {}, so `furb rollback` cannot come back to it: {why}", home.display()));
    }
    if self.note.good.as_ref() == Some(&own.id) {
      return Ok(());
    }
    // Its program can be gone by now, as after some landings. Then the one before it stays the one to go back to.
    let stands = || id(&self.stands).as_ref() == Some(&own.id);
    let (new, copy) = (own.place.join("furb.new"), own.place.join(COPY));
    if stands() {
      let copied = lay(&self.stands, &new);
      if stands() {
        copied.map_err(Fault::at(&new))?;
        fs::rename(&new, &copy).map_err(Fault::at(&copy))?;
        self.note = Note { good: Some(own.id.clone()), root: self.root.clone(), took: self.note.since.map(|since| now() - since), seen: mem::take(&mut self.note.seen), ..Note::default() };
        keep(&own.place, &self.note)?;
      }
    }
    Ok(())
  }

  /// How a build that stands there now, and that was neither tried nor refused, opens a copy of the session in this folder.
  pub(crate) fn newer(&mut self, folder: &Path) -> Option<Vec<String>> {
    let own = OWN.get()?;
    let stands = fs::canonicalize(&own.program).ok()?;
    let new = whole(&stands).filter(|new| *new != own.id)?;
    if new != self.note.seen.0 {
      self.note.seen = (new.clone(), now());
    }
    if self.next != Next::Stays || new == self.tried.id || new == self.note.bad && !self.note.why.is_empty() {
      return None;
    }
    let program = asks(&stands, "take", folder);
    self.tried = Tried { id: new, stands, since: self.note.seen.1 };
    self.next = Next::Tries;
    Some(program)
  }

  /// The build that was tried opened the copy. It takes over also when yet another one stands there by now: builds that come faster than one is
  /// tried would else keep each of them away. The new one tries the next.
  pub(crate) fn passed(&mut self) {
    self.next = Next::Comes;
  }

  pub(crate) fn comes(&self) -> bool {
    self.next == Next::Comes
  }

  /// Go on without the build that was tried. It gives what people must know, with its key.
  pub(crate) fn refuse(&mut self, why: &str) -> Result<Option<(String, String)>> {
    self.next = Next::Stays;
    (self.note.bad, self.note.comes, self.note.why) = (self.tried.id.clone(), false, why.trim().to_owned());
    if let Some(own) = OWN.get() {
      keep(&own.place, &self.note)?;
    }
    Ok(self.told())
  }

  /// Why this is not the newest build, when it is not.
  pub(crate) fn told(&self) -> Option<(String, String)> {
    let own = OWN.get().filter(|_| !self.note.why.is_empty())?;
    let told = format!("A newer furb cannot open this session, so the one before it goes on. Nothing is lost and you need not do anything: what is new comes with the next build, which is tried by itself. Why {} did not open it: {}", own.program.display(), self.note.why);
    Some((format!("build {}", self.note.bad), told))
  }

  /// Become the build that was tried. It gives why that cannot be, or nothing when its program is gone: then what stands there is tried anew.
  pub(crate) fn over(&mut self) -> Result<Option<Fault>> {
    let (own, note, tried) = (OWN.get().ok_or_else(|| Fault("no build is known".to_owned()))?, &mut self.note, &self.tried);
    if note.bad == tried.id && note.starts >= STARTS {
      return Ok(Some(Fault(format!("it ended {STARTS} times before the session was open"))));
    }
    // The same program with newer texts can stand there by now.
    let program = [&own.program, &tried.stands].into_iter().filter_map(|path| fs::canonicalize(path).ok()).find(|path| id(path).as_ref() == Some(&tried.id));
    let Some(program) = program else {
      (self.tried, self.next) = (Tried::default(), Next::Stays);
      return Ok(None);
    };
    note.since = Some(tried.since);
    go(own, note, tried.id.clone(), &program).map(Some)
  }
}
