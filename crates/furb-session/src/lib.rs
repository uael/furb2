//! The loop that owns a session: who may do what in it, and what follows from each thing that happens.
//!
//! A *session* is one folder of work in which people and agents call. An *agent* is one model with its living Python, its *sandbox*. An *event* is
//! what an agent hears, such as an ask or the end of a command. A *call* is what it then asks of the world, such as a command, a reply of
//! its model or a new agent.
//!
//! # How a session goes on
//!
//! One thread runs one loop. It takes one thing that ended at a time, so nothing in a session needs a lock:
//! 1. An agent that rests takes the next event of its queue, and its sandbox makes one step.
//! 2. The log keeps the event with all calls of that step, or none of them.
//! 3. Only then the calls start, and what clients have not read yet goes to them.
//! 4. The end of a call is an event for the agent that asked for it.
//!
//! So a kill at any moment loses nothing. The next start reads the log, opens each sandbox from its saved pages and the events since, and
//! starts again each call that is still open. A command that ran on in the meantime is found, not run twice.
//!
//! # What can go wrong
//!
//! - A step that computes too long or fails is undone, and its agent reads why. An agent that cannot step at all stands still, each client is
//!   told so, and all other agents go on.
//! - A call that cannot be done ends with the reason, which its agent reads.
//! - With no room on the disk no event is taken, each client is told so, and all goes on by itself once there is room.
//! - When the machine goes down, each command ends with it. Its agent reads so at the next start, and people read once what was cut.
//! - A log that is damaged ends the loop and is set aside. The next start goes on from its last spare, and the agent hears what it lost.
//! - When the folder of the session is moved or deleted the loop ends, since nobody would find there what it keeps.
//! - Beside that only a failure of the log or of the home of furb ends the loop, with a [`Fault`].
//!
//! # How a newer build gets an open session
//!
//! A newer build gets a session only from the one before, which serves it. That one starts the newer build in a folder of its own, where
//! [`Session::take`] goes on in a [`copy`] of the logs. When each agent goes on there, the process that serves becomes the newer build between
//! two steps, and commands and replies run on. The same program in another folder is the same build, with the texts that stand there, so the
//! session takes these and nothing begins again. A build that cannot open the session leaves it to the one before, so [`Build::begin`] comes
//! before [`Session::new`], and [`Build::failed`] after a session that ended with a fault.
//!
//! # Who may do what
//!
//! One file beside the agents, `people.json`, holds the right of each person. A session looks there before it takes a line of a client, and
//! refuses one that the right of its person does not cover. So a changed right counts at once, whatever an agent does then.
//!
//! What clients may say, and what they read, stands in [`furb_protocol`].

pub use furb_machine::{Fault, Result};

use compio::net::UnixListener;
use furb_agent::Interpreter;
use furb_config::Shipped;
use furb_machine::{files::{Outcome, Places}, job::Supervisor};
use std::{path::{Path, PathBuf}, rc::Rc};

mod build;
mod call;
mod client;
mod crash;
mod disk;
#[path = "../../count.rs"]
mod count;
mod home;
mod host;
mod kept;
mod look;
mod paths;
mod people;
mod pool;
mod session;
mod trial;
mod work;

/// A session, read from the logs of its agents. Nothing of it runs before [`live`](Self::live).
pub struct Session(host::Host);

impl Session {
  /// Reads the session that stands in `folder`, or begins one there.
  ///
  /// `places` says in which folder its agents work, and `shipped` where the texts and the settings of furb stand. Hold the
  /// [lock](furb_protocol::Site::lock) of the session first: two loops on one log would each do what is open.
  pub fn new(folder: PathBuf, places: Places, shipped: Shipped, interpreter: Rc<Interpreter>) -> Result<Self> {
    host::Host::new(folder, places, shipped, interpreter).map(Self)
  }

  /// The same session, served by this build. One without a build changes no text of furb and is given to no newer one.
  #[must_use]
  pub fn on(self, build: Build) -> Self {
    Self(self.0.on(build.0))
  }

