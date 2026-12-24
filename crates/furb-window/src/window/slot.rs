//! slot: where one window keeps what its widgets keep. Each open window holds one alone by a lock, so two windows of one person have two drafts.
//! One that was opened on an agent has a slot of that agent, so neither takes the draft or the view of the other.
use super::sent;
use crate::{Fault, Result};
use furb_machine::{files::{self, Kind}, held};
use rustix::process::{Pid, getpid, test_kill_process};
use serde::de::DeserializeOwned;
use serde_json::{Map, Value};
use std::{fs, io::{BufReader, Read as _, Write as _}, path::{Path, PathBuf}, thread::{self, JoinHandle}};

const STATE: Kind = Kind { name: "window", version: 1 };

/// The lock stands beside the state, since a file that is replaced can hold none.
pub(super) struct Slot {
  name: String,
  folder: PathBuf,
  lock: fs::File,
  /// This process left it as the build before.
  pub(super) mine: bool,
  /// The state that is on its way to the disk.
  writes: Option<JoinHandle<Result<()>>>,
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
  fn take(folder: &Path, name: &str) -> Option<Self> {
    let mut lock = held(&folder.join(format!("window.{name}.lock"))).ok()??;
    let mut left = String::new();
    lock.read_to_string(&mut left).ok()?;
    let left = left.parse().ok().and_then(Pid::from_raw);
    let mine = left == Some(getpid());
    let comes = !mine && left.is_some_and(|pid| test_kill_process(pid).is_ok());
    (!comes).then(|| Self { name: name.to_owned(), folder: folder.to_owned(), lock, mine, writes: None })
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
      let name = one.file_name().to_str()?.strip_prefix("window.")?.strip_suffix(".json")?.to_owned();
      Some((of(&name) == agent, one.metadata().and_then(|file| file.modified()).ok(), name))
    }).collect();
    names.sort_unstable_by(|one, two| two.cmp(one));
    let mut free: Vec<Self> = names.iter().filter_map(|(.., name)| Self::take(folder, name)).collect();
    let own = free.iter().position(|one| one.mine).or_else(|| free.iter().position(|one| of(&one.name) == agent));
    let slot = if let Some(own) = own { free.remove(own) } else {
      let new = (1..=names.len() + 64).find_map(|n| Self::take(folder, &if agent.is_empty() { n.to_string() } else { format!("{agent}@{n}") }));
      new.ok_or_else(|| Fault(format!("no window can keep its draft in {}", folder.display())))?
    };
    let mut state = match names.first() {
      Some((.., name)) if own.is_none() => read(&folder.join(format!("window.{name}.json")), STATE),
      _ => slot.read(),
    };
    if own.is_none() && let Some(all) = state.as_object_mut() {
      all.retain(|name, _| !matches!(name.as_str(), "draft" | "sent" | "places" | "panels" | "form" | "held"));
    }
    for other in &free {
      slot.sends_for(other, &mut state)?;
    }
    slot.lock.set_len(0).map_err(Fault::at(folder))?;
    Ok(Found { others: free.iter().map(Self::read).collect(), slot, state })
  }

  /// Take over what the window of another slot never sent. A kill between the two writes leaves an event twice, and its key makes it count once.
  fn sends_for(&self, other: &Self, state: &mut Value) -> Result<()> {
    let mut theirs = other.read();
    let Some(Value::Object(sent)) = theirs.as_object_mut().and_then(|theirs| theirs.remove("sent")) else { return Ok(()) };
    if sent.is_empty() {
      return Ok(());
    }
    let mut all = if let Value::Object(all) = state.take() { all } else { Map::new() };
    if let Some(Value::Object(own)) = all.get_mut("sent") {
      own.extend(sent);
    } else {
      all.insert("sent".to_owned(), sent.into());
    }
    *state = all.into();
    sent::joins(&self.file("sent"), &other.file("sent"))?;
    self.write(&state.to_string())?;
    other.write(&theirs.to_string())
  }

  /// Let go of it for the build that takes the place of this process.
  pub(super) fn leave(mut self) -> Result<()> {
    write!(self.lock, "{}", getpid()).map_err(Fault::at(&self.folder))
  }

  /// The file of its state, `window`, or of what went out from here in the name of the person, `sent`.
  pub(super) fn file(&self, what: &str) -> PathBuf {
    self.folder.join(format!("{what}.{}.json", self.name))
  }

  /// A folder of its own beside those files.
  pub(super) fn folder(&self, what: &str) -> PathBuf {
    self.folder.join(format!("window.{}.{what}", self.name))
  }

  fn read(&self) -> Value {
    read(&self.file("window"), STATE)
  }

  pub(super) fn write(&self, state: &str) -> Result<()> {
    keep(&self.file("window"), state)
  }

  /// Write it beside the window, since a disk that is busy takes as long as some frames. While the one before is on its way it begins none, and says so.
  #[expect(clippy::disallowed_methods, reason = "the next one, and the end of the window, wait for it")]
  pub(super) fn begins(&mut self, state: &str) -> Result<bool> {
    if self.writes.as_ref().is_some_and(|one| !one.is_finished()) {
      return Ok(false);
    }
    self.ends()?;
    let (path, state) = (self.file("window"), state.to_owned());
    self.writes = Some(thread::spawn(move || keep(&path, &state)));
    Ok(true)
  }

  /// Wait until what is on its way stands on the disk.
  pub(super) fn ends(&mut self) -> Result<()> {
    self.writes.take().and_then(|one| one.join().ok()).unwrap_or(Ok(()))
  }
}

fn keep(path: &Path, state: &str) -> Result<()> {
  files::keep(path, STATE, "", state.as_bytes()).map_err(Fault::at(path))
}

/// The agent on which the window of a slot was opened.
fn of(name: &str) -> &str {
  name.rsplit_once('@').map_or("", |(agent, _)| agent)
}

/// What a window kept in a file of its own, or nothing when none stands there. A file of something else is set aside.
pub(super) fn read<T: DeserializeOwned + Default>(path: &Path, kind: Kind) -> T {
  files::kept(path, kind).ok().flatten().and_then(|kept| serde_json::from_reader(BufReader::new(kept.file())).ok()).unwrap_or_default()
}
