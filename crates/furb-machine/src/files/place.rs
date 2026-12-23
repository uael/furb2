//! Where a path of an agent is on the disk.

use crate::files::Places;
use std::{fs, path::{Path, PathBuf}};

pub(crate) fn real(places: &Places, cwd: &str, path: &str) -> PathBuf {
  if let Some(rest) = path.strip_prefix("furb:") {
    places.furb.join(rest)
  } else if let Some(rest) = path.strip_prefix("$FURB_HOME/") {
    places.kept.join(rest)
  } else if path == "~" {
    places.home.clone()
  } else if let Some(rest) = path.strip_prefix("~/") {
    places.home.join(rest)
  } else if cwd == "." || cwd.is_empty() {
    places.folder.join(path)
  } else {
    real(places, ".", cwd).join(path)
  }
}

/// The paths that a pattern names, in order. A star fits any part of one name, but no hidden name that it does not spell.
pub(crate) fn named(places: &Places, cwd: &str, pattern: &str) -> Vec<String> {
  let mut found = vec![String::new()];
  let mut parts = pattern.split('/').peekable();
  while let Some(part) = parts.next() {
    let end = if parts.peek().is_some() { "/" } else { "" };
    found = if part.contains('*') {
      found.iter().flat_map(|base| names(&real(places, cwd, base)).into_iter().filter(|name| fits(name, part)).map(move |name| format!("{base}{name}{end}"))).collect()
    } else {
      found.into_iter().map(|base| format!("{base}{part}{end}")).collect()
    };
  }
  found
}

pub(crate) fn names(folder: &Path) -> Vec<String> {
  let mut names: Vec<String> = fs::read_dir(folder).into_iter().flatten().flatten().filter_map(|one| one.file_name().into_string().ok()).collect();
  names.sort_unstable();
  names
}

fn fits(name: &str, pattern: &str) -> bool {
  if name.starts_with('.') && !pattern.starts_with('.') {
    return false;
  }
  starred(name, pattern)
}

fn starred(name: &str, pattern: &str) -> bool {
  match pattern.split_once('*') {
    None => name == pattern,
    Some((head, rest)) => name.strip_prefix(head).is_some_and(|tail| (0..=tail.len()).any(|at| tail.get(at..).is_some_and(|tail| starred(tail, rest)))),
  }
}

pub(crate) fn identity(real: &Path) -> String {
  let new = || Some(fs::canonicalize(real.parent()?).ok()?.join(real.file_name()?));
  fs::canonicalize(real).ok().or_else(new).unwrap_or_else(|| real.to_path_buf()).display().to_string().to_lowercase()
}
