//! slot: where one window keeps what its widgets keep. Each open window holds one alone by a lock, so two windows of one person have two drafts.
//! One that was opened on an agent has a slot of that agent, so neither takes the draft or the view of the other.
use super::{PAUSE, now, sent};
use crate::{Fault, Result};
use furb_machine::{files::{self, Kind}, held};
use rustix::process::{Pid, getpid, test_kill_process};
use serde::de::DeserializeOwned;
use serde_json::{Map, Value, json};
use std::{fs, io::{self, BufReader, Read as _}, os::unix::fs::FileExt as _, path::{Path, PathBuf}, thread::{self, JoinHandle}};

const STATE: Kind = Kind { name: "window", version: 1 };
/// How long after a disk refused a text it is tried again.
const AGAIN: f64 = 1.0;

/// A text that must outlive this window, and the file where it stands. A disk that refuses it ends nothing: it stays here, due, until the disk takes it.
pub(super) struct Stored {
  path: PathBuf,
  kind: Kind,
  pub(super) text: String,
  /// When it goes to the disk, with no end once it is on its way.
  pub(super) due: f64,
  writes: Option<JoinHandle<io::Result<()>>>,
  /// Why the disk refused it last.
  pub(super) refused: Option<String>,
}

impl Stored {
  pub(super) fn new(path: PathBuf, kind: Kind) -> Self {
    Self { path, kind, text: String::new(), due: f64::INFINITY, writes: None, refused: None }
  }

  /// What the window before kept there, when it can be read.
  pub(super) fn left(&self) -> Option<String> {
    let kept = files::kept(&self.path, self.kind).ok()??;
    let mut text = String::new();
    BufReader::new(kept.file()).read_to_string(&mut text).ok().map(|_| text)
  }

  /// Write it once its time came, beside the window, since a disk that is busy takes as long as some frames. With no end of the time it was tried
  /// before this returns. It says why the disk refuses it, once until the disk takes it again.
  #[expect(clippy::disallowed_methods, reason = "the next one, and the end of the window, wait for it")]
  pub(super) fn keep(&mut self, now: f64) -> Option<String> {
    let whole = now.is_infinite();
    let news = self.hears(whole);
    if self.due > now || self.due.is_infinite() {
      return news;
    }
    if self.writes.is_some() {
      self.due = now + PAUSE;
      return news;
    }
    let (path, kind, text) = (self.path.clone(), self.kind, self.text.clone());
    self.due = f64::INFINITY;
    self.writes = Some(thread::spawn(move || files::keep(&path, kind, "", text.as_bytes())));
    let late = self.hears(whole);
    news.or(late)
  }

  /// Take the end of the write that is on its way.
  fn hears(&mut self, waits: bool) -> Option<String> {
    let done = self.writes.take_if(|one| waits || one.is_finished())?.join();
    let told = self.refused.take().is_some();
    let why = done.unwrap_or_else(|_| Err(io::Error::other("its writer ended"))).err()?;
    self.due = self.due.min(now() + AGAIN);
    self.refused = Some(Fault::at(&self.path)(why).to_string());
    self.refused.clone().filter(|_| !told)
  }
}

/// The lock stands beside the state, since a file that is replaced can hold none.
pub(super) struct Slot {
  name: String,
  folder: PathBuf,
  lock: fs::File,
  /// This process left it as the build before.
  pub(super) mine: bool,
  /// What the widgets keep, as JSON.
  pub(super) state: Stored,
}

/// What a window finds as it opens.
pub(super) struct Found {
  pub(super) slot: Slot,
  /// The state that it begins with.
  pub(super) state: Value,
  /// What each window kept that is closed now.
  pub(super) others: Vec<Value>,
}

impl Slot {
  /// Take a slot that no other window holds. One whose window becomes a newer build at this moment is still its own.
  fn take(folder: &Path, name: &str) -> Result<Option<Self>> {
    let (path, mut left) = (folder.join(format!("window.{name}.lock")), String::new());
    let Some(mut lock) = held(&path).map_err(Fault::at(&path))? else { return Ok(None) };
    lock.read_to_string(&mut left).map_err(Fault::at(&path))?;
    let left = left.parse().ok().and_then(Pid::from_raw);
    let mine = left == Some(getpid());
    let comes = !mine && left.is_some_and(|pid| test_kill_process(pid).is_ok());
    let state = Stored::new(folder.join(format!("window.{name}.json")), STATE);
    Ok((!comes).then(|| Self { name: name.to_owned(), folder: folder.to_owned(), lock, mine, state }))
  }

