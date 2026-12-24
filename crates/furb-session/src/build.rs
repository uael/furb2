//! build: which build of furb serves a session. A newer one gets it only from the one before, which lets it open a copy of the log and then
//! becomes it, between two steps, while all goes on. The last build that opened the session stays in the folder of the session, so a start
//! of any other one begins with that one. A build is known by the time and the size of its file.
use crate::{Fault, Result};
use furb_machine::{files::{self, Outcome}, job::Supervisor};
use furb_protocol::build as id;
use serde::{Deserialize, Serialize};
use std::{env, ffi::OsString, fs, io::{self, Write as _}, mem, os::unix::{fs::symlink, process::CommandExt as _}, path::{Path, PathBuf}, process::Command, sync::OnceLock};

/// So many times a build may get the session and end before it is open.
const STARTS: u32 = 5;
/// The name of an agent holds no dot, so none has one of these two.
const COPY: &str = "furb.build";
const NOTE: &str = "build.json";
const TEXTS: &str = ".build";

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
}

pub(crate) struct Build {
  /// The folder of its texts, its program there, and the one path by which the session has those texts.
  root: PathBuf,
  stands: PathBuf,
  texts: PathBuf,
  note: Note,
  /// The build that was tried last, and what comes of it.
  tried: String,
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

/// Become the build that stands where newer ones appear. It gives why that cannot be.
#[expect(clippy::disallowed_methods, reason = "it takes the place of this process, so nothing waits")]
fn go(own: &Own, note: &mut Note, id: String) -> Result<Fault> {
  if note.bad != id {
    (note.bad, note.starts, note.why) = (id, 0, String::new());
  }
  (note.starts, note.comes) = (note.starts + 1, true);
  keep(&own.place, note)?;
  Ok(Fault::at(&own.program)(Command::new(&own.program).args(words()).exec()))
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
    return Err(go(own, &mut note, now)?);
  }
  Ok(())
}

impl Build {
  /// Say that this build begins. `from` is the program that a newer build stands in, when this is the one before it.
  pub(crate) fn begin(place: &Path, root: &Path, from: Option<&Path>) -> Result<Self> {
    let mut note = noted(place);
    let program = from.map_or_else(|| env::current_exe().map_err(Fault::at(place)), |from| Ok(from.to_owned()))?;
    let id = if from.is_some() { note.good.clone() } else { id(&program) }.unwrap_or_default();
    let own = OWN.get_or_init(|| Own { program, id, place: place.to_owned() });
    // It holds the lock by now, so nobody waits for it any more.
    let comes = mem::take(&mut note.comes);
    if comes {
      keep(place, &note)?;
    }
    if note.good.as_ref().is_some_and(|good| *good != own.id) && !(comes && note.bad == own.id) {
      writeln!(io::stderr(), "furb: {}", back(own, &mut note)?).map_err(Fault::at(place))?;
    }
    let stands = fs::canonicalize(&own.program).map_err(Fault::at(&own.program))?;
    let mut build = Self { root: PathBuf::new(), stands, texts: place.join(TEXTS), note, tried: String::new(), next: Next::Stays };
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

  /// Each agent opened here, so this build is the one that the next one gets the session from.
  pub(crate) fn opened(&mut self) -> Result<()> {
    let Some(own) = OWN.get().filter(|own| self.note.good.as_ref() != Some(&own.id)) else { return Ok(()) };
    // Another build can stand there by now. It comes in its turn.
    let stands = || id(&own.program).as_ref() == Some(&own.id);
    let (new, copy) = (own.place.join("furb.new"), own.place.join(COPY));
    if stands() {
      fs::copy(&own.program, &new).map_err(Fault::at(&new))?;
      if stands() {
        fs::rename(&new, &copy).map_err(Fault::at(&copy))?;
        self.note = Note { good: Some(own.id.clone()), root: self.root.clone(), ..Note::default() };
        keep(&own.place, &self.note)?;
      }
    }
    Ok(())
  }

  /// How a build that stands there now, and that was neither tried nor refused, opens a copy of the session in this folder.
  pub(crate) fn newer(&mut self, folder: &Path) -> Option<Vec<String>> {
    let own = OWN.get().filter(|_| self.next != Next::Tries)?;
    self.tried = whole(&own.program).filter(|new| *new != own.id && *new != self.tried && (*new != self.note.bad || self.note.why.is_empty()))?;
    self.next = Next::Tries;
    Some(asks(&own.program, "take", folder))
  }

  /// The build that was tried opened the copy. When yet another one stands there by now, that one is tried in its turn.
  pub(crate) fn passed(&mut self) {
    let stands = OWN.get().and_then(|own| id(&own.program)).as_ref() == Some(&self.tried);
    self.next = if stands { Next::Comes } else { Next::Stays };
  }

  pub(crate) fn comes(&self) -> bool {
    self.next == Next::Comes
  }

  /// Go on without the build that was tried. It gives what people must know, with its key.
  pub(crate) fn refuse(&mut self, why: &str) -> Result<Option<(String, String)>> {
    self.next = Next::Stays;
    (self.note.bad, self.note.comes, self.note.why) = (self.tried.clone(), false, why.trim().to_owned());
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

  /// Become the build that was tried. It gives why that cannot be.
  pub(crate) fn over(&mut self) -> Result<Fault> {
    let (own, note) = (OWN.get().ok_or_else(|| Fault("no build is known".to_owned()))?, &mut self.note);
    if note.bad == self.tried && note.starts >= STARTS {
      return Ok(Fault(format!("it ended {STARTS} times before the session was open")));
    }
    go(own, note, self.tried.clone())
  }
}
