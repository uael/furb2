//! Texts as a whole: how one takes the place of another, and what tells two of them apart.
//!
//! A file is written beside its place, synced, and then renamed over it, which the system does at once.

use sha2::{Digest as _, Sha256};
use std::{fmt, fs, io::{self, Write as _}, path::Path, process};

pub(crate) fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  let path = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf());
  let (Some(folder), Some(name)) = (path.parent(), path.file_name()) else { return Err(io::Error::other("no name of a file")) };
  fs::create_dir_all(folder)?;
  let new = folder.join(format!(".{}.{}.new", name.display(), process::id()));
  let mut file = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&new)?;
  file.write_all(text)?;
  if let Ok(old) = fs::metadata(&path) {
    file.set_permissions(old.permissions())?;
  }
  file.sync_all()?;
  fs::rename(&new, &path)?;
  // The rename itself stands in the folder, so a loss of power can take it back until the folder is synced too.
  fs::File::open(folder)?.sync_all()
}

pub(crate) fn digest(text: &[u8]) -> String {
  let hash = Sha256::digest(text);
  fmt::from_fn(|f| hash.iter().try_for_each(|byte| write!(f, "{byte:02x}"))).to_string()
}
