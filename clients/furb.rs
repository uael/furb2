//! furb from Rust: open a session, say, ask for a typed value, read what comes, stop.
//!
//! Copy this file beside yours. It needs the program furb, `serde` with its feature `derive`, and `serde_json`.
//!
//! ```ignore
//! let slow: Vec<String> = Session::of(".").ask("Which tests take over a second?", "list[str]", None)?;
//! ```
#![allow(dead_code, reason = "a program uses only a part of it")]

use serde::{Deserialize, de::DeserializeOwned};
use serde_json::Value;
use std::{env, io::{self, BufRead as _, BufReader, Lines, Write as _}, path::{Path, PathBuf}, process::{Child, ChildStdout, Command, Stdio}};

/// One thing that happened.
#[derive(Debug, Deserialize)]
pub struct Entry {
  /// Whose log holds it.
  pub agent: String,
  /// Its place in that log.
  pub row: i64,
  /// When, in seconds since 1970.
  pub at: f64,
  /// The row that led to it, or 0.
  pub cause: i64,
  /// Its kind, then its words. Pass over a kind that you do not know.
  pub said: Vec<Value>,
}

/// A session of furb, which a person can have open too.
pub struct Session {
  /// Where it is said, and the folder of the session when it has no name here.
  pub folder: PathBuf,
  /// The name or the id of one that is meant from any folder.
  pub name: Option<String>,
}

fn furb(folder: &Path, words: &[&str], text: &str) -> io::Result<String> {
  let mut child = program(folder, words).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn()?;
  let sent = child.stdin.take().map_or(Ok(()), |mut stdin| stdin.write_all(text.as_bytes()));
  let got = child.wait_with_output()?;
  // It can refuse the words before it reads the text, so what it says comes first.
  if !got.status.success() {
    let why = String::from_utf8_lossy(&got.stderr);
    return Err(io::Error::other(why.trim().trim_start_matches("furb: ")));
  }
  sent.and_then(|()| io::stderr().write_all(&got.stderr))?;
  let told = String::from_utf8(got.stdout).map_err(io::Error::other)?;
  Ok(told.strip_suffix('\n').unwrap_or(&told).to_owned())
}

fn program(folder: &Path, words: &[&str]) -> Command {
  let mut furb = Command::new(env::var_os("FURB").unwrap_or_else(|| "furb".into()));
  furb.args(words).current_dir(folder);
  furb
}

/// Each session of this machine: its `id`, `name`, `folder`, `state` and more.
pub fn sessions() -> io::Result<Vec<Value>> {
  #[derive(Deserialize)]
  struct All {
    sessions: Vec<Value>,
  }
  Ok(serde_json::from_str::<All>(&furb(Path::new("."), &["sessions", "--json"], "")?)?.sessions)
}

impl Session {
  /// The session of a folder, which a person can have open there too. With no session there it begins.
  pub fn of(folder: impl Into<PathBuf>) -> Self {
    Self { folder: folder.into(), name: None }
  }

  /// The one with this name or id, from any folder.
  pub fn named(name: impl Into<String>) -> Self {
    Self { folder: ".".into(), name: Some(name.into()) }
  }

  /// One more in a folder, beside those that are there.
  pub fn begin(folder: impl AsRef<Path>) -> io::Result<Self> {
    furb(folder.as_ref(), &["sessions", "new", "."], "").map(Self::named)
  }

  fn words<'a>(&'a self, words: &[&'a str]) -> Vec<&'a str> {
    self.name.iter().flat_map(|name| ["--in", name]).chain(words.iter().copied()).collect()
  }

  /// The answer, as a value of a type in the words of Python, such as `list[str]` for a `Vec<String>`. It can take minutes. With a key it is asked once:
  /// the same key gives the same answer again.
  pub fn ask<T: DeserializeOwned>(&self, text: &str, kind: &str, key: Option<&str>) -> io::Result<T> {
    let (kind_is, key_is) = (format!("--type={kind}"), key.map(|key| format!("--key={key}")));
    let words: Vec<&str> = ["ask", &kind_is].into_iter().chain(key_is.as_deref()).collect();
    let told = furb(&self.folder, &self.words(&words), text)?;
    Ok(if kind == "str" { serde_json::from_value(told.into()) } else { serde_json::from_str(&told) }?)
  }

  /// Tell it something and go on, or give it a command, such as `/recap`, for what came of it.
  pub fn say(&self, text: &str, key: Option<&str>) -> io::Result<String> {
    let key = key.map(|key| format!("--key={key}"));
    let words: Vec<&str> = ["say"].into_iter().chain(key.as_deref()).chain(["--", text]).collect();
    furb(&self.folder, &self.words(&words), "")
  }

  /// Stop all that goes on there. What was done stays.
  pub fn stop(&self) -> io::Result<String> {
    furb(&self.folder, &self.words(&["stop"]), "")
  }

  /// Each entry from this call on, behind the `last` ones before it.
  pub fn watch(&self, last: u32) -> io::Result<Watch> {
    let mut furb = program(&self.folder, &self.words(&["watch", &format!("--last={last}")])).stdin(Stdio::null()).stdout(Stdio::piped()).spawn()?;
    let mut watch = Watch { lines: furb.stdout.take().map(|out| BufReader::new(out).lines()), furb };
    // From the line `open` on nothing is missed, so what you say next is heard here.
    for line in watch.lines.iter_mut().flatten() {
      if serde_json::from_str::<Value>(&line?)?.get("open").is_some() {
        break;
      }
    }
    Ok(watch)
  }
}

/// What comes, until it is dropped. When it ends by itself, its last item is an error.
pub struct Watch {
  furb: Child,
  lines: Option<Lines<BufReader<ChildStdout>>>,
}

impl Iterator for Watch {
  type Item = io::Result<Entry>;

  fn next(&mut self) -> Option<Self::Item> {
    #[derive(Deserialize)]
    struct Line {
      entry: Option<Entry>,
    }
    for line in self.lines.as_mut()? {
      if let Some(entry) = line.and_then(|line| Ok(serde_json::from_str::<Line>(&line)?.entry)).transpose() {
        return Some(entry);
      }
    }
    self.lines = None;
    Some(Err(io::Error::other("furb watch ended, and said why on stderr")))
  }
}

impl Drop for Watch {
  fn drop(&mut self) {
    // One that ended by itself is no fault.
    drop(self.furb.kill().and_then(|()| self.furb.wait()));
  }
}
