//! look: what a client asks to see and no log holds, such as the names that its input completes. It runs on a thread of the pool, since it blocks.
use crate::{act::Files, fault::Result, files::{self, Answer, Places}, shipped::Shipped};
use serde_json::{Value, json};
use std::{fs, path::Path, process::Command};

/// The most paths of an answer, and the most that a walk outside a repository goes through.
const MOST: usize = 200;
const WALK: usize = 20_000;

pub(crate) enum Look {
  Files { patterns: Vec<String>, most: usize },
  Paths(String),
  Models,
}

/// The name of what is seen, with its value.
pub(crate) fn look(places: &Places, shipped: &Shipped, look: Look) -> Answer<(&'static str, Value)> {
  match look {
    Look::Files { patterns, most } => {
      let wanted: Files = serde_json::from_value(json!(["files", null, patterns, {}, most, "."])).map_err(|why| why.to_string())?;
      Ok(("files", files::files(places, &wanted).value))
    }
    Look::Paths(word) => Ok(("paths", json!(paths(&places.folder, &word)))),
    Look::Models => models(places, shipped).map(|models| ("models", models)).map_err(|why| why.to_string()),
  }
}

/// The paths of a folder that hold a word, whatever its case: those whose name begins with it first, then those whose name holds it.
#[expect(clippy::disallowed_methods, reason = "this thread may block, and git ends by itself")]
fn paths(folder: &Path, word: &str) -> Vec<String> {
  let git = Command::new("git").arg("-C").arg(folder).args(["ls-files", "-z", "--cached", "--others", "--exclude-standard"]).output();
  let all = match git {
    Ok(done) if done.status.success() => String::from_utf8_lossy(&done.stdout).split_terminator('\0').map(str::to_owned).collect(),
    Ok(_) | Err(_) => walk(folder),
  };
  let word = word.to_lowercase();
  let place = |path: &String| {
    let low = path.to_lowercase();
    let name = low.rsplit('/').next().unwrap_or_default();
    let rank = if name.starts_with(&word) { 0 } else if name.contains(&word) { 1 } else if low.contains(&word) { 2 } else { return None };
    Some((rank, path.len()))
  };
  let mut found: Vec<((i32, usize), String)> = all.into_iter().filter_map(|path| Some((place(&path)?, path))).collect();
  found.sort_unstable();
  found.dedup();
  found.truncate(MOST);
  found.into_iter().map(|(_, path)| path).collect()
}

/// The files under a folder without the hidden ones, up to a bound.
fn walk(folder: &Path) -> Vec<String> {
  let (mut found, mut next, mut seen) = (Vec::new(), vec![String::new()], 0);
  while let Some(base) = next.pop() {
    for one in fs::read_dir(folder.join(&base)).into_iter().flatten().flatten() {
      let Ok(name) = one.file_name().into_string() else { continue };
      seen += 1;
      if seen > WALK {
        return found;
      }
      if name.starts_with('.') {
        continue;
      }
      if one.file_type().is_ok_and(|kind| kind.is_dir()) {
        next.push(format!("{base}{name}/"));
      } else {
        found.push(format!("{base}{name}"));
      }
    }
  }
  found
}

/// Each model that a kit answers for, and why it cannot be used now when it cannot.
fn models(places: &Places, shipped: &Shipped) -> Result<Value> {
  let models = shipped.models(&places.folder, &places.home)?;
  Ok(models.into_iter().map(|(name, kit, why)| json!({"name": name, "kit": kit, "ready": why.is_none(), "why": why})).collect())
}

#[cfg(test)]
mod tests {
  use super::*;

  #[test]
  fn a_path_whose_name_begins_with_the_word_comes_first() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    assert_eq!(paths(root, "LOOK"), ["src/look.rs"]);
    let found = paths(root, "w");
    assert!(found.iter().position(|path| path == "src/window.rs") < found.iter().position(|path| path == "src/window/draw.rs"), "{found:?}");
    assert_eq!(paths(root, "target"), [""; 0]);
  }
}
