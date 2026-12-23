//! The files that furb makes for itself alone: how one says what it is, and what happens to another file in its place.

use crate::files::{FRONT, Kept, Kind, whole::{aside, replace}};
use std::{fs, io::{self, Read as _}, path::Path};

/// How the first line of each file of a kind begins, whatever its version.
fn mark(kind: Kind) -> String {
  format!("furb {} ", kind.name)
}

/// The first line. Its own length depends on the kind alone, so a file can say how much follows it.
fn head(kind: Kind, size: usize) -> String {
  format!("{}{} {size:012}\n", mark(kind), kind.version)
}

pub(crate) fn front(kind: Kind, note: &str, size: usize) -> Vec<u8> {
  let line = head(kind, FRONT + size - head(kind, 0).len());
  let mut front = format!("{line}{note}\n").into_bytes();
  front.resize(FRONT, 0);
  front
}

/// A file and how it begins, or nothing where none stands.
fn begins(path: &Path) -> io::Result<Option<(fs::File, Vec<u8>)>> {
  let mut file = match fs::File::open(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    file => file?,
  };
  let mut front = Vec::with_capacity(FRONT);
  file.by_ref().take(FRONT as u64).read_to_end(&mut front)?;
  Ok(Some((file, front)))
}

pub(crate) fn kept(path: &Path, kind: Kind) -> io::Result<Option<Kept>> {
  let Some((file, front)) = begins(path)? else { return Ok(None) };
  let all = usize::try_from(file.metadata()?.len()).map_err(io::Error::other)?;
  let size = all.saturating_sub(FRONT);
  if size > 0 && let Some(rest) = front.strip_prefix(head(kind, all - head(kind, 0).len()).as_bytes()) {
    let note = rest.split(|byte| *byte == b'\n').next().unwrap_or_default();
    return Ok(Some(Kept { file, note: String::from_utf8_lossy(note).into_owned(), from: FRONT as u64, size }));
  }
  aside(path)?;
  Ok(None)
}

pub(crate) fn keep(path: &Path, kind: Kind, note: &str, text: &[u8]) -> io::Result<()> {
  if begins(path)?.is_some_and(|(_, front)| !front.starts_with(mark(kind).as_bytes())) {
    aside(path)?;
  }
  replace(path, &[&front(kind, note, text.len()), text].concat())
}
