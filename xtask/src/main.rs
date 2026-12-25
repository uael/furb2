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
  /// Land your paths of the main folder, the one way into main: build, move main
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
  /// Bring the release of a commit into target/dist, built and proved at GitHub for each system
  Release {
    /// The commit [default: the last one]
    commit: Option<String>,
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
  /// List each check, when it runs and what it reads
  #[arg(long, group = "which", num_args = 0, default_missing_value = "--list")]
  list: Option<String>,
}

#[derive(Args)]
struct Land {
  /// With a title, the files of this folder of yours, each at its path, merged into main of now: for what others play or have open while yours is half done
  #[arg(long, value_name = "FOLDER", requires = "what")]
  over: Option<String>,
  /// Bring main to target/ready at once, with what a person cannot do without it, since each move stops his session for some 20 s. Without it target/ready moves once in 30 minutes
  #[arg(long, value_name = "'WHAT A PERSON CANNOT DO'")]
  now: Option<String>,
  /// A title, and these paths as they stand in the main folder, with nothing else that is open there. Or `origin/main` for what origin has and main lacks, or `main` to build and try it once more
  #[arg(value_name = "'TITLE' PATH..", required = true)]
  what: Vec<String>,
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

  /// Goes on as such a program, so the exit code is its own. One that takes over a minute says where it stands and ends.
  fn becomes(&self, file: &str, words: impl IntoIterator<Item = String>) -> Result<bool> {
    bail!("uv: {}", self.python(file, words).env("FURB_MOST", "60").env("PYTHONPATH", self.root.join("xtask/check/stacks")).exec())
  }

  /// Runs cargo on this tree behind all that a person does, and says whether it held.
  fn cargo(&self, words: &[&str]) -> Result<bool> {
    let mut cargo = Command::new("nice");
    Ok(cargo.args(["-n", "10", "cargo"]).args(words).current_dir(&self.root).status().context("cargo")?.success())
  }

  /// Does a task, and says whether all held.
  fn does(&self, task: Task) -> Result<bool> {
    match task {
      Task::Check(Check { names, quick, list }) => self.script("xtask/check/all.py", [quick, list].into_iter().flatten().chain(names)),
      Task::Lint { fix } => {
        if fix {
          self.cargo(&["clippy", "-q", "--target-dir", "target/lint", "--fix", "--allow-dirty", "--allow-staged", "--workspace", "--all-targets"])?;
        }
        self.script("xtask/check/all.py", ["lint".to_owned()])
      }
      Task::Land(Land { what, over, now }) => {
        let over = over.into_iter().flat_map(|folder| ["--over".to_owned(), folder]);
        self.script("xtask/check/land.py", what.into_iter().chain(now.map(|what| format!("--now={what}"))).chain(over))
      }
      Task::Try { .. } => {
        let words = env::args().skip_while(|word| word != "try").skip(1); // clap takes a first `--` away
        self.becomes(".agents/skills/testing/trial.py", words)
      }
      Task::Compare(Words { words }) => self.script("xtask/bench/bench.py", words),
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
      Task::Release { commit } => self.script("xtask/dist.py", commit),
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
