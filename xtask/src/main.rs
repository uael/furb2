//! `cargo xtask`: the one socket to all that is done on furb itself, for a person and for an agent.
//!
//! It proves a change, lands it, runs it, measures it, begins a kit and builds a release. What a command does in Python stands in `check/`.
#![expect(clippy::print_stdout, clippy::print_stderr, reason = "it speaks to the terminal of who called it")]

mod check;
mod kit;
mod tree;

use std::{env, fs::{self, File}, os::unix::process::CommandExt as _, path::{Path, PathBuf}, process::{Command, ExitCode}, result};

/// What went wrong, in words for who called.
type Result<T, E = String> = result::Result<T, E>;

/// This working copy.
struct Repo {
  /// Its top folder.
  root: PathBuf,
  /// The git folder that it shares with each other working copy.
  shared: PathBuf,
}

impl Repo {
  fn here() -> Result<Self> {
    let own = env::var_os("CARGO_MANIFEST_DIR").ok_or("call it as `cargo xtask`")?;
    let root = Path::new(&own).parent().ok_or("xtask stands in no folder")?.to_owned();
    let shared = said(Command::new("git").args(["rev-parse", "--path-format=absolute", "--git-common-dir"]).current_dir(&root))?;
    Ok(Self { root, shared: shared.trim().into() })
  }

  /// Waits until no other working copy builds. The place is free again once the file drops.
  fn alone(&self) -> Result<File> {
    let folder = self.shared.ancestors().nth(2).ok_or("the repository stands in no folder")?.join("tmp");
    let path = folder.join("furb-v2-build.lock");
    let taken = fs::create_dir_all(&folder).and_then(|()| File::options().append(true).create(true).open(&path)).and_then(|file| file.lock().map(|()| file));
    taken.map_err(|why| format!("{}: {why}", path.display()))
  }

  /// A command of cargo that leaves the machine to a person.
  fn cargo(&self, words: &[&str]) -> Command {
    let mut command = Command::new("nice");
    command.args(["-n", "19", "cargo"]).args(words).current_dir(&self.root);
    command
  }

  /// Runs a program of this repository in Python, which names in its head what it needs. It says whether it held.
  fn script(&self, file: &str, words: &[String]) -> Result<bool> {
    let ended = Command::new("uv").args(["run", "-q", "--no-project"]).arg(self.root.join(file)).args(words).env("PYTHONDONTWRITEBYTECODE", "1").status();
    ended.map(|end| end.success()).map_err(|why| format!("uv: {why}"))
  }
}

/// What a command printed, or its error as the fault.
fn said(command: &mut Command) -> Result<String> {
  let got = command.output().map_err(|why| format!("{}: {why}", command.get_program().display()))?;
  if got.status.success() { Ok(String::from_utf8_lossy(&got.stdout).into_owned()) } else { Err(String::from_utf8_lossy(&got.stderr).into_owned()) }
}

/// Builds furb of this tree and becomes it, in the folder of the caller.
fn run(repo: &Repo, words: &[String]) -> Result<bool> {
  let place = repo.alone()?;
  let built = repo.cargo(&["build", "-q", "-j", "4", "-p", "furb"]).status().map_err(|why| format!("cargo: {why}"))?;
  drop(place);
  if !built.success() {
    return Ok(false);
  }
  Err(format!("furb: {}", Command::new(repo.root.join("target/debug/furb")).args(words).exec()))
}

fn release(repo: &Repo, words: &[String]) -> Result<bool> {
  let _place = repo.alone()?;
  repo.script("dist.py", words)
}

/// Each command: its name, its words, what it is for, and what it does. It says whether all held.
type Socket = (&'static str, &'static str, &'static str, fn(&Repo, &[String]) -> Result<bool>);

const DOORS: [Socket; 6] = [
  ("check", "[NAME[:CASE,..].. | --all | --list]", "prove what you changed. A check that held on the same files is not run again. --all adds the long ones, and a name runs that one alone", |repo, words| check::run(repo, words, false)),
  ("land", "[BRANCH..] [--free] | --look", "the one way into main: merge, prove, then move main. --look says what waits", |repo, words| repo.script("check/land.py", words)),
  ("run", "[WORDS..]", "build furb of this tree and run it here", run),
  ("bench", "[NAME..]", "measure what must be fast, each against its bound", |repo, words| check::run(repo, words, true)),
  ("new", "kit NAME", "begin a kit that holds each check from its first line", kit::new),
  ("release", "[OUT]", "build the folder of furb that runs on Linux with nothing beside it", release),
];

fn usage() -> String {
  DOORS.iter().map(|(name, takes, about, _)| format!("cargo xtask {name} {takes}\n    {about}\n")).collect()
}

fn main() -> ExitCode {
  let words: Vec<String> = env::args().skip(1).collect();
  let socket = words.split_first().and_then(|(name, rest)| Some((DOORS.iter().find(|socket| socket.0 == name)?, rest)));
  let Some((socket, rest)) = socket else {
    print!("{}", usage());
    return if words.is_empty() || words == ["--help"] { ExitCode::SUCCESS } else { ExitCode::FAILURE };
  };
  match Repo::here().and_then(|repo| (socket.3)(&repo, rest)) {
    Ok(true) => ExitCode::SUCCESS,
    Ok(false) => ExitCode::FAILURE,
    Err(why) => {
      eprintln!("cargo xtask {}: {}", socket.0, why.trim_end());
      ExitCode::FAILURE
    }
  }
}
