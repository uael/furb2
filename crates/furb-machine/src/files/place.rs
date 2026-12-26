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

/// The paths that a pattern names, in order. A star fits any part of one name, but no hidden name that it does not spell.
/// One that goes up with `../` names each path by its real place, and nothing above the root.
pub(crate) fn named(places: &Places, cwd: &str, pattern: &str) -> Vec<String> {
  let (root, pattern) = pattern.strip_prefix("furb://").map_or(("", pattern), |rest| ("furb://", rest));
  let up = pattern.split('/').take_while(|part| *part == "..").count();
  let mut found = vec![match real(places, cwd, root).ancestors().nth(up) {
    _ if up == 0 => root.to_owned(),
    Some(top) => short(&places.home, top).trim_end_matches('/').to_owned() + "/",
    None => return Vec::new(),
  }];
  let mut parts = pattern.split('/').skip(up).peekable();
  while let Some(part) = parts.next() {
    let end = if parts.peek().is_some() { "/" } else { "" };
    found = if part.contains('*') {
      found.iter().flat_map(|base| names(&real(places, cwd, base)).unwrap_or_default().into_iter().filter(|name| fits(name, part)).map(move |name| format!("{base}{name}{end}"))).collect()
    } else {
      found.into_iter().map(|base| format!("{base}{part}{end}")).collect()
    };
  }
  found
}

pub(crate) fn names(folder: &Path) -> io::Result<Vec<String>> {
  let mut names = fs::read_dir(folder)?.filter_map(|one| one.map(|one| one.file_name().into_string().ok()).transpose()).collect::<io::Result<Vec<_>>>()?;
  names.sort_unstable();
  Ok(names)
}

fn fits(name: &str, pattern: &str) -> bool {
  if name.starts_with('.') && !pattern.starts_with('.') {
    return false;
  }
  let Some((head, rest)) = pattern.split_once('*') else { return name == pattern };
  let (middle, end) = rest.rsplit_once('*').unwrap_or(("", rest));
  // The first place that fits each piece leaves the most for those after it, so none is tried twice.
  let last = middle.split('*').try_fold(name.strip_prefix(head), |tail, piece| Some(tail?.split_once(piece).map(|(_, after)| after)));
  last.flatten().is_some_and(|tail| tail.ends_with(end))
}
