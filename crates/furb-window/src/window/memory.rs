//! memory: the memory of the sandbox of a window, kept in a file, so the next window goes on from it and hears only what the session said since. It
//! is never the truth: with none, or with one that is old, damaged or of other texts, the window reads the past anew.
use super::Texts;
use furb_agent::{Interpreter, Sandbox, Start};
use furb_machine::files::{self, Kind};
use serde::{Deserialize, Serialize};
use std::{collections::{BTreeMap, BTreeSet}, ffi::OsString, fs, path::{Path, PathBuf}, thread::{self, JoinHandle}, time::Duration};

const MEMORY: Kind = Kind { name: "window-memory", version: 1 };
/// What came since an older one is more than a window reads of the past.
const OLD: Duration = Duration::from_hours(1);
/// A larger one takes longer to look through than the past to read. A window that began so has a small one again.
const MOST: usize = 96 << 20;
/// How often it is kept, for the case of a kill. The first one comes as soon as he rests, and the end of a window keeps it too.
const OFTEN: f64 = 600.0;
/// After so many new rows it is kept again, since the next window reads what is not in it: less than the page that a window without one reads.
const MANY: usize = 200;
/// After so many seconds a window shows that the memory from which it began is sound.
const SOUND: f64 = 5.0;

/// What a memory was made of.
#[derive(Default, Deserialize, Serialize)]
pub(super) struct Made {
  /// The digests of the text of its engine and of the memory itself, and the interpreter.
  base: String,
  digest: String,
  interpreter: String,
  /// The kits that agents had taken, and the text of each kit by its digest, with its place.
  pub(super) taken: BTreeSet<String>,
  pub(super) kits: BTreeMap<String, (usize, String)>,
}

/// Whose memory stands at the path.
#[derive(PartialEq, Eq)]
enum Stands {
  /// One of this window, or none.
  Own,
  /// None yet: the window began from the one that stands aside now, and may still fail by it.
  Tried,
  /// One that a trial made for other texts, so none of this window takes its place.
  Given,
}

pub(super) struct Memory {
  path: PathBuf,
  stands: Stands,
  due: f64,
  kept: f64,
  writes: Option<JoinHandle<()>>,
}

fn young(path: &Path) -> bool {
  fs::metadata(path).and_then(|file| file.modified()).is_ok_and(|at| at.elapsed().is_ok_and(|age| age < OLD))
}

impl Made {
  pub(super) fn of(texts: &Texts, interpreter: &Interpreter, taken: &BTreeSet<String>) -> Self {
    let kits = texts.kits.iter().map(|(name, (at, code))| (name.clone(), (*at, files::digest(code.as_bytes())))).collect();
    Self { base: files::digest(texts.base.as_bytes()), digest: String::new(), interpreter: interpreter.name().to_owned(), taken: taken.clone(), kits }
  }
}

impl Memory {
  /// The memory of a window, at a path beside its slot. Those of windows that closed long ago go, since each is some 40 MB.
  pub(super) fn new(path: PathBuf, now: f64) -> Self {
    for one in path.parent().and_then(|folder| fs::read_dir(folder).ok()).into_iter().flatten().flatten() {
      if one.file_name().to_string_lossy().contains(".past") && !young(&one.path()) {
        drop(fs::remove_file(one.path()));
      }
    }
    Self { path, stands: Stands::Own, due: now + SOUND, kept: now, writes: None }
  }

  fn aside(&self) -> PathBuf {
    let mut path = OsString::from(&self.path);
    path.push(".tried");
    path.into()
  }

  /// The sandbox that goes on from the memory which stands here, when it is of these texts and whole. It stands aside until the window lived for some
  /// seconds, so a window that fails by it, or is killed in them, begins the next time from the past.
  pub(super) fn wakes(&mut self, interpreter: &Interpreter, base: &str, now: f64) -> Option<(Sandbox, Made)> {
    self.ends();
    let aside = self.aside();
    drop(fs::remove_file(&aside));
    fs::rename(&self.path, &aside).ok()?;
    let file = files::kept(&aside, MEMORY).ok()??;
    let made: Made = serde_json::from_str(file.note()).ok()?;
    if !young(&aside) || made.interpreter != interpreter.name() || made.base != files::digest(base.as_bytes()) {
      return None;
    }
    let start = Start { memory: Some(&file), snapshot: Path::new(""), texts: "", chance: 0 };
    let sandbox = futures_executor::block_on(interpreter.open(&start)).ok()?;
    if sandbox.memory().get(..file.size()).is_none_or(|memory| files::digest(memory) != made.digest) {
      return None;
    }
    (self.stands, self.due) = (Stands::Tried, now + SOUND);
    Some((sandbox, made))
  }

  /// Whether one is to be kept now, when so many rows came since the last one. The one from which the window began comes back to its place first.
  pub(super) fn due(&mut self, now: f64, rests: bool, rows: usize) -> bool {
    let due = if rows < MANY || self.stands == Stands::Tried { self.due } else { self.due.min(self.kept + SOUND) };
    if now < due || self.stands == Stands::Given {
      return false;
    }
    if self.stands == Stands::Tried {
      drop(fs::rename(self.aside(), &self.path));
      (self.stands, self.due) = (Stands::Own, now + OFTEN);
      return false;
    }
    if rests {
      (self.due, self.kept) = (now + OFTEN, now);
    }
    rests
  }

  /// Keep a memory. It is copied here and written beside the window, since a disk that is busy would hold a key back.
  #[expect(clippy::disallowed_methods, reason = "the next one, and the end of the window, wait for it")]
  pub(super) fn keep(&mut self, sandbox: &Sandbox, mut made: Made) {
    let memory = sandbox.memory();
    if memory.len() > MOST || self.stands == Stands::Given {
      return;
    }
    self.ends();
    self.stands = Stands::Own;
    let (memory, path) = (memory.to_vec(), self.path.clone());
    self.writes = Some(thread::spawn(move || {
      made.digest = files::digest(&memory);
      // One that finds no place on the disk is missed by nobody: the past is read then.
      let _kept = serde_json::to_string(&made).map(|made| files::keep(&path, MEMORY, &made, &memory));
    }));
  }

  /// Wait until it stands on the disk.
  pub(super) fn ends(&mut self) {
    if let Some(writes) = self.writes.take() {
      drop(writes.join());
    }
  }

  /// The window failed, so what it remembers may be why.
  pub(super) fn drops(&mut self, now: f64) {
    self.ends();
    for path in [&self.path, &self.aside()] {
      drop(fs::remove_file(path));
    }
    (self.stands, self.due) = (Stands::Own, now + OFTEN);
  }

  /// Another trial begins, so the one that the last trial left is of no use.
  pub(super) fn tries(&mut self) {
    if self.stands == Stands::Given {
      self.stands = Stands::Own;
    }
  }

  /// Take the one that a trial of other texts left, for the window that begins on them. That of the same texts knows less than this window does.
  pub(super) fn takes(&mut self, from: &Path, base: &str) {
    let made: Made = files::kept(from, MEMORY).ok().flatten().and_then(|file| serde_json::from_str(file.note()).ok()).unwrap_or_default();
    if !made.base.is_empty() && made.base != files::digest(base.as_bytes()) {
      self.ends();
      self.stands = if fs::rename(from, &self.path).is_ok() { Stands::Given } else { Stands::Own };
    }
  }
}
