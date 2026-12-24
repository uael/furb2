//! `cargo xtask`: the one door to all that is done on furb itself, for a person and for an agent.
//!
//! What a command does in Python stands in `xtask/check/`.
#![expect(clippy::print_stdout, clippy::print_stderr, reason = "it speaks to the terminal of who called it")]

mod kit;

use anyhow::{Context as _, Result, bail};
use clap::{Args, Parser, Subcommand};
use std::{env, os::unix::process::CommandExt as _, path::{Path, PathBuf}, process::{Command, ExitCode}};

/// The one door to all that is done on furb itself
#[derive(Parser)]
#[command(bin_name = "cargo xtask", styles = clap_cargo::style::CLAP_STYLING, disable_help_subcommand = true)]
struct Cli {
  #[command(subcommand)]
  task: Task,
}

#[derive(Subcommand)]
enum Task {
  /// Prove what you changed. A check that held on the same files is not run again
  Check(Check),
  /// Say what clippy finds, or repair what it can
  Lint {
    /// Repair what clippy can, then say what is left
    #[arg(long)]
    fix: bool,
  },
  /// Land your paths of the main folder, or a branch, the one way into main: build, move main
  Land(Land),
  /// Run a command on main with your files over it, and with no open edit of anybody else: `try PATH.. -- COMMAND`
  Try {
    #[arg(value_name = "PATH.. -- COMMAND", trailing_var_arg = true, allow_hyphen_values = true)]
    _words: Vec<String>,
  },
  /// Build furb of this tree and run it here
  Run {
    #[arg(trailing_var_arg = true, allow_hyphen_values = true)]
    words: Vec<String>,
  },
  /// Measure what must be fast, each against its bound
  Bench { names: Vec<String> },
  /// Play the same real tasks in furb and in other harnesses, judged by hidden tests
  Compare(Words),
  /// Prove one kit, or see what an agent and a person read of it: `kit NAME --play "PROGRAM" "/COMMAND"`
  Kit(Words),
  /// Say what is wanted next and what holds: `stories --open FOLDER`
  Stories(Words),
  /// Look at the window, and press and type in it
  Eye(Words),
  /// Ask the real program a question by a function in a file
  Probe(Words),
  /// Say what a session did and what it waits for: `log FOLDER`
  Log(Words),
  /// Say what broke before at a file or a word, and what holds it now
  Lessons(Words),
  /// Say who uses the processor of this machine and who begins programs
  Cores(Words),
  /// Begin a part of furb from a form that holds each check from its first line
  New {
    #[command(subcommand)]
    part: Part,
  },
  /// Build the folder of furb that runs on Linux with nothing beside it
  Release {
    /// Where it goes [default: target/linux]
    out: Option<String>,
  },
}

/// The words of a program in Python, whose head says what it takes.
#[derive(Args)]
struct Words {
  #[arg(trailing_var_arg = true, allow_hyphen_values = true)]
  words: Vec<String>,
}

/// Each option gives itself as the word that the program of `xtask/check/` takes.
#[derive(Args)]
struct Check {
  /// One check alone, or some of its cases, as `tests:log::` or `window:mouse,rewinds!`
  #[arg(value_name = "NAME[:CASE,..]", group = "which")]
  names: Vec<String>,
  /// What each commit runs
  #[arg(long, group = "which", num_args = 0, default_missing_value = "--quick")]
  quick: Option<String>,
  /// All, with those that play on main after a landing
  #[arg(long, group = "which", num_args = 0, default_missing_value = "--all")]
  all: Option<String>,
  /// Those that play on main after a landing alone
  #[arg(long, group = "which", num_args = 0, default_missing_value = "--long")]
  long: Option<String>,
  /// List each check, when it runs and what it reads
  #[arg(long, group = "which", num_args = 0, default_missing_value = "--list")]
  list: Option<String>,
}

#[derive(Args)]
struct Land {
  /// With a title, the files of this folder of yours, each at its path, merged into main of now: for what others play or have open while yours is half done
  #[arg(long, value_name = "FOLDER", requires = "what")]
  over: Option<String>,
  /// With a title, these paths as they stand in the main folder, and nothing else that is open there. Else branches
  #[arg(value_name = "'TITLE' PATH..|BRANCH", required_unless_present_any = ["after", "look"], conflicts_with_all = ["after", "long"])]
  what: Vec<String>,
  /// Play the checks of a change on main, and say what broke since each last held
  #[arg(long, num_args = 0, default_missing_value = "--after", conflicts_with = "look")]
  after: Option<String>,
  /// Play the long checks in place of those of a change
  #[arg(long, num_args = 0, default_missing_value = "--long", requires = "after")]
  long: Option<String>,
  /// Say which branches wait, or how these stand, and where they conflict. It moves nothing
  #[arg(long, num_args = 0, default_missing_value = "--look")]
  look: Option<String>,
}

