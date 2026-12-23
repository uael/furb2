//! slot: where one window keeps what its widgets keep. Each open window holds one alone by a lock, so two windows of one person have two drafts.
use crate::{Fault, Result};
use furb_machine::{files::{self, Kind}, held};
use serde::de::DeserializeOwned;
use serde_json::{Value, json};
use std::{env, fs, io::BufReader, path::{Path, PathBuf}};

/// What names the slot of a window that goes on as a newer build.
pub(super) const SLOT: &str = "FURB_SLOT";
const STATE: Kind = Kind { name: "window", version: 1 };

/// The lock stands beside the state, since a file that is replaced can hold none.
pub(super) struct Slot {
  pub(super) name: String,
  folder: PathBuf,
  _lock: fs::File,
}

impl Slot {
  /// Take a slot that no other window holds.
  fn take(folder: &Path, name: &str) -> Option<Self> {
    let lock = held(&folder.join(format!("window.{name}.lock"))).ok()??;
    Some(Self { name: name.to_owned(), folder: folder.to_owned(), _lock: lock })
  }

  /// The slot of a window that opens, with the state that it begins with: that of the window which closed last, or a new one beside those that
  /// are open. Then those of the other windows that are closed.
  pub(super) fn open(folder: &Path) -> Result<(Self, Value, Vec<Self>)> {
    let before = env::var(SLOT).ok();
    let mut names: Vec<_> = fs::read_dir(folder).map_err(Fault::at(folder))?.flatten().filter_map(|one| {
      let name = one.file_name().to_str()?.strip_prefix("window.")?.strip_suffix(".json")?.to_owned();
      Some((before.as_ref() == Some(&name), one.metadata().and_then(|file| file.modified()).ok(), name))
    }).collect();
    names.sort_unstable_by(|one, two| two.cmp(one));
    let mut free: Vec<Self> = names.iter().filter_map(|(.., name)| Self::take(folder, name)).collect();
    if !free.is_empty() {
      let own = free.remove(0);
      let state = own.read();
      return Ok((own, state, free));
    }
    let own = (1..=names.len() + 64).find_map(|name| Self::take(folder, &name.to_string()));
    let own = own.ok_or_else(|| Fault(format!("no window can keep its draft in {}", folder.display())))?;
    let mut state = names.first().map_or(Value::Null, |(.., name)| read(&folder.join(format!("window.{name}.json")), STATE));
    if let Some(all) = state.as_object_mut() {
      all.retain(|name, _| name != "draft" && name != "sent");
    }
    Ok((own, state, free))
  }

  /// The file of its state, `window`, or of what went out from here in the name of the person, `sent`.
  pub(super) fn file(&self, what: &str) -> PathBuf {
    self.folder.join(format!("{what}.{}.json", self.name))
  }

  /// A folder of its own beside those files.
  pub(super) fn folder(&self, what: &str) -> PathBuf {
    self.folder.join(format!("window.{}.{what}", self.name))
  }

  pub(super) fn read(&self) -> Value {
    read(&self.file("window"), STATE)
  }

  pub(super) fn write(&self, state: &str) -> Result<()> {
    let path = self.file("window");
    files::keep(&path, STATE, "", state.as_bytes()).map_err(Fault::at(&path))
  }

  /// Another window holds now what this one never sent. A kill before this leaves an event twice, and its key makes it count once.
  pub(super) fn gave(&self) -> Result<()> {
    let mut state = self.read();
    match state.get_mut("sent") {
      Some(sent) if sent.as_object().is_some_and(|sent| !sent.is_empty()) => *sent = json!({}),
      _ => return Ok(()),
    }
    self.write(&state.to_string())
  }
}

/// What a window kept in a file of its own, or nothing when none stands there. A file of something else is set aside.
pub(super) fn read<T: DeserializeOwned + Default>(path: &Path, kind: Kind) -> T {
  files::kept(path, kind).ok().flatten().and_then(|kept| serde_json::from_reader(BufReader::new(kept.file)).ok()).unwrap_or_default()
}
