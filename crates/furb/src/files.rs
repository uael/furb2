//! files: what a mind does with files. Each function takes values and blocks, so it runs on a thread of the pool, and gives a value
//! or why not, in words that the program of the mind reads.
use crate::log::digest;
use serde_json::{Value, json};
use std::{collections::HashMap, fmt::Display, fs, io::{self, Write as _}, path::{Path, PathBuf}, process};

/// A file larger than this enters no heap.
const MOST: u64 = 4 << 20;

pub(crate) type Answer<T> = Result<T, String>;

/// Where a path can begin: the folder of the session, the home of the person, and what furb is made of.
#[derive(Clone, Debug)]
pub(crate) struct Places {
  pub(crate) folder: PathBuf,
  pub(crate) home: PathBuf,
  pub(crate) furb: PathBuf,
}

/// A value for the mind, with the digest of each text that it now knows.
#[derive(Debug)]
pub(crate) struct Got {
  pub(crate) value: Value,
  pub(crate) seen: Vec<(String, String)>,
}

/// A change of one file, known whole before anything is written.
#[derive(Debug)]
pub(crate) struct Change {
  pub(crate) path: PathBuf,
  /// The digest of the text that stands there now, or nothing when no file does.
  pub(crate) before: Option<String>,
  pub(crate) after: String,
  text: String,
}

impl Places {
  pub(crate) fn real(&self, cwd: &str, path: &str) -> PathBuf {
    if let Some(rest) = path.strip_prefix("furb:") {
      self.furb.join(rest)
    } else if path == "~" {
      self.home.clone()
    } else if let Some(rest) = path.strip_prefix("~/") {
      self.home.join(rest)
    } else if cwd == "." || cwd.is_empty() {
      self.folder.join(path)
    } else {
      self.real(".", cwd).join(path)
    }
  }

  /// The paths that a pattern names, in order. A star fits any part of one name, but no hidden name that it does not spell.
  fn named(&self, cwd: &str, pattern: &str) -> Vec<String> {
    let mut found = vec![String::new()];
    let mut parts = pattern.split('/').peekable();
    while let Some(part) = parts.next() {
      let end = if parts.peek().is_some() { "/" } else { "" };
      found = if part.contains('*') {
        found.iter().flat_map(|base| names(&self.real(cwd, base)).into_iter().filter(|name| fits(name, part)).map(move |name| format!("{base}{name}{end}"))).collect()
      } else {
        found.into_iter().map(|base| format!("{base}{part}{end}")).collect()
      };
    }
    found
  }
}

