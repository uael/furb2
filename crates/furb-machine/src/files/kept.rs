//! The files that furb makes for itself alone: how one says what it is, and what happens to another file in its place.

use crate::files::{Kept, Kind, whole::{aside, replace}};
use std::{fs, io::{self, Read as _, Seek as _, SeekFrom}, path::Path};

/// The first line of a file is never longer than this.
const LINE: u64 = 80;

fn head(kind: Kind, size: usize) -> String {
  format!("furb {} {} {size}\n", kind.name, kind.version)
}

pub(crate) fn kept(path: &Path, kind: Kind) -> io::Result<Kept> {
  let mut file = match fs::File::open(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(Kept::Nothing),
    file => file?,
  };
  let mut line = Vec::new();
  file.by_ref().take(LINE).read_to_end(&mut line)?;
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
  kept(path, kind)?;
  replace(path, &[head(kind, text.len()).as_bytes(), text].concat())
}
