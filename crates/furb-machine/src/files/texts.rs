//! The texts that go into an agent and come out of it.

use crate::files::{Outcome, Change, Got, Places, Wanted, digest, place::{named, names}, replace};
use serde_json::json;
use std::{fs, io, path::{Path, PathBuf}};

/// A file larger than this enters no agent.
const MOST: u64 = 4 << 20;

/// The text of a file, or nothing when no file stands there.
fn text(real: &Path) -> Outcome<Option<String>> {
  let size = match fs::metadata(real) {
    Ok(found) => found.len(),
    Err(why) if why.kind() == io::ErrorKind::NotFound => return Ok(None),
    Err(why) => return Err(why.to_string()),
  };
  if size > MOST {
    return Err(format!("it holds {size} bytes, and at most {MOST} enter an agent: take the part that you need with bash"));
  }
  let bytes = fs::read(real).map_err(|why| why.to_string())?;
  String::from_utf8(bytes).map(Some).map_err(|why| format!("it is no text: {why}"))
}

fn of(path: &str) -> impl Fn(String) -> String {
  move |why| format!("{path}: {why}")
}

pub(crate) fn read(places: &Places, path: &str, cwd: &str) -> Outcome<Got> {
  let real = places.real(cwd, path);
  if real.is_dir() {
    let list: Vec<String> = names(&real).into_iter().map(|name| if real.join(&name).is_dir() { name + "/" } else { name }).collect();
    return Ok(Got { value: json!(list.join("\n")), seen: Vec::new() });
  }
  let text = text(&real).map_err(of(path))?.ok_or_else(|| format!("{path}: no file stands there"))?;
  let seen = vec![(real.display().to_string(), digest(text.as_bytes()))];
  Ok(Got { value: json!(text), seen })
}

pub(crate) fn find(places: &Places, wanted: &Wanted) -> Got {
  let Wanted { patterns, known, most, cwd } = wanted;
  let (mut value, mut seen) = (Vec::new(), Vec::new());
  for path in patterns.iter().flat_map(|pattern| named(places, cwd, pattern)) {
    let real = places.real(cwd, &path);
    let Ok(Some(text)) = text(&real) else { continue };
    let now = digest(text.as_bytes());
    if known.get(&path) == Some(&now) {
      continue;
    }
    let whole = *most == 0 || text.chars().nth(*most).is_none();
    let part = if whole { text } else { text.chars().take(*most).collect() };
    // A look at a part gives no right to replace the whole.
    if whole {
      seen.push((real.display().to_string(), now));
    }
    value.push(json!([path, part]));
  }
  Got { value: json!(value), seen }
}

pub(crate) fn plan(real: PathBuf, path: &str, new: String, seen: Option<&str>) -> Outcome<Change> {
  let before = text(&real).map_err(of(path))?.map(|text| digest(text.as_bytes()));
  if let Some(now) = &before {
    match seen {
      None => return Err(format!("{path} stands already, and you never read it: read it first")),
      Some(old) if old != now => return Err(format!("{path} holds another text than the one that yours was made from: read it again")),
      Some(_) => {}
    }
  }
  Ok(Change { path: real, before, after: digest(new.as_bytes()), text: new })
}

pub(crate) fn make(change: &Change) -> Outcome<Got> {
  let path = change.path.display().to_string();
  // Something else than furb can write here too, such as a command, so what stood there is read once more at the last moment.
  if text(&change.path).map_err(of(&path))?.map(|text| digest(text.as_bytes())) != change.before {
    return Err(format!("{path} changed while it was written: read it again"));
  }
  replace(&change.path, change.text.as_bytes()).map_err(|why| format!("{path}: {why}"))?;
  Ok(made(change))
}

pub(crate) fn made(change: &Change) -> Got {
  Got { value: json!(change.text.len()), seen: vec![(change.path.display().to_string(), change.after.clone())] }
}

pub(crate) fn stands(path: &Path, before: Option<&str>, after: &str) -> Outcome<bool> {
  let now = text(path)?.map(|text| digest(text.as_bytes()));
  if now.as_deref() == Some(after) {
    Ok(true)
  } else if now.as_deref() == before {
    Ok(false)
  } else {
    Err(format!("{}: furb was killed while it wrote this file, and another text stands there now: read it again", path.display()))
  }
}
