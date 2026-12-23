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

/// One command of `cargo xtask`.
struct Task {
  name: &'static str,
  /// The words that it takes, as its usage shows them.
  takes: &'static str,
  about: &'static str,
  /// Does it, and says whether all held.
  act: fn(&Repo, &[String]) -> Result<bool>,
}

const TASKS: [Task; 6] = [
  Task { name: "check", takes: "[NAME[:CASE,..].. | --quick | --all | --long | --list]", about: "prove what you changed. A check that held on the same files is not run again. --quick is what each commit runs, --all adds the long ones, --long takes these alone, and a name runs that one alone, as tests:log::", act: |repo, words| repo.script("check/all.py", words) },
  Task { name: "land", takes: "'TITLE' PATH.. | BRANCH.. | --after [--long] | --look", about: "the one way into main: build, move main. A title commits these paths of the main folder and nothing else that is open there, a branch is merged. --after plays the checks of a change on main and says what broke, or the long ones, --look what waits", act: |repo, words| repo.script("check/land.py", words) },
  Task { name: "run", takes: "[WORDS..]", about: "build furb of this tree and run it here", act: run },
  Task { name: "bench", takes: "[NAME..]", about: "measure what must be fast, each against its bound", act: |repo, words| repo.script("check/all.py", &[&["--bench".to_owned()], words].concat()) },
  Task { name: "new", takes: "kit NAME", about: "begin a kit that holds each check from its first line", act: kit::new },
  Task { name: "release", takes: "[OUT]", about: "build the folder of furb that runs on Linux with nothing beside it", act: |repo, words| repo.script("dist.py", words) },
];

fn usage() -> String {
  TASKS.map(|Task { name, takes, about, .. }| format!("cargo xtask {name} {takes}\n    {about}\n")).concat()
}

fn main() -> ExitCode {
  let words: Vec<String> = env::args().skip(1).collect();
  let task = words.split_first().and_then(|(name, rest)| Some((TASKS.iter().find(|task| task.name == name)?, rest)));
  let Some((task, rest)) = task else {
    print!("{}", usage());
    return if words.is_empty() || words == ["--help"] { ExitCode::SUCCESS } else { ExitCode::FAILURE };
  };
  match Repo::here().and_then(|repo| (task.act)(&repo, rest)) {
    Ok(true) => ExitCode::SUCCESS,
    Ok(false) => ExitCode::FAILURE,
    Err(why) => {
      eprintln!("cargo xtask {}: {}", task.name, why.trim_end());
      ExitCode::FAILURE
    }
  }
}
