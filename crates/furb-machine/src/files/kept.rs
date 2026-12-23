//! The files that furb makes for itself alone: how one says what it is, and what happens to another file in its place.

use crate::files::{Kept, Kind, whole::{aside, replace}};
use std::{fs, io::{self, Read as _, Seek as _, SeekFrom}, path::Path};

/// The first line of a file is never longer than this.
const LINE: u64 = 80;

/// How the first line of each file of a kind begins, whatever its version.
fn mark(kind: Kind) -> String {
  format!("furb {} ", kind.name)
}

fn head(kind: Kind, size: usize) -> String {
  format!("{}{} {size}\n", mark(kind), kind.version)
}

/// A file and how it begins, or nothing where none stands.
fn begins(path: &Path) -> io::Result<Option<(fs::File, Vec<u8>)>> {
  let mut file = match fs::File::open(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    file => file?,
  };
  let mut line = Vec::new();
  file.by_ref().take(LINE).read_to_end(&mut line)?;
  Ok(Some((file, line)))
}

pub(crate) fn kept(path: &Path, kind: Kind) -> io::Result<Kept> {
  let Some((mut file, line)) = begins(path)? else { return Ok(Kept::Nothing) };
  if let Some(end) = line.iter().position(|byte| *byte == b'\n') {
    let long = usize::try_from(file.metadata()?.len()).map_err(io::Error::other)?.saturating_sub(end + 1);
    if line.starts_with(head(kind, long).as_bytes()) {
      file.seek(SeekFrom::Start(end as u64 + 1))?;
      return Ok(Kept::Whole(file, long));
    }
  }
  aside(path).map(Kept::Aside)
}

pub(crate) fn keep(path: &Path, kind: Kind, text: &[u8]) -> io::Result<()> {
  if begins(path)?.is_some_and(|(_, line)| !line.starts_with(mark(kind).as_bytes())) {
    aside(path)?;
  }
  replace(path, &[head(kind, text.len()).as_bytes(), text].concat())
}