  /// The slot of a window that opens, on an agent or on none: the one that it left as the build before, else that of the window which closed last
  /// and was opened so, else a new one beside those that are open.
  pub(super) fn open(folder: &Path, agent: &str) -> Result<Found> {
    if agent.contains('/') {
      return Err(Fault(format!("no agent has the name {agent}")));
    }
    // Windows open one after the other, so none meets a slot that another one only looks at.
    let door = folder.join("window.lock");
    let _door = fs::OpenOptions::new().write(true).create(true).truncate(false).open(&door).and_then(|file| file.lock().map(|()| file)).map_err(Fault::at(&door))?;
    let mut names: Vec<_> = fs::read_dir(folder).map_err(Fault::at(folder))?.flatten().filter_map(|one| {
      let name = one.file_name().to_str()?.strip_prefix("window.")?.to_owned();
      if name.contains(".past") {
        // An older furb kept the memory of its sandbox there.
        drop(fs::remove_file(one.path()));
      }
      let name = name.strip_suffix(".json")?.to_owned();
      Some((of(&name) == agent, one.metadata().and_then(|file| file.modified()).ok(), name))
    }).collect();
    names.sort_unstable_by(|one, two| two.cmp(one));
    let mut free: Vec<Self> = names.iter().filter_map(|(.., name)| Self::take(folder, name).ok().flatten()).collect();
    let own = free.iter().position(|one| one.mine).or_else(|| free.iter().position(|one| of(&one.name) == agent));
    let slot = if let Some(own) = own { free.remove(own) } else {
      let mut why = Fault(format!("no window can keep its draft in {}", folder.display()));
      let new = (1..=names.len() + 64).find_map(|n| {
        let one = Self::take(folder, &if agent.is_empty() { n.to_string() } else { format!("{agent}@{n}") });
        one.unwrap_or_else(|one| { why = one; None })
      });
      new.ok_or(why)?
    };
    let mut state = match names.first() {
      Some((.., name)) if own.is_none() => state_of(&folder.join(format!("window.{name}.json")))?,
      _ => slot.read()?,
    };
    if own.is_none() && let Some(all) = state.as_object_mut() {
      all.retain(|name, _| !matches!(name.as_str(), "draft" | "sent" | "places" | "panels" | "form" | "held"));
    }
    let mut others = Vec::new();
    for other in &free {
      // What cannot be read now stays there for a later window.
      if let Ok(theirs) = other.read() {
        others.push(slot.sends_for(other, theirs, &mut state)?);
      }
    }
    slot.lock.set_len(0).map_err(Fault::at(folder))?;
    Ok(Found { slot, state, others })
  }

  /// Take over what the window of another slot never sent, and give the rest. A kill between the two writes leaves an event twice, and its key makes
  /// it count once.
  fn sends_for(&self, other: &Self, mut theirs: Value, state: &mut Value) -> Result<Value> {
    let sent = match theirs.as_object_mut().and_then(|theirs| theirs.remove("sent")) {
      Some(Value::Object(sent)) if !sent.is_empty() => sent,
      _ => return Ok(theirs),
    };
    let mut all = if let Value::Object(all) = state.take() { all } else { Map::new() };
    if let Some(Value::Object(own)) = all.get_mut("sent") {
      own.extend(sent);
    } else {
      all.insert("sent".to_owned(), sent.into());
    }
    *state = all.into();
    sent::joins(&self.file("sent"), &other.file("sent"))?;
    for (one, text) in [(self, &*state), (other, &theirs)] {
      files::keep(&one.state.path, STATE, "", text.to_string().as_bytes()).map_err(Fault::at(&one.state.path))?;
    }
    Ok(theirs)
  }

  /// Let go of it for the build that takes the place of this process. Its number stands at the start, wherever the last read of the file ended.
  pub(super) fn leave(&self) -> Result<()> {
    self.lock.write_all_at(getpid().to_string().as_bytes(), 0).map_err(Fault::at(&self.folder))
  }

  /// The file of its state, `window`, or of what went out from here in the name of the person, `sent`.
  pub(super) fn file(&self, what: &str) -> PathBuf {
    self.folder.join(format!("{what}.{}.json", self.name))
  }

  fn read(&self) -> Result<Value> {
    state_of(&self.state.path)
  }
}

/// The agent on which the window of a slot was opened.
fn of(name: &str) -> &str {
  name.rsplit_once('@').map_or("", |(agent, _)| agent)
}

/// The state that a window kept. It is never null, so a file that stood there and gives nothing was torn. The widgets tell their person of it.
fn state_of(path: &Path) -> Result<Value> {
  let stood = path.exists();
  read(path, STATE).map(|state: Value| if stood && state.is_null() { json!({"torn": path}) } else { state })
}

/// What a window kept in a file of its own, or nothing when none stands there. A file of something else is set aside. One that the disk does not give
/// is an error, since the next write would take its place.
pub(super) fn read<T: DeserializeOwned + Default>(path: &Path, kind: Kind) -> Result<T> {
  let Some(kept) = files::kept(path, kind).map_err(Fault::at(path))? else { return Ok(T::default()) };
  serde_json::from_reader(BufReader::new(kept.file())).or_else(|why| {
    if why.is_io() {
      return Err(Fault::at(path)(why));
    }
    files::aside(path).map(|_| T::default()).map_err(Fault::at(path))
  })
}
