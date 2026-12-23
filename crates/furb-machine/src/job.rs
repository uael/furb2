//! Runs commands that go on when furb is killed.
//!
//! A *job* is one command with a folder of its own. furb starts a *supervisor* for it, a second process that runs the command, holds it to
//! its time limit, and writes into the folder how it ended. A kill of furb touches neither of them.
//!
//! 1. [`make`] writes the folder, which says what to run. Nothing runs yet.
//! 2. [`run`] starts a supervisor and waits for the end. After a restart, furb calls it again with the same folder. It then waits for the
//!    supervisor that still runs, or reads the end that this one left.
//! 3. [`stop`] asks a job to end early. The job is over only when [`run`] says so.
//!
//! When a supervisor is killed, the command goes on, and [`run`] starts another one. That one waits for what still runs, under the same
//! time limit, and hears a [`stop`]. It never starts the command again: a command runs at most once. Only the exit code is lost, as
//! [`How::Lost`].
//!
//! When the folder of a job is moved or deleted, nobody can hear of the command any more, so the supervisor ends it. When something else
//! than the command filled the disk, the supervisor waits for room to write how the command ended.
//!
//! In the folder stands `stdin`, what the command reads, when [`make`] was given it. The command writes `out`, and `err` when
//! [`Spec::apart`] is set. Both grow while it runs, and [`more`] reads along. All other files belong to the supervisor.

use puns::{Pun, num::i32le};
use serde::{Deserialize, Serialize};
use std::{io, path::{Path, PathBuf}};

mod folder;
mod supervisor;
mod output;

/// What a job runs.
#[derive(Debug, Serialize, Deserialize)]
pub struct Spec {
  /// The program and its arguments. No shell reads them.
  pub program: Vec<String>,
  /// The folder in which it runs.
  pub cwd: PathBuf,
  /// Variables that it gets on top of those of furb.
  pub env: Vec<(String, String)>,
  /// The seconds after which it is ended, or nothing when it may run for ever. The time that the machine sleeps does not count, but it does
  /// for a supervisor that took over from one that was killed.
  pub timeout: Option<f64>,
  /// Whether stderr goes to a file of its own, `err`, and not to `out`.
  pub apart: bool,
}

/// The program that is started as a supervisor with the words `keep <folder>`, which it answers with a call of [`keep`]. furb gives itself.
#[derive(Clone, Debug)]
pub struct Supervisor(pub PathBuf);

/// How a job came to its end. The number of each case stands in a file, so it never changes.
#[derive(Pun, Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum How {
  /// The command ended by itself.
  Ended = 0,
  /// It ran past [`Spec::timeout`] and was ended.
  Late = 1,
  /// It was ended by [`stop`], or it had not begun when [`stop`] came and never ran.
  Stopped = 2,
  /// It could not be started. `out` says why.
  Failed = 3,
  /// Its supervisor was killed, so nobody has its exit code. It runs no more.
  Lost = 4,
  /// It wrote more than 1 GiB, or left the disk with no room, and was ended. `out` and `err` are then cut to their first 16 MiB.
  Full = 5,
}

/// The end of a job, as its file `end` holds it.
#[derive(Pun, Clone, Copy, Debug)]
#[repr(C)]
pub struct End {
  /// What brought it about.
  pub how: How,
  /// Whether processes that the command started still run. Nobody waits for them or stops them.
  pub left: bool,
  /// The exit code, or 128 and the number of the signal that ended the command. It has a meaning with [`How::Ended`], and is 127 with
  /// [`How::Failed`].
  pub code: i32le,
}

/// What a command wrote, as far as an agent can hold it.
#[derive(Debug)]
pub struct Output {
  /// All of it, or its two ends.
  pub text: String,
  /// Whether the middle is left out. The file still holds all.
  pub cut: bool,
}

/// Makes the folder of a job whole, with each of `files` in it by its name. One that stands already stays as it is, so a second call after
/// a kill does no harm.
pub fn make(folder: &Path, spec: &Spec, files: &[(&str, &[u8])]) -> io::Result<()> { folder::make(folder, spec, files) }

/// Runs a job to its end, or waits for the end when it runs already. It needs a runtime of compio. Dropping the future stops nothing.
///
/// It gives up when five supervisors in a row were killed, and says so for a person, with what they wrote. A part of the command may then
/// still run.
pub async fn run(folder: &Path, supervisor: &Supervisor) -> Result<End, String> { folder::run(folder, supervisor).await }

/// Asks a job to end, and returns at once. A job that has ended, or that has no folder, is left alone.
///
/// The command and what it started in its process group get the signal TERM, and what is left of them gets KILL once the command itself has
/// ended, or after two seconds. The wish is written down first, so no kill loses it, and a command that has not begun never runs.
pub fn stop(folder: &Path) -> io::Result<()> { folder::stop(folder) }

/// Removes the folder of a job that is over. One of which a part still runs, as [`End::left`] says, stays as it is.
pub fn clear(folder: &Path) -> io::Result<()> { folder::clear(folder) }

/// Stops each job in the folder `jobs`, and waits until all have ended. It does not reach what a command left behind, which is
/// [`End::left`].
pub fn stop_all(jobs: &Path, supervisor: &Supervisor) -> io::Result<()> { folder::stop_all(jobs, supervisor) }

/// Stops a job, waits until it has ended, and removes its folder. A job that has no folder is left alone.
///
/// A folder that is removed while its supervisor lives comes back with the end that the supervisor writes, so remove none by other means.
pub fn remove(folder: &Path, supervisor: &Supervisor) -> io::Result<()> { folder::remove(folder, supervisor) }

/// Reads `out` or `err` as text. Of more than 1 MiB it gives the first and the last 512 KiB, and between them a line that says how much is
/// left out and where all of it stands. A file that cannot be read gives the reason in its place, in brackets.
pub fn output(path: &Path) -> Output { output::output(path) }

/// Reads what came into `out` after the byte `from`, at most 64 KiB, and gives it with the place from which to read next, or nothing when
/// nothing came. A character that is only half written waits for the next call.
pub fn more(path: &Path, from: u64) -> Option<(String, u64)> { output::more(path, from) }

/// The whole life of a supervisor, for the program of [`Supervisor`] alone: it takes the process out of its session, and relies on the lock
/// that [`run`] gives it as stdin. It needs a runtime of compio.
pub async fn keep(folder: &Path) -> io::Result<()> { supervisor::keep(folder).await }
