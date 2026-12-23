//! The files that furb makes for itself alone: how one says what it is, and what happens to another file in its place.

use crate::files::{Kept, Kind, whole::{aside, replace}};
use std::{fs, io::{self, Read as _}, path::Path};

/// The first line of a file is never longer than this.
const LINE: u64 = 80;

/// How the first line of each file of a kind begins, whatever its version.
fn mark(kind: Kind) -> String {
  format!("furb {} ", kind.name)
}

fn head(kind: Kind, size: usize) -> String {
  format!("{}{} {size}\n", mark(kind), kind.version)
}

pub(crate) fn kept(path: &Path, kind: Kind) -> io::Result<Kept> {
  let mut all = match fs::read(path) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(Kept::Nothing),
    all => all?,
  };
  if let Some(end) = all.iter().position(|byte| *byte == b'\n') {
    let text = all.split_off(end + 1);
    if all == head(kind, text.len()).as_bytes() {
      return Ok(Kept::Whole(text));
    }
  }
  aside(path).map(Kept::Aside)
}

pub(crate) fn keep(path: &Path, kind: Kind, text: &[u8]) -> io::Result<()> {
  let mut old = Vec::new();
  match fs::File::open(path).and_then(|file| file.take(LINE).read_to_end(&mut old)) {
    Ok(_) if !old.starts_with(mark(kind).as_bytes()) => { aside(path)?; }
    Err(why) if why.kind() != io::ErrorKind::NotFound => return Err(why),
    _ => {}
  }
  replace(path, &[head(kind, text.len()).as_bytes(), text].concat())
}
