//! The texts that go into an agent and come out of it.

use crate::files::{Outcome, Basis, Change, Got, Places, Wanted, digest, place::{named, names}, whole::{Put, Write}};
use serde_json::json;
use std::{fs, io::{self, Read as _}, path::{Path, PathBuf}};

/// A file larger than this enters no agent.
const MOST: u64 = 4 << 20;

/// The most that one look gives in all. The daemon holds it, and then once more as the JSON for its agent.
const ALL: usize = 64 << 20;

/// The text of a file, or nothing when no file stands there.
fn text(real: &Path) -> Outcome<Option<String>> {
  let size = match fs::metadata(real) {
    // A pipe gives its text once and only when somebody writes, so a read of it could wait for ever.
    Ok(found) if !found.is_file() => return Err("it is no file with a text, as a pipe or a device is none: take what it gives with bash".to_owned()),
    Ok(found) => found.len(),
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    Err(why) => return Err(why.to_string()),
  };
  let mut bytes = Vec::new();
  // It can grow after the look at its size, so the read has a bound of its own.
  if size <= MOST {
    fs::File::open(real).and_then(|file| file.take(MOST + 1).read_to_end(&mut bytes)).map_err(|why| why.to_string())?;
  }
  if size.max(bytes.len() as u64) > MOST {
    return Err(format!("it holds {} bytes, and at most {MOST} enter an agent: take the part that you need with bash", size.max(bytes.len() as u64)));
  }
  String::from_utf8(bytes).map(Some).map_err(|why| format!("it is no text: {why}"))
}

fn of(path: &str) -> impl Fn(String) -> String {
  move |why| format!("{path}: {why}")
}

/// Refuses the form of a path before `furb://`, with the one of now: a write would make a file of that name.
fn old(path: &str) -> Outcome<()> {
  match path.split_once(':') {
    Some((mark @ ("furb" | "agent"), rest)) if !rest.starts_with("//") => Err(format!("{path} is written {mark}://{rest} now")),
    _ => Ok(()),
  }
}

pub(crate) fn read(places: &Places, path: &str, cwd: &str) -> Outcome<Got> {
  old(path)?;
  let real = places.real(cwd, path);
  if real.is_dir() {
    let list: Vec<String> = names(&real).map_err(|why| of(path)(why.to_string()))?.into_iter().map(|name| if real.join(&name).is_dir() { name + "/" } else { name }).collect();
    return Ok(Got { value: json!(list.join("\n")), seen: Vec::new() });
  }
  let text = text(&real).map_err(of(path))?.ok_or_else(|| format!("{path}: no file stands there"))?;
  let seen = vec![(real.display().to_string(), digest(text.as_bytes()))];
  Ok(Got { value: json!(text), seen })
}

pub(crate) fn find(places: &Places, wanted: &Wanted) -> Outcome<Got> {
  let Wanted { patterns, known, most, cwd } = wanted;
  let (mut value, mut seen, mut size) = (Vec::new(), Vec::new(), 0);
  for path in patterns.iter().flat_map(|pattern| named(places, cwd, pattern)) {
    let real = places.real(cwd, &path);
    let Ok(Some(text)) = text(&real) else { continue };
    let now = digest(text.as_bytes());
    let whole = *most == 0 || text.chars().nth(*most).is_none();
    let part = if whole { text } else { text.chars().take(*most).collect() };
    if known.get(&path).is_some_and(|had| *had == now || !whole && *had == digest(part.as_bytes())) {
      continue;
    }
    size += part.len();
    if size > ALL {
      let (count, most) = (value.len() + 1, ALL >> 20);
      return Err(format!("the first {count} of these files hold over {most} MiB together, up to {path}. Ask for fewer at once, or for the beginning of each by most"));
    }
    // A look at a part gives no right to replace the whole.
    if whole {
      seen.push((real.display().to_string(), now));
    }
    value.push(json!([path, part]));
  }
  Ok(Got { value: json!(value), seen })
}

pub(crate) fn plan(real: PathBuf, path: &str, new: String, basis: &Basis) -> Outcome<Change> {
  old(path)?;
  let before = text(&real).map_err(of(path))?.map(|text| digest(text.as_bytes()));
  let after = digest(new.as_bytes());
  match (&before, basis) {
    // A text that is no change of another one makes its file, whether one stood there before or not.
    (None, Basis::Made(old)) if *old != after => return Err(format!("{path} is gone, and yours was made from the text that stood there: write({path:?}, str(text)) makes it anew")),
    (Some(_), Basis::Seen(None)) => return Err(format!("{path} stands already, and you never read it: read it first")),
    (Some(now), Basis::Made(old) | Basis::Seen(Some(old))) if old != now => return Err(format!("{path} holds another text than the one that yours was made from: read it again")),
    _ => {}
  }
  if fs::metadata(&real).is_ok_and(|found| found.permissions().readonly()) {
    return Err(format!("{path} is read-only: chmod u+w it first, if you may"));
  }
  Ok(Change { path: real, before, after, text: new })
}

pub(crate) fn make(change: Change, mark: &str, stopped: impl FnOnce() -> bool) -> Outcome<Got> {
  let Change { path: real, before, after, text } = change;
  let path = real.display();
  // Something else than furb can write here too, such as a command.
  match Write::new(&real, before.as_deref(), &after, mark).put(&text, stopped).map_err(|why| format!("{path}: {why}"))? {
    Put::Stands => Ok(Got { value: json!(text.len()), seen: vec![(path.to_string(), after)] }),
    Put::Stopped => Err(format!("{path}: it was stopped before it changed anything")),
    Put::Other => Err(format!("{path} changed while it was written: read it again")),
    Put::Aside(at) => Err(format!("{path} changed while it was written: read it again. {}", lost(&at))),
  }
}

fn lost(at: &Path) -> String { format!("A text of someone else lost its place there meanwhile, and stands in {} now", at.display()) }

pub(crate) fn stands(path: &Path, before: Option<&str>, after: &str, mark: &str) -> Outcome<bool> {
  let cut = |more: &str| format!("{}: furb was killed while it wrote this file, and another text stands there now: read it again{more}", path.display());
  match Write::new(path, before, after, mark).ended().map_err(|why| format!("{}: {why}", path.display()))? {
    Put::Stands => Ok(true),
    Put::Stopped => Ok(false),
    Put::Other => Err(cut("")),
    Put::Aside(at) => Err(cut(&format!(". {}", lost(&at)))),
  }
}
