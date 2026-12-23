//! disk: what a session needs of the disk under it: the files that it opened, still at their place, and room to keep what follows.
use super::Session;
use crate::{Fault, Result};
use furb_machine::files;
use std::{fs, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}};

/// With less room than this no event is taken: what follows from one could not be kept.
const ROOM: u64 = 64 << 20;

/// A file by its number on the disk, which another file at the same path does not have.
type Number = (u64, u64);

pub(crate) struct Disk {
  held: Vec<(PathBuf, Number)>,
  /// Why no event is taken now.
  pub(crate) full: Option<String>,
}

fn number(path: &Path) -> Option<Number> {
  fs::metadata(path).ok().map(|one| (one.dev(), one.ino()))
}

impl Disk {
  /// The files that say whose session this is, as they stand once its lock is held and its log is open.
  pub(crate) fn new(folder: &Path) -> Self {
    let held = ["lock", "log"].map(|name| folder.join(name)).into_iter().filter_map(|path| Some((number(&path)?, path))).map(|(number, path)| (path, number));
    Self { held: held.collect(), full: None }
  }

  /// A file that was moved away or deleted still takes each write, and nobody finds there what was said. So a session ends then.
  pub(crate) fn stands(&self) -> Result<()> {
    self.held.iter().find(|(path, was)| number(path) != Some(*was)).map_or(Ok(()), |(path, _)| {
      Err(Fault::Refused(format!("{} is no longer the file that this daemon opened: the folder of the session was moved, deleted or replaced, so the daemon ends", path.display())))
    })
  }
}

impl Session {
  /// Look whether the session can go on.
  pub(super) fn check(&mut self) -> Result<()> {
    self.disk.stands()?;
    let room = files::room(&self.folder).map_err(Fault::at(&self.folder))?;
    self.disk.full = (room < ROOM).then(|| format!("the disk of {} has less than {} MB left, so nothing more can be kept. It goes on by itself once there is room", self.folder.display(), ROOM >> 20));
    if let Some(why) = self.disk.full.clone() {
      for agent in self.agents.keys().cloned().collect::<Vec<_>>() {
        self.refuse(&agent, &why);
      }
    }
    Ok(())
  }
}
