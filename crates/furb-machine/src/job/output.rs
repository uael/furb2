//! What a command wrote, for a reader that takes no more than it can hold.

use std::{fs, io::{self, Read as _, Seek as _, SeekFrom, Write as _}, os::unix::fs::FileExt as _, path::Path};

/// More of an output than this enters no agent.
const MOST: u64 = 1 << 20;

pub(crate) fn output(path: &Path) -> String {
  let read = || -> io::Result<String> {
    let mut file = fs::File::open(path)?;
    let size = file.metadata()?.len();
    let mut bytes = Vec::new();
    if size <= MOST {
      file.read_to_end(&mut bytes)?;
      return Ok(String::from_utf8_lossy(&bytes).into_owned());
    }
    (&file).take(MOST / 2).read_to_end(&mut bytes)?;
    write!(bytes, "\n[{} bytes left out: all of it stands in {}]\n", size - MOST, path.display())?;
    file.seek(SeekFrom::Start(size - MOST / 2))?;
    file.take(MOST / 2).read_to_end(&mut bytes)?;
    Ok(String::from_utf8_lossy(&bytes).into_owned())
  };
  read().unwrap_or_else(|why| format!("[{}: {why}]", path.display()))
}

pub(crate) fn more(path: &Path, from: u64) -> Option<(String, u64)> {
  let mut bytes = vec![0; 64 << 10];
  let size = fs::File::open(path).ok()?.read_at(&mut bytes, from).ok()?;
  bytes.truncate(size);
  if let Err(why) = str::from_utf8(&bytes) && why.error_len().is_none() {
    bytes.truncate(why.valid_up_to());
  }
  let upto = from + u64::try_from(bytes.len()).ok()?;
  (upto > from).then(|| (String::from_utf8_lossy(&bytes).into_owned(), upto))
}