  /// Takes each step that waits, in a session that is a [`copy`]. Nothing leaves it. It gives each agent that cannot go on, with the reason.
  ///
  /// It writes into the copy alone, so a drop costs the session itself nothing.
  pub async fn take(self) -> Result<Vec<(String, String)>> {
    host::take(self.0).await
  }

  /// Runs the loop for the clients that come to `socket`, until the store fails.
  ///
  /// With `once` it also ends when stdin does, which is when the process that started it is gone. Commands of the session can still run
  /// then: end them by [`furb_machine::job::stop_all`]. A drop does the same as a kill, and the next session goes on from the log.
  pub async fn live(self, socket: UnixListener, once: bool) -> Result<()> {
    host::live(self.0, socket, once).await
  }
}

/// The build that serves a session.
pub struct Build(build::Build);

impl Build {
  /// Says that this build begins to serve the session in `place`, with its texts in `root`. When another build opened the session and did not
  /// give it over, this process becomes that one. `from` is where a newer build stands, when this one is the build before it.
  pub fn begin(place: &Path, root: &Path, from: Option<&Path>) -> Result<Self> {
    build::Build::begin(place, root, from).map(Self)
  }

  /// The one path by which the session has the texts of the build that serves it, whichever that is.
  ///
  /// Read them from here alone. The folder of a kit is a part of what an agent was given, so with a path for each build a landing that changed
  /// nothing gives each agent all of its kits again.
  pub fn texts(&self) -> &Path {
    self.0.texts()
  }

  /// This build cannot serve the session, so this process becomes the other one, until both have failed.
  pub fn failed(why: &str) -> Result<()> {
    build::failed(why)
  }

  /// The folder of the newest furb that opened a session of this `home` well and is another one than that in `root`. None stands there while
  /// the first one still works, or when each was built in its repository.
  pub fn before(home: &Path, root: &Path) -> Result<Option<PathBuf>> {
    kept::before(home, root)
  }

  /// Gives the session in `place` to the furb in `root`, in place of the program `now`, once its daemon ends. End it after this call, and look by
  /// [`Build::rolled`] whether it wrote its own note once more before it went.
  pub fn roll(place: &Path, root: &Path, now: &Path) -> Result<()> {
    build::roll(place, root, now)
  }

  /// The furb that a person went back to in the session in `place`, until a newer one opened it.
  pub fn rolled(home: &Path, place: &Path) -> Option<PathBuf> {
    build::rolled(home, place)
  }

  /// What the first agent of a session tells people once it went back.
  pub const ROLLED: &str = build::ROLLED;

  /// Lets a build that did not open the session, or that a person went back from, be tried again by the next daemon.
  pub fn again(place: &Path) -> Result<()> {
    build::again(place)
  }
}

/// What keeps the jobs of a session: this build, also when another file stands in its place by now.
pub fn supervisor() -> Outcome<Supervisor> {
  build::supervisor()
}

/// Gives `folder` a copy of the session in `from`, for [`Session::take`].
pub fn copy(from: &Path, folder: &Path) -> Result<()> {
  host::copy(from, folder)
}

/// Plays the past of an agent on another text, as the `ask.json` of `folder` says, and prints what came of it as one line. A drop prints
/// nothing.
pub async fn test_on_past(folder: &Path, interpreter: Rc<Interpreter>) -> Result<()> {
  trial::run(folder, interpreter).await
}

/// Gives each agent in use in a session the texts of this build that it lacks, in a copy of it that is thrown away.
///
/// It prints a line for each, `[name, why it cannot go on]`, and gives whether all can. It writes nothing into the session, whose daemon may go on meanwhile, and asks no model.
pub fn fits(folder: &Path, places: &Places, shipped: &Shipped, interpreter: impl Fn() -> Result<Interpreter> + Sync) -> Result<bool> {
  trial::fits(folder, places, shipped, interpreter)
}
