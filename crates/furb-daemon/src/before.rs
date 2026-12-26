//! The furb of before: a copy of all with which this one serves, for the day on which a newer one does not start. `furb_protocol::join` starts it then.

use furb_machine::{Fault, Result, files::{digest, there}};
use std::{fs, path::{Path, PathBuf}, time::SystemTime};

/// What furb runs with, below its folder.
const TEXTS: [&str; 4] = ["crates/furb-agent/text", "crates/furb-agent/interpreter/kernel.py", "crates/furb-client/widgets", "kits"];

/// Which file stands at a path, by its size and its time, so a build that takes its place is seen.
pub(crate) fn stamp(path: &Path) -> Option<(u64, SystemTime)> { fs::metadata(path).ok().and_then(|one| Some((one.len(), one.modified().ok()?))) }

/// Each file at or below a path, with its place in the copy.
fn below(from: PathBuf, to: PathBuf, all: &mut Vec<(PathBuf, PathBuf)>) -> Result<()> {
  if from.is_dir() {
    for one in fs::read_dir(&from).map_err(Fault::at(&from))? {
      let name = one?.file_name();
      if name != "__pycache__" {
        below(from.join(&name), to.join(&name), all)?;
      }
    }
  } else {
    all.push((from, to));
  }
  Ok(())
}

/// Copies the furb that serves into `before`, unless it stands there already or is the one that serves.
pub(crate) fn keeps(home: &Path, root: &Path, program: &Path, interpreter: &Path) -> Result<()> {
  let (before, new, old) = (home.join("before"), home.join("before.new"), home.join("before.old"));
  if fs::canonicalize(&before).is_ok_and(|before| root.starts_with(before)) {
    return Ok(());
  }
  let mut all = vec![(program.to_owned(), "furb".into())];
  for text in TEXTS {
    below(root.join(text), text.into(), &mut all)?;
  }
  all.extend(["interpreter.wasm", "library.json"].map(|name| (interpreter.join(name), Path::new("interpreter").join(name))));
  let mark: Vec<String> = all.iter().map(|(from, to)| format!("{} {:?}", to.display(), stamp(from))).collect();
  let mark = digest(mark.join("\n").as_bytes());
  if fs::read_to_string(before.join("mark")).is_ok_and(|was| was == mark) {
    return Ok(());
  }
  there(fs::remove_dir_all(&new)).map_err(Fault::at(&new))?;
  for (from, to) in all {
    let to = new.join(to);
    if let Some(folder) = to.parent() {
      fs::create_dir_all(folder).map_err(Fault::at(folder))?;
    }
    fs::copy(&from, &to).map_err(Fault::at(&from))?;
  }
  fs::write(new.join("mark"), mark).map_err(Fault::at(&new))?;
  there(fs::remove_dir_all(&old)).map_err(Fault::at(&old))?;
  there(fs::rename(&before, &old)).map_err(Fault::at(&before))?;
  fs::rename(&new, &before).map_err(Fault::at(&new))?;
  there(fs::remove_dir_all(&old)).map(drop).map_err(Fault::at(&old))
}
