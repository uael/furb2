//! The files that furb makes for itself alone: how one says what it is, and what happens to another file in its place.

use crate::files::{FRONT, Kept, Kind, whole::{aside, replace}};
use std::{fs, io::{self, Read as _}, path::Path};

/// The first line. Its own length depends on the kind alone, so a file can say how much follows it.
fn head(kind: Kind, size: usize) -> String {
  format!("furb {} {} {size:012}\n", kind.name, kind.version)
}

pub(crate) fn front(kind: Kind, note: &str, size: usize) -> Vec<u8> {
  let line = head(kind, FRONT + size - head(kind, 0).len());
  let mut front = format!("{line}{note}\n").into_bytes();
  assert!(front.len() <= FRONT && !note.contains('\n'), "a note is one line that fits before the text");
  front.resize(FRONT, 0);
  front
}

pub(crate) fn kept(path: &Path, kind: Kind) -> io::Result<Option<Kept>> {
  let mut file = match fs::File::open(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    file => file?,
  };
  let mut front = Vec::with_capacity(FRONT);
  file.by_ref().take(FRONT as u64).read_to_end(&mut front)?;
  let all = usize::try_from(file.metadata()?.len()).map_err(io::Error::other)?;
  let size = all.saturating_sub(FRONT);
  if size > 0 && let Some(rest) = front.strip_prefix(head(kind, all - head(kind, 0).len()).as_bytes()) {
    let note = rest.split(|byte| *byte == b'\n').next().unwrap_or_default();
    return Ok(Some(Kept { note: String::from_utf8_lossy(note).into_owned(), file, from: FRONT as u64, size }));
  }
  aside(path, path)?;
  Ok(None)
}

pub(crate) fn keep(path: &Path, kind: Kind, note: &str, text: &[u8]) -> io::Result<()> {
  kept(path, kind)?;
  replace(path, &[&front(kind, note, text.len()), text].concat())
}
