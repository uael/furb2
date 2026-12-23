//! look: what a client asks to see and no log holds, such as the names that its input completes. It runs on a thread of the pool, since it blocks.
use furb_config::{Config, Kit, names};
use furb_machine::files::{self, Places, Wanted};
use furb_protocol::Look;
use serde_json::{Value, json};
use std::{collections::HashMap, fs, io::Write as _, path::Path, process::{Command, Stdio}};

/// The most paths of an answer, and the most that a walk outside a repository goes through.
const MOST: usize = 200;
const WALK: usize = 20_000;

/// The name of what is seen, with its value.
pub(crate) fn look(places: &Places, config: &Config, look: Look) -> (&'static str, Value) {
  match look {
    Look::Files(patterns, most) => {
      let wanted = Wanted { patterns, known: HashMap::new(), most, cwd: ".".to_owned() };
      ("files", files::find(places, &wanted).value)
    }
    Look::Paths(word) => ("paths", json!(paths(&places.folder, &word))),
    Look::Models => ("models", config.models(|kit, about| asked(&places.home, kit, about))),
  }
}

/// What the program of a kit says of who answers for its models. One that fails says nothing.
#[expect(clippy::disallowed_methods, reason = "this thread may block, and the program bounds its own time")]
fn asked(home: &Path, kit: &Kit, about: &Value) -> Value {
  let run = || {
    let mut child = Command::new(kit.folder.join(&kit.program)).arg("who").current_dir(home).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().ok()?;
    child.stdin.take()?.write_all(about.to_string().as_bytes()).ok()?;
    serde_json::from_slice(&child.wait_with_output().ok()?.stdout).ok()
  };
  run().unwrap_or(Value::Null)
}

/// Who answers for a model now, in words for a person.
pub(crate) fn who(places: &Places, config: &Config, model: &str) -> String {
  let (_, all) = look(places, config, Look::Models);
  let one = all.as_array().into_iter().flatten().find(|one| one.get("name").and_then(Value::as_str).is_some_and(|name| names(name, model)));
  let said = |what: &str| one?.get(what)?.as_str();
  match (said("who"), said("why")) {
    (Some(who), _) => format!("{model} answers now as {who}."),
    (None, Some(why)) => format!("{model} cannot answer now: {why}"),
    (None, None) => String::new(),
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

#[cfg(test)]
mod tests {
  use super::*;
  use furb_machine::files::replace;
  use std::{env, process};

  #[test]
  #[expect(clippy::disallowed_methods, reason = "a repository of its own, and git ends by itself")]
  fn a_path_whose_name_begins_with_the_word_comes_first_in_a_repository_or_out_of_one() {
    let root = env::temp_dir().join(format!("furb-paths-{}", process::id()));
    fs::create_dir_all(root.join("src/.kept")).unwrap();
    for name in ["src/lib.rs", "src/look.rs", "src/session.rs", "src/.kept/other.rs"] {
      replace(&root.join(name), b"").unwrap();
    }
    let first = || {
      assert_eq!(paths(&root, "LOOK"), ["src/look.rs"], "a word in capitals means the same file");
      assert_eq!(paths(&root, "s").first().map(String::as_str), Some("src/session.rs"), "its name begins with the word, and only the folder of the others does");
    };
    first();
    assert_eq!(paths(&root, "other"), [""; 0], "a hidden folder is told to nobody");
    assert!(Command::new("git").args(["init", "-q"]).arg(&root).status().unwrap().success());
    replace(&root.join(".gitignore"), b"/ignored\n").unwrap();
    replace(&root.join("ignored"), b"").unwrap();
    first();
    assert_eq!(paths(&root, "ignored"), [""; 0], "git does not hold it");
    fs::remove_dir_all(&root).unwrap();
  }
}