#[derive(Subcommand)]
enum Part {
  /// Begin a kit, in kits/NAME
  Kit {
    #[arg(value_parser = kit::named)]
    name: String,
  },
}

/// This working copy.
struct Repo {
  /// Its top folder.
  root: PathBuf,
}

impl Repo {
  fn here() -> Result<Self> {
    let own = env::var_os("CARGO_MANIFEST_DIR").context("call it as `cargo xtask`")?;
    Ok(Self { root: Path::new(&own).parent().context("xtask stands in no folder")?.to_owned() })
  }

  /// A program of this repository in Python, which names in its head what it needs.
  fn python(&self, file: &str, words: impl IntoIterator<Item = String>) -> Command {
    let mut uv = Command::new("uv");
    uv.args(["run", "-q", "--no-project"]).arg(self.root.join(file)).args(words).env("PYTHONDONTWRITEBYTECODE", "1");
    uv
  }

  /// Runs such a program, and says whether it held.
  fn script(&self, file: &str, words: impl IntoIterator<Item = String>) -> Result<bool> {
    Ok(self.python(file, words).status().context("uv")?.success())
  }

  /// Goes on as such a program, so the exit code is its own.
  fn becomes(&self, file: &str, words: impl IntoIterator<Item = String>) -> Result<bool> {
    bail!("uv: {}", self.python(file, words).exec())
  }

  /// Runs cargo on this tree behind all that a person does, and says whether it held.
  fn cargo(&self, words: &[&str]) -> Result<bool> {
    let mut cargo = Command::new("nice");
    Ok(cargo.args(["-n", "10", "cargo"]).args(words).current_dir(&self.root).status().context("cargo")?.success())
  }

  /// Does a task, and says whether all held.
  fn does(&self, task: Task) -> Result<bool> {
    match task {
      Task::Check(Check { names, quick, all, long, list }) => self.script("xtask/check/all.py", [quick, all, long, list].into_iter().flatten().chain(names)),
      Task::Lint { fix } => {
        if fix {
          self.cargo(&["clippy", "-q", "--target-dir", "target/lint", "--fix", "--allow-dirty", "--allow-staged", "--workspace", "--all-targets"])?;
        }
        self.script("xtask/check/all.py", ["lint".to_owned()])
      }
      Task::Land(Land { what, after, long, look, over }) => {
        let over = over.into_iter().flat_map(|folder| ["--over".to_owned(), folder]);
        self.script("xtask/check/land.py", [after, long, look].into_iter().flatten().chain(what).chain(over))
      }
      Task::Try { .. } => {
        let words = env::args().skip_while(|word| word != "try").skip(1); // clap takes a first `--` away
        self.becomes(".agents/skills/testing/trial.py", words)
      }
      Task::Compare(Words { words }) => self.becomes("xtask/bench/bench.py", words),
      Task::Kit(Words { words }) => self.becomes("xtask/check/kit.py", words),
      Task::Stories(Words { words }) => self.becomes("xtask/check/stories.py", words),
      Task::Eye(Words { words }) => self.becomes("xtask/check/eye.py", words),
      Task::Probe(Words { words }) => self.becomes(".agents/skills/testing/probe.py", words),
      Task::Log(Words { words }) => self.becomes("xtask/check/log.py", words),
      Task::Lessons(Words { words }) => self.becomes("xtask/check/lessons.py", words),
      Task::Cores(Words { words }) => self.becomes("xtask/check/cores.py", words),
      Task::Run { words } => {
        if !self.cargo(&["build", "-q", "-j", "4", "-p", "furb"])? {
          return Ok(false);
        }
        bail!("furb: {}", Command::new(self.root.join("target/debug/furb")).args(words).exec())
      }
      Task::Bench { names } => self.script("xtask/check/all.py", ["--bench".to_owned()].into_iter().chain(names)),
      Task::New { part: Part::Kit { name } } => kit::new(&self.root, &name),
      Task::Release { out } => self.script("xtask/dist.py", out),
    }
  }
}

fn main() -> ExitCode {
  let Cli { task } = Cli::parse();
  match Repo::here().and_then(|repo| repo.does(task)) {
    Ok(true) => ExitCode::SUCCESS,
    Ok(false) => ExitCode::FAILURE,
    Err(why) => {
      eprintln!("cargo xtask: {why:#}");
      ExitCode::FAILURE
    }
  }
}
