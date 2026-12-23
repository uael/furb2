//! `cargo xtask`: the one door to all that is done on furb itself, for a person and for an agent.
//!
//! It proves a change, lands it, runs it, measures it, begins a kit and builds a release. What a command does in Python stands in `check/`.
#![expect(clippy::print_stdout, clippy::print_stderr, reason = "it speaks to the terminal of who called it")]

mod kit;

use std::{env, os::unix::process::CommandExt as _, path::{Path, PathBuf}, process::{Command, ExitCode}, result};

/// What went wrong, in words for who called.
type Result<T, E = String> = result::Result<T, E>;

/// This working copy.
struct Repo {
  /// Its top folder.
  root: PathBuf,
}

impl Repo {
  fn here() -> Result<Self> {
    let own = env::var_os("CARGO_MANIFEST_DIR").ok_or("call it as `cargo xtask`")?;
    Ok(Self { root: Path::new(&own).parent().ok_or("xtask stands in no folder")?.to_owned() })
  }

  /// Runs a program of this repository in Python, which names in its head what it needs. It says whether it held.
  fn script(&self, file: &str, words: &[String]) -> Result<bool> {
    let ended = Command::new("uv").args(["run", "-q", "--no-project"]).arg(self.root.join(file)).args(words).env("PYTHONDONTWRITEBYTECODE", "1").status();
    ended.map(|end| end.success()).map_err(|why| format!("uv: {why}"))
  }
}

/// Builds furb of this tree and becomes it, in the folder of the caller.
fn run(repo: &Repo, words: &[String]) -> Result<bool> {
  let mut cargo = Command::new("nice");
  let built = cargo.args(["-n", "19", "cargo", "build", "-q", "-j", "4", "-p", "furb"]).current_dir(&repo.root).status().map_err(|why| format!("cargo: {why}"))?;
  if !built.success() {
    return Ok(false);
  }
  Err(format!("furb: {}", Command::new(repo.root.join("target/debug/furb")).args(words).exec()))
}

fn release(repo: &Repo, words: &[String]) -> Result<bool> {
  repo.script("dist.py", words)
}

/// Each command: its name, its words, what it is for, and what it does. It says whether all held.
type Task = (&'static str, &'static str, &'static str, fn(&Repo, &[String]) -> Result<bool>);

const TASKS: [Task; 6] = [
  ("check", "[NAME[:CASE,..].. | --quick | --all | --long | --list]", "prove what you changed. A check that held on the same files is not run again. --quick is what each commit runs, --all adds the long ones, --long takes these alone, and a name runs that one alone, as tests:log::", |repo, words| repo.script("check/all.py", words)),
  ("land", "BRANCH.. | --after [--long] | --look", "the one way into main: merge, build, move main. --after plays the checks of a change on main and says what broke, or the long ones, --look what waits", |repo, words| repo.script("check/land.py", words)),
  ("run", "[WORDS..]", "build furb of this tree and run it here", run),
  ("bench", "[NAME..]", "measure what must be fast, each against its bound", |repo, words| repo.script("check/all.py", &[&["--bench".to_owned()], words].concat())),
  ("new", "kit NAME", "begin a kit that holds each check from its first line", kit::new),
  ("release", "[OUT]", "build the folder of furb that runs on Linux with nothing beside it", release),
];

fn usage() -> String {
  TASKS.map(|(name, takes, about, _)| format!("cargo xtask {name} {takes}\n    {about}\n")).concat()
}

fn main() -> ExitCode {
  let words: Vec<String> = env::args().skip(1).collect();
  let task = words.split_first().and_then(|(name, rest)| Some((TASKS.iter().find(|task| task.0 == name)?, rest)));
  let Some((task, rest)) = task else {
    print!("{}", usage());
    return if words.is_empty() || words == ["--help"] { ExitCode::SUCCESS } else { ExitCode::FAILURE };
  };
  match Repo::here().and_then(|repo| (task.3)(&repo, rest)) {
    Ok(true) => ExitCode::SUCCESS,
    Ok(false) => ExitCode::FAILURE,
    Err(why) => {
      eprintln!("cargo xtask {}: {}", task.0, why.trim_end());
      ExitCode::FAILURE
    }
  }
}
