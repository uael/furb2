//! The texts that go into an agent and come out of it.

use crate::files::{Outcome, Basis, Change, Got, Places, Wanted, digest, place::{named, names}, whole};
use serde_json::json;
use std::{fs, io, path::{Path, PathBuf}};

/// A file larger than this enters no agent.
const MOST: u64 = 4 << 20;

/// The text of a file, or nothing when no file stands there.
fn text(real: &Path) -> Outcome<Option<String>> {
  let size = match fs::metadata(real) {
    // A pipe gives its text once and only when somebody writes, so a read of it could wait for ever.
    Ok(found) if !found.is_file() => return Err("it is no file with a text, as a pipe or a device is none: take what it gives with bash".to_owned()),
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

pub(crate) fn plan(real: PathBuf, path: &str, new: String, basis: &Basis) -> Outcome<Change> {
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

pub(crate) fn make(change: &Change) -> Outcome<Got> {
  let path = change.path.display().to_string();
  // Something else than furb can write here too, such as a command.
  if whole::put(&change.path, change.text.as_bytes(), change.before.as_deref(), &change.after).map_err(|why| format!("{path}: {why}"))? {
    Ok(made(change))
  } else {
    Err(format!("{path} changed while it was written: read it again"))
  }
}

pub(crate) fn made(change: &Change) -> Got {
  Got { value: json!(change.text.len()), seen: vec![(change.path.display().to_string(), change.after.clone())] }
}

pub(crate) fn stands(path: &Path, before: Option<&str>, after: &str) -> Outcome<bool> {
  whole::cleared(path, before, after).map_err(|why| format!("{}: {why}", path.display()))?;
  let now = text(path)?.map(|text| digest(text.as_bytes()));
  if now.as_deref() == Some(after) {
    Ok(true)
  } else if now.as_deref() == before {
    Ok(false)
  } else {
    Err(format!("{}: furb was killed while it wrote this file, and another text stands there now: read it again", path.display()))
  }
}
