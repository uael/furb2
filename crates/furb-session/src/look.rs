//! look: what a client asks to see and no log holds, such as the names that its input completes. What blocks runs on a thread of the pool.
use crate::work::apart;
use compio::{io::{AsyncReadExt as _, AsyncWriteExt as _}, process, time::timeout};
use furb_config::{Config, Kit, names};
use furb_machine::files::{self, Outcome, Places, Wanted};
use furb_protocol::Look;
use base64::{Engine as _, prelude::BASE64_STANDARD};
use futures_util::join;
use rustix::{io::Errno, process::{Pid, Signal, kill_process_group}};
use serde_json::{Value, json};
use std::{collections::HashMap, fs, io::{self, ErrorKind, Write as _}, path::Path, process::{Command, Stdio}, sync::Arc, time::Duration};

/// The most paths of an answer, and the most that a walk outside a repository goes through.
const MOST: usize = 200;
const WALK: usize = 20_000;
/// The largest file whose bytes a client gets.
const LARGEST: u64 = 4 << 20;

/// How long the program of a look may take, and how many bytes it may print.
const TIME: Duration = Duration::from_secs(10);
const PRINTS: u64 = 1 << 20;

/// The name of what is seen, with its value.
pub(crate) async fn look(places: Arc<Places>, config: Arc<Config>, look: Look) -> Outcome<(&'static str, Value)> {
  match look {
    Look::Files(patterns, most) => {
      let wanted = Wanted { patterns, known: HashMap::new(), most, cwd: ".".to_owned() };
      apart(move || Ok(("files", files::find(&places, &wanted).value))).await
    }
    Look::Paths(word) => apart(move || Ok(("paths", json!(paths(&places.folder, &word))))).await,
    Look::Bytes(path, known) => apart(move || Ok(("bytes", bytes(&places, path.as_deref(), &known).unwrap_or_else(|why| json!({ "why": why }))))).await,
    Look::Models => apart(move || Ok(("models", models(&places, &config)))).await,
  }
}

/// A file as a client draws it, or why it cannot, in words for a person.
fn bytes(places: &Places, path: Option<&str>, known: &str) -> Result<Value, String> {
  let path = path.ok_or("you may see no file here")?;
  let real = places.real(".", path);
  // A pipe is asked for nothing: to open one waits for who writes into it.
  let about = fs::metadata(&real).map_err(|why| if why.kind() == ErrorKind::NotFound { "is not there".to_owned() } else { why.to_string() })?;
  if !about.is_file() {
    return Err("is no file".to_owned());
  }
  if about.len() > LARGEST {
    return Err(format!("has {} MB, and 4 is the most that shows here", about.len().div_ceil(1 << 20)));
  }
  let data = fs::read(&real).map_err(|why| why.to_string())?;
  let sha = files::digest(&data);
  Ok(if sha == known { json!({ "sha": sha }) } else { json!({ "sha": sha, "data": BASE64_STANDARD.encode(data) }) })
}

fn models(places: &Places, config: &Config) -> Value { config.models(|kit, about| asked(&places.home, kit, "who", about)) }

/// Begin the file of a person who has none with the model that he knows. When that fails the default serves, as with no such program.
pub(crate) fn first(places: &Places, config: &Config) -> Outcome<()> { config.first(|kit, word, about| asked(&places.home, kit, word, about)) }

/// What `look.py` of a kit prints for `said`. Nothing to show is a state that the part of the kit in the window draws, and no fault of the client.
pub(crate) async fn show(places: &Places, config: &Config, kit: &str, said: &Value) -> Value {
  told(places, config, kit, said).await.unwrap_or_else(|why| json!({"why": why}))
}

