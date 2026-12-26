//! Where a path of an agent is on the disk.

use crate::files::Places;
use std::{fs, io, path::{Path, PathBuf}};

pub(crate) fn real(places: &Places, cwd: &str, path: &str) -> PathBuf {
  let own = places.own.as_ref().map(|own| ("$TMPDIR/", own));
  for (mark, root) in [("furb://", &places.furb), ("$FURB_ROOT/", &places.furb), ("$FURB_HOME/", &places.kept), ("~/", &places.home)].into_iter().chain(own) {
    if let Some(rest) = path.strip_prefix(mark) {
      return root.join(rest);
    }
  }
  match (path, cwd) {
    ("~", _) => places.home.clone(),
    ("$TMPDIR", _) if let Some(own) = &places.own => own.clone(),
    (_, "." | "") => places.folder.join(path),
    _ => real(places, ".", cwd).join(path),
  }
}

pub(crate) fn short(home: &Path, path: &Path) -> String {
  match path.strip_prefix(home) {
    Ok(rest) if rest.as_os_str().is_empty() => "~".to_owned(),
    Ok(rest) => format!("~/{}", rest.display()),
    Err(_) => path.display().to_string(),
  }
}

pub(crate) fn names(folder: &Path) -> io::Result<Vec<String>> {
  let mut names = fs::read_dir(folder)?.filter_map(|one| one.map(|one| one.file_name().into_string().ok()).transpose()).collect::<io::Result<Vec<_>>>()?;
  names.sort_unstable();
  Ok(names)
}
