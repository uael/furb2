//! Where a path of an agent is on the disk.

use crate::files::Places;
use std::{fs, path::{Path, PathBuf}};

pub(crate) fn real(places: &Places, cwd: &str, path: &str) -> PathBuf {
  for (mark, root) in [("furb:", &places.furb), ("$FURB_HOME/", &places.kept), ("~/", &places.home)] {
    if let Some(rest) = path.strip_prefix(mark) {
      return root.join(rest);
    }
  }
  match (path, cwd) {
    ("~", _) => places.home.clone(),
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
  let up = pattern.split('/').take_while(|part| *part == "..").count();
  let mut found = vec![match real(places, cwd, "").ancestors().nth(up) {
    _ if up == 0 => String::new(),
    Some(top) => short(&places.home, top).trim_end_matches('/').to_owned() + "/",
    None => return Vec::new(),
  }];
  let mut parts = pattern.split('/').skip(up).peekable();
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
  (pattern.starts_with('.') || !name.starts_with('.')) && starred(name, pattern)
}

fn starred(name: &str, pattern: &str) -> bool {
  match pattern.split_once('*') {
    None => name == pattern,
    Some((head, rest)) => name.strip_prefix(head).is_some_and(|tail| (0..=tail.len()).any(|at| tail.get(at..).is_some_and(|tail| starred(tail, rest)))),
  }
}

