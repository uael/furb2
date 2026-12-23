//! Texts as a whole: how one takes the place of another, and what tells two of them apart.
//!
//! A file is written beside its place, synced, and then renamed into it, which the system does at once. The rename stands in the folder,
//! so the folder is synced after it, or a loss of power could take it back.

use rustix::{fs::{CWD, RenameFlags, renameat_with, statvfs}, io::Errno};
use sha2::{Digest as _, Sha256};
use std::{fmt, fs, io::{self, Write as _}, path::{Path, PathBuf}, process};

pub(crate) fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  let (path, new) = beside(path, &process::id().to_string())?;
  let turn = turn(&path)?;
  lay(&path, &new, text)?;
  fs::rename(&new, &path)?;
  turn.sync_all()
}

/// Puts a text in the place of the one with the digest `before`, or where no file stands. When something else stands there, it stays, and
/// this gives false.
///
/// The two files change places in one step, and only then is it read what stood there. So no edit of another falls between a look and the
/// write: it is found in the file beside, and goes back.
pub(crate) fn put(path: &Path, text: &[u8], before: Option<&str>, after: &str) -> io::Result<bool> {
  let (path, new) = beside(path, after)?;
  let turn = turn(&path)?;
  lay(&path, &new, text)?;
  let Some(before) = before else {
    let done = match renameat_with(CWD, &new, CWD, &path, RenameFlags::NOREPLACE) {
      Err(why) if lacks(why) && !path.exists() => fs::rename(&new, &path).map(|()| true),
      Ok(()) => Ok(true),
      Err(why) if lacks(why) || why == Errno::EXIST => fs::remove_file(&new).map(|()| false),
      Err(why) => Err(why.into()),
    };
    turn.sync_all()?;
    return done;
  };
  match exchange(&new, &path) {
    Ok(()) => {}
    Err(why) if lacks(why) && held(&path)? == before => {
      fs::rename(&new, &path)?;
      turn.sync_all()?;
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
  turn.sync_all()?;
  Ok(done)
}

/// Clears what a kill in the middle of [`put`] left beside a file. A text of someone else that had just been taken out goes back.
pub(crate) fn cleared(path: &Path, before: Option<&str>, after: &str) -> io::Result<()> {
  let (path, new) = beside(path, after)?;
  if !new.exists() {
    return Ok(());
  }
  let _turn = turn(&path)?;
  let was = match held(&new) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(()),  // another session wrote the same text, and has ended
    was => was?,
  };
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

/// Gives a file another name beside its place, one that nothing has, and says which.
pub(crate) fn aside(path: &Path) -> io::Result<PathBuf> {
  let mut n = 1;
  loop {
    let to = path.with_added_extension(format!("aside{n}"));
    match renameat_with(CWD, path, CWD, &to, RenameFlags::NOREPLACE) {
      Ok(()) => return Ok(to),
      Err(why) if lacks(why) && !to.exists() => return fs::rename(path, &to).map(|()| to),
      Err(why) if lacks(why) || why == Errno::EXIST => n += 1,
      Err(why) => return Err(why.into()),
    }
  }
}

fn exchange(new: &Path, path: &Path) -> Result<(), Errno> {
  renameat_with(CWD, new, CWD, path, RenameFlags::EXCHANGE)
}

/// Whether a disk knows no such rename, or no lock.
fn lacks(why: Errno) -> bool {
  [Errno::NOTSUP, Errno::OPNOTSUPP, Errno::INVAL, Errno::NOSYS].contains(&why)
}

/// The turn of one write among all that furb writes in a folder, in each session of this machine. It ends when the value is dropped, or
/// with the process.
///
/// The folder itself holds the lock, so each name of a file finds it and no file of a lock stays behind. A disk with no locks goes
/// without: [`put`] still finds the text of another, and only a reader can then see a text that is taken back.
fn turn(path: &Path) -> io::Result<fs::File> {
  let folder = path.parent().ok_or_else(|| io::Error::other("no name of a file"))?;
  fs::create_dir_all(folder)?;
  let turn = fs::File::open(folder)?;
  match turn.lock() {
    Err(why) if !Errno::from_io_error(&why).is_some_and(lacks) => Err(why),
    _ => Ok(turn),
  }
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
  let mut file = fs::OpenOptions::new().write(true).create(true).truncate(true).open(new)?;
  file.write_all(text)?;
  if let Ok(old) = fs::metadata(path) {
    file.set_permissions(old.permissions())?;
  }
  file.sync_all()
}

pub(crate) fn room(path: &Path) -> io::Result<u64> {
  let disk = statvfs(path)?;
  Ok(disk.f_bavail.saturating_mul(disk.f_frsize))
}

pub(crate) fn digest(text: &[u8]) -> String {
  let hash = Sha256::digest(text);
  fmt::from_fn(|f| hash.iter().try_for_each(|byte| write!(f, "{byte:02x}"))).to_string()
}