fn names(folder: &Path) -> Vec<String> {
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

/// The text of a file, or nothing when no file stands there.
fn text(real: &Path) -> Answer<Option<String>> {
  let size = match fs::metadata(real) {
    Ok(found) => found.len(),
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    Err(why) => return Err(why.to_string()),
  };
  if size > MOST {
    return Err(format!("it holds {size} bytes, and at most {MOST} enter a mind: take the part that you need with bash"));
  }
  let bytes = fs::read(real).map_err(|why| why.to_string())?;
  String::from_utf8(bytes).map(Some).map_err(|why| format!("it is no text: {why}"))
}

fn of(path: &str) -> impl Fn(String) -> String {
  move |why| format!("{path}: {why}")
}

pub(crate) fn read(places: &Places, path: &str, cwd: &str) -> Answer<Got> {
  let real = places.real(cwd, path);
  if real.is_dir() {
    let list: Vec<String> = names(&real).into_iter().map(|name| if real.join(&name).is_dir() { name + "/" } else { name }).collect();
    return Ok(Got { value: json!(list.join("\n")), seen: Vec::new() });
  }
  let text = text(&real).map_err(of(path))?.ok_or_else(|| format!("{path}: no file stands there"))?;
  let seen = vec![(real.display().to_string(), digest(text.as_bytes()))];
  Ok(Got { value: json!(text), seen })
}

/// The files that stand at these patterns and that differ from the digests in `known`.
pub(crate) fn files(places: &Places, patterns: &[String], known: &HashMap<String, String>, most: usize, cwd: &str) -> Got {
  let (mut value, mut seen) = (Vec::new(), Vec::new());
  for path in patterns.iter().flat_map(|pattern| places.named(cwd, pattern)) {
    let real = places.real(cwd, &path);
    let Ok(Some(text)) = text(&real) else { continue };
    let now = digest(text.as_bytes());
    if known.get(&path) == Some(&now) {
      continue;
    }
    let part = if most == 0 { text } else { text.chars().take(most).collect() };
    value.push(json!([path, part]));
    seen.push((real.display().to_string(), now));
  }
  Got { value: json!(value), seen }
}

/// A file as a whole. It must be new, or stand as the mind last saw it.
pub(crate) fn write(places: &Places, path: &str, new: String, cwd: &str, seen: impl FnOnce(&str) -> Option<String>) -> Answer<Change> {
  let real = places.real(cwd, path);
  let before = text(&real).map_err(of(path))?.map(|text| digest(text.as_bytes()));
  if let Some(now) = &before {
    match seen(&real.display().to_string()) {
      None => return Err(format!("{path} stands already, and you never read it: read it first, or change it with edit()")),
      Some(old) if old != *now => return Err(format!("{path} changed since you last saw it: read it again")),
      Some(_) => {}
    }
  }
  Ok(Change { path: real, before, after: digest(new.as_bytes()), text: new })
}

pub(crate) fn edit(places: &Places, path: &str, pairs: &[(String, String)], cwd: &str) -> Answer<Change> {
  let real = places.real(cwd, path);
  let old = text(&real).map_err(of(path))?.ok_or_else(|| format!("{path}: no file stands there"))?;
  let mut text = old.clone();
  for (from, to) in pairs {
    match text.matches(from.as_str()).count() {
      1 => text = text.replacen(from.as_str(), to, 1),
      many => return Err(format!("{path}: this stands there {many} times and not once, so nothing changed: {from:.300}")),
    }
  }
  Ok(Change { path: real, before: Some(digest(old.as_bytes())), after: digest(text.as_bytes()), text })
}

impl Change {
  pub(crate) fn make(&self) -> Answer<Got> {
    let path = self.path.display().to_string();
    replace(&self.path, self.text.as_bytes()).map_err(|why| format!("{path}: {why}"))?;
    Ok(self.made())
  }

  pub(crate) fn made(&self) -> Got {
    Got { value: json!(self.text.len()), seen: vec![(self.path.display().to_string(), self.after.clone())] }
  }
}

/// What a kill left of a change: whether it stands. Another text than both says that someone else wrote since.
pub(crate) fn stands(path: &Path, before: Option<&str>, after: &str) -> Answer<bool> {
  let now = text(path)?.map(|text| digest(text.as_bytes()));
  if now.as_deref() == Some(after) {
    Ok(true)
  } else if now.as_deref() == before {
    Ok(false)
  } else {
    Err(format!("{}: furb was killed while it wrote this file, and another text stands there now: read it again", path.display()))
  }
}

fn whole(what: impl Display) -> io::Error {
  io::Error::other(what.to_string())
}

/// Put a text in the place of a file, whole or not at all.
pub(crate) fn replace(path: &Path, text: &[u8]) -> io::Result<()> {
  let path = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf());
  let (Some(folder), Some(name)) = (path.parent(), path.file_name()) else { return Err(whole("no name of a file")) };
  fs::create_dir_all(folder)?;
  let new = folder.join(format!(".{}.{}.new", name.display(), process::id()));
  let mut file = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&new)?;
  file.write_all(text)?;
  if let Ok(old) = fs::metadata(&path) {
    file.set_permissions(old.permissions())?;
  }
  file.sync_all()?;
  fs::rename(&new, &path)?;
  fs::File::open(folder)?.sync_all()
}