async fn told(places: &Places, config: &Config, kit: &str, said: &Value) -> Outcome<Value> {
  let program = config.trusts(kit)?.folder.join("look.py");
  let failed = |why: io::Error| format!("{}: {why}", program.display());
  let mut command = process::Command::new(&program);
  command.current_dir(&places.folder).process_group(0);
  let Ok(_) = command.stdin(Stdio::piped()).and_then(|it| it.stdout(Stdio::piped())).and_then(|it| it.stderr(Stdio::piped()));
  let mut child = command.spawn().map_err(failed)?;
  let group = i32::try_from(child.id()).ok().and_then(Pid::from_raw);
  let (Some(mut stdin), Some(stdout), Some(stderr)) = (child.stdin.take(), child.stdout.take(), child.stderr.take()) else { return Err(format!("{kit}: its look has no pipe")) };
  let asks = async move { stdin.write_all(said.to_string()).await.0 };
  let (mut stdout, mut stderr) = (stdout.take(PRINTS), stderr.take(PRINTS));
  let ends = async {
    let printed = timeout(TIME, stdout.read_to_end(Vec::new())).await;
    // The leader is not reaped yet, so the number is still its own. This ends also what it started, and with that the other two waits.
    (printed, group.map_or(Ok(()), |group| kill_process_group(group, Signal::KILL)))
  };
  // A process that left the group can hold a pipe open, so each wait has a bound of its own.
  let (_, (printed, ended), wrong) = join!(timeout(TIME, asks), ends, timeout(TIME, stderr.read_to_end(Vec::new())));
  if let Err(why) = ended && !matches!(why, Errno::SRCH | Errno::PERM) {
    return Err(failed(why.into()));
  }
  child.wait().await.map_err(failed)?;
  let Ok(printed) = printed else { return Err(format!("the look of the kit {kit} took more than {} seconds", TIME.as_secs())) };
  printed.0.map_err(failed)?;
  if stdout.limit() == 0 {
    return Err(format!("the look of the kit {kit} printed more than 1 MB"));
  }
  let (printed, wrong) = (printed.1, wrong.map_or_default(|read| read.1));
  serde_json::from_slice(&printed).map_err(|why| match String::from_utf8_lossy(&wrong).trim().lines().last() {
    Some(last) => format!("the look of the kit {kit} failed: {last}"),
    None => format!("the look of the kit {kit} printed no JSON: {why}"),
  })
}

/// What the program of a kit prints for a word, such as who answers for its models. One that fails says nothing.
#[expect(clippy::disallowed_methods, reason = "this thread may block, and the program bounds its own time")]
fn asked(home: &Path, kit: &Kit, word: &str, about: &Value) -> Value {
  let run = || {
    let mut child = Command::new(kit.folder.join(&kit.program)).arg(word).current_dir(home).stdin(if about.is_null() { Stdio::null() } else { Stdio::piped() }).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().ok()?;
    if let Some(mut input) = child.stdin.take() {
      input.write_all(about.to_string().as_bytes()).ok()?;
    }
    serde_json::from_slice(&child.wait_with_output().ok()?.stdout).ok()
  };
  run().unwrap_or(Value::Null)
}

/// Who answers for a model now, in words for a person.
pub(crate) fn who(places: &Places, config: &Config, model: &str) -> String {
  let all = models(places, config);
  let one = all.as_array().into_iter().flatten().find(|one| one.get("name").and_then(Value::as_str).is_some_and(|name| names(name, model)));
  let said = |what: &str| one?.get(what)?.as_str();
  match (said("who"), said("why")) {
    (Some(who), _) => format!("{model} answers now as {who}."),
    (None, Some(why)) => format!("{model} cannot answer now: {why}"),
    (None, None) => String::new(),
  }
}

/// Whether a new agent has an answer from this model, or why it would wait, with those that answer here. When its kit has not told, or none
/// answers, it may begin: then to wait is all that is left.
pub(crate) fn lacks(places: &Places, config: &Config, model: &str) -> Outcome<()> {
  let kit = config.takes(model)?;
  let all = models(places, config);
  let said = |one: &Value, what: &str| one.get(what).and_then(Value::as_str).map(str::to_owned);
  let mut all = all.as_array().into_iter().flatten().filter_map(|one| Some((said(one, "kit")?, said(one, "name")?, said(one, "why"))));
  let (mut lacks, mut can) = (None, Vec::new());
  for (by, name, why) in &mut all {
    match why {
      None => can.push(name),
      Some(why) if by == kit.name && names(&name, kit.split(model).0) => lacks = Some(why),
      Some(_) => {}
    }
  }
  match lacks {
    Some(why) if !can.is_empty() => Err(format!("{model} cannot answer: {}. These can: {}", why.trim_end_matches('.'), can.join(", "))),
    _ => Ok(()),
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
