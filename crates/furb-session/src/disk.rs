//! disk: what a session needs of the disk under it: the files that it opened, still at their place, and room to keep what follows.
use crate::{Fault, Result};
use furb_machine::files;
use std::{fs, io::{self, Write as _}, os::unix::fs::MetadataExt as _, path::{Path, PathBuf}};

/// With less room than this no event is taken: what follows from one could not be kept.
const ROOM: u64 = 64 << 20;

/// An open file, with its number on the disk, which another file at the same path does not have.
pub(crate) struct Held(PathBuf, Option<(u64, u64)>);

fn number(path: &Path) -> Option<(u64, u64)> {
  fs::metadata(path).ok().map(|one| (one.dev(), one.ino()))
}

impl Held {
  pub(crate) fn new(path: PathBuf) -> Self {
    let number = number(&path);
    Self(path, number)
  }

  /// A file that was moved away or deleted still takes each write, and nobody finds there what was said. So a session ends then.
  pub(crate) fn stands(&self) -> Result<()> {
    if self.1.is_none() || number(&self.0) == self.1 {
      return Ok(());
    }
    Err(Fault::Refused(format!("{} is no longer the file that this daemon opened: the folder of the session was moved, deleted or replaced, so the daemon ends", self.0.display())))
  }
}

/// Say in the log of the daemon what failed, where all goes on without it.
pub(crate) fn note(what: &str) {
  // With no stderr nobody is there to be told.
  if writeln!(io::stderr(), "furb: {what}").is_err() {}
}

/// Why no event is taken now, when the disk has no room.
pub(crate) fn full(folder: &Path) -> Result<Option<String>> {
  let room = files::room(folder).map_err(Fault::at(folder))?;
  Ok((room < ROOM).then(|| format!("the disk of {} has less than {} MB left, so nothing more can be kept. It goes on by itself once there is room", folder.display(), ROOM >> 20)))
}
