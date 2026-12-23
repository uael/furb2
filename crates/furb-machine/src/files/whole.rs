//! Texts as a whole: how one takes the place of another, and what tells two of them apart.
//!
//! A file is written beside its place, synced, and then renamed into it, which the system does at once.

use rustix::{fs::{CWD, RenameFlags, renameat_with}, io::Errno};
use sha2::{Digest as _, Sha256};
use std::{fmt, fs, io::{self, Write as _}, path::{Path, PathBuf}, process};

pub(crate) fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  let (path, new) = beside(path, &process::id().to_string())?;
  lay(&path, &new, text)?;
  fs::rename(&new, &path)?;
  synced(&path)
}

/// Puts a text in the place of the one with the digest `before`, or where no file stands. When something else stands there, it stays, and
/// this gives false.
///
/// The two files change places in one step, and only then is it read what stood there. So no edit of another falls between a look and the
/// write: it is found in the file beside, and goes back.
pub(crate) fn put(path: &Path, text: &[u8], before: Option<&str>, after: &str) -> io::Result<bool> {
  let (path, new) = beside(path, after)?;
  lay(&path, &new, text)?;
  let Some(before) = before else {
    let done = match renameat_with(CWD, &new, CWD, &path, RenameFlags::NOREPLACE) {
      Err(why) if lacks(why) && !path.exists() => fs::rename(&new, &path).map(|()| true),
      Ok(()) => Ok(true),
      Err(why) if lacks(why) || why == Errno::EXIST => fs::remove_file(&new).map(|()| false),
      Err(why) => Err(why.into()),
    };
    synced(&path)?;
    return done;
  };
  match exchange(&new, &path) {
    Ok(()) => {}
    Err(why) if lacks(why) && held(&path)? == before => {
      fs::rename(&new, &path)?;
      synced(&path)?;
      return Ok(true);
    }
    Err(why) if lacks(why) || why == Errno::NOENT => return fs::remove_file(&new).map(|()| false),
    Err(why) => return Err(why.into()),
  }
  let was = held(&new)?;
  let done = was == before;
  if !done {
    back(&path, &new, after.to_owned(), was)?;
  }
  fs::remove_file(&new)?;
  synced(&path)?;
  Ok(done)
}

/// Clears what a kill in the middle of [`put`] left beside a file. A text of someone else that had just been taken out goes back.
pub(crate) fn cleared(path: &Path, before: Option<&str>, after: &str) -> io::Result<()> {
  let (path, new) = beside(path, after)?;
  if !new.exists() {
    return Ok(());
  }
  let was = held(&new)?;
  // Beside the old text stands the new one, or the part of it that was written before the kill.
  if before.is_some_and(|before| before != was) && was != after && held(&path).is_ok_and(|now| now == after) {
    back(&path, &new, after.to_owned(), was)?;
  }
  fs::remove_file(&new)
}

/// Gives a place back to the text `was`, which stands beside it. Who writes there meanwhile is newer, so his text is the one that stays.
fn back(path: &Path, new: &Path, mut placed: String, mut was: String) -> io::Result<()> {
  loop {
    match exchange(new, path) {
      Ok(()) => {}
      Err(Errno::NOENT) => return Ok(()),  // someone took the file away meanwhile
      Err(why) => return Err(why.into()),
    }
    let now = held(new)?;
    if now == placed {
      return Ok(());
    }
    (placed, was) = (was, now);
  }
}

fn exchange(new: &Path, path: &Path) -> Result<(), Errno> {
  renameat_with(CWD, new, CWD, path, RenameFlags::EXCHANGE)
}

/// Whether a disk knows no such rename.
fn lacks(why: Errno) -> bool {
  why == Errno::NOTSUP || why == Errno::INVAL || why == Errno::NOSYS
}

fn held(path: &Path) -> io::Result<String> {
  fs::read(path).map(|text| digest(&text))
}

/// The file that a path names, also through a link, and the one beside it in which a text for it is written first.
fn beside(path: &Path, mark: &str) -> io::Result<(PathBuf, PathBuf)> {
  let path = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf());
  let (Some(folder), Some(name)) = (path.parent(), path.file_name()) else { return Err(io::Error::other("no name of a file")) };
  let new = folder.join(format!(".{}.{mark:.16}.new", name.display()));
  Ok((path, new))
}

fn lay(path: &Path, new: &Path, text: &[u8]) -> io::Result<()> {
  if let Some(folder) = path.parent() {
    fs::create_dir_all(folder)?;
  }
  let mut file = fs::OpenOptions::new().write(true).create(true).truncate(true).open(new)?;
  file.write_all(text)?;
  if let Ok(old) = fs::metadata(path) {
    file.set_permissions(old.permissions())?;
  }
  file.sync_all()
}

/// A rename stands in the folder, so a loss of power can take it back until the folder is synced too.
fn synced(path: &Path) -> io::Result<()> {
  path.parent().map_or(Ok(()), |folder| fs::File::open(folder)?.sync_all())
}

pub(crate) fn digest(text: &[u8]) -> String {
  let hash = Sha256::digest(text);
  fmt::from_fn(|f| hash.iter().try_for_each(|byte| write!(f, "{byte:02x}"))).to_string()
}
