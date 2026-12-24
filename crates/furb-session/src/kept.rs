//! kept: each furb that opened a session well, whole in a folder of its own below the home. When a newer one does not work, a person goes back to one
//! of these. It is a copy, since a landing or an install takes the folder of the one before away. A furb that is built in its repository is none of them.
use crate::{Fault, Result, build};
use furb_machine::{held, now};
use std::{fs, io, path::{Path, PathBuf}, time::{Duration, SystemTime, UNIX_EPOCH}};

const KEPT: &str = "furbs";
const PARTS: [&str; 5] = ["crates/furb-agent/interpreter", "crates/furb-agent/text", "crates/furb-window/widgets", "furb", "kits"];
/// So many stay: the one of now, and the one to go back to.
const STAY: usize = 2;

/// Each file of a furb, by its path in that folder, and a name that another furb does not have.
fn look(root: &Path) -> io::Result<(Vec<PathBuf>, String)> {
  let (mut files, mut open) = (Vec::new(), PARTS.map(PathBuf::from).to_vec());
  let (mut size, mut last) = (0, UNIX_EPOCH);
  while let Some(one) = open.pop() {
    let at = root.join(&one);
    let about = fs::metadata(&at)?;
    if about.is_dir() {
      for inner in fs::read_dir(&at)? {
        let name = inner?.file_name();
        // Python writes it beside a program that runs, so the same furb would have another name a moment later.
        if name != "__pycache__" {
          open.push(one.join(name));
        }
      }
    } else {
      (size, last) = (size + about.len(), last.max(about.modified()?));
      files.push(one);
    }
  }
  let name = format!("{:x}-{size:x}-{}", last.duration_since(UNIX_EPOCH).map_err(io::Error::other)?.as_nanos(), files.len());
  Ok((files, name))
}

/// The furbs that stand here, the newest first.
fn all(at: &Path) -> io::Result<Vec<PathBuf>> {
  let found = match fs::read_dir(at) {
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(Vec::new()),
    found => found?,
  };
  let mut all = Vec::<(SystemTime, PathBuf)>::new();
  for one in found {
    let one = one?;
    let about = one.metadata()?;
    if about.is_dir() && !one.file_name().as_encoded_bytes().starts_with(b".") {
      all.push((about.modified()?, one.path()));
    }
  }
  all.sort_by(|one, other| other.cmp(one));
  Ok(all.into_iter().map(|(_, path)| path).collect())
}

/// Keep the furb in `root`, whose program is `program`.
pub(crate) fn keep(home: &Path, root: &Path, program: &Path) -> io::Result<()> {
  let (root, program) = (&*fs::canonicalize(root)?, fs::canonicalize(program)?);
  if program != root.join("furb") || !PARTS.iter().all(|part| root.join(part).exists()) {
    return Ok(());
  }
  let at = home.join(KEPT);
  fs::create_dir_all(&at)?;
  let at = fs::canonicalize(at)?;
  // One session at a time, and another one that keeps right now keeps the same furb.
  let (false, Some(_lock)) = (root.starts_with(&at), held(&at.join("lock"))?) else { return Ok(()) };
  let (files, name) = look(root)?;
  let whole = at.join(name);
  if whole.exists() {
    return Ok(());
  }
  let new = at.join(".new");
  if new.exists() {
    fs::remove_dir_all(&new)?;
  }
  for file in &files {
    let to = new.join(file);
    fs::create_dir_all(to.parent().unwrap_or(&new))?;
    fs::copy(root.join(file), to)?;
  }
  // A landing that changes no Rust brings the same program, and a build is known by the time of its file: this one is another.
  fs::File::open(new.join("furb"))?.set_modified(UNIX_EPOCH + Duration::from_secs_f64(now()))?;
  fs::rename(&new, &whole)?;
  // A session that went back runs in the folder that its note names.
  let mut used = Vec::new();
  for session in fs::read_dir(home.join("sessions"))? {
    used.push(build::root(&session?.path()));
  }
  all(&at)?.iter().skip(STAY).filter(|one| !used.contains(one)).try_for_each(fs::remove_dir_all)
}

/// The newest of them that is another furb than the one in `root`.
pub(crate) fn before(home: &Path, root: &Path) -> Result<Option<PathBuf>> {
  let at = home.join(KEPT);
  let Ok(at) = fs::canonicalize(&at) else { return Ok(None) };
  let (root, now) = (fs::canonicalize(root).map_err(Fault::at(root))?, look(root).map(|(_, name)| at.join(name)).ok());
  Ok(all(&at).map_err(Fault::at(&at))?.into_iter().find(|one| *one != root && Some(one) != now.as_ref()))
}

/// Whether a furb is one of these.
pub(crate) fn holds(home: &Path, root: &Path) -> bool {
  fs::canonicalize(home.join(KEPT)).is_ok_and(|at| root.starts_with(at))
}
