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
//! # How a newer furb gets an open session
//!
//! A furb is one folder, its program with its texts, and a session names the one that it runs on and the one before. When another one stands where
//! newer ones appear, a process of its own makes it [ready](warm). Then the process that serves becomes that one between two steps, and commands and replies
//! run on. The same program in another folder reads the texts there, and nothing begins again. When an agent does not open in the new one, or a step fails in
//! furb itself, the session goes back to the furb before, whole. An event that fails in both is the fault of neither, so the newer one begins again.
//! [`Build::begin`] comes before [`Session::new`], and [`Build::failed`] after a session that ended with a fault.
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
mod far;
#[path = "../../count.rs"]
mod count;
mod home;
mod host;
mod look;
mod paths;
mod people;
mod pool;
mod session;
mod work;

/// A session, read from the logs of its agents. Nothing of it runs before [`live`](Self::live).
pub struct Session(host::Host);

impl Session {
  /// Reads the session that `build` serves, or begins it there.
  ///
  /// `places` says in which folder its agents work, and `shipped` where the texts and the settings of furb stand.
  pub fn new(places: Places, shipped: Shipped, interpreter: Rc<Interpreter>, build: Build) -> Result<Self> {
    host::Host::new(places, shipped, interpreter, build.0).map(Self)
  }

  /// Runs the loop for the clients that come to `socket`, until the store fails.
  ///
  /// With `once` it also ends when stdin does, which is when the process that started it is gone. Commands of the session can still run
  /// then: end them by [`furb_machine::job::stop_all`]. A drop does the same as a kill, and the next session goes on from the log.
  pub async fn live(self, socket: UnixListener, once: bool) -> Result<()> {
    host::live(self.0, socket, once).await
  }
}

/// The furb that serves a session.
pub struct Build(build::Build);

impl Build {
  /// Says that this furb begins to serve the session in `place`, with its texts in `root`. Its caller holds the
  /// [lock](furb_protocol::Site::lock) of the session, since two loops on one log would each do what is open. When the session went back from this furb, this process becomes the one before it.
  pub fn begin(place: &Path, root: &Path) -> Result<Self> { build::Build::begin(place, root).map(Self) }

  /// The one path by which the session has the texts of the furb that serves it, whichever that is.
  ///
  /// Read them from here alone. The folder of a kit is a part of what an agent was given, so with a path for each furb a landing that changed
  /// nothing gives each agent all of its kits again.
  pub fn texts(&self) -> PathBuf { self.0.texts() }

  /// The folder of the furb that serves the session.
  pub fn root(&self) -> &Path { self.0.root() }

  /// The session in `place` ended with this fault. When it was not open yet, this process becomes the furb before.
  pub fn failed(place: &Path, why: &str) -> Result<()> { build::failed(place, why) }

  /// Gives the session in `place` to the furb before, once its daemon ends, and says which program that is. A session that went back goes forth again, and
  /// one that never had another furb takes the newest one in which another session was open. End the daemon after this call, and look by [`Build::rolled`]
  /// whether it wrote its own note once more before it went.
  pub fn roll(place: &Path) -> Result<Option<PathBuf>> { build::roll(place) }

  /// The program of the furb to which the session in `place` went back, until a newer one begins, and the path at which that one appears.
  pub fn rolled(place: &Path) -> Option<(PathBuf, PathBuf)> { build::rolled(place) }

  /// What the first agent of a session tells people once a person took it back.
  pub const ROLLED: &str = build::ROLLED;

  /// Lets a furb that the session left be tried again by the next daemon.
  pub fn again(place: &Path) -> Result<()> { build::again(place) }
}

/// The folder of the furb whose program this is, or nothing when no folder above it holds the texts.
pub fn folder(program: &Path) -> Option<&Path> { build::folder(program) }

/// What keeps the jobs of a session: this furb, or the newest one when its folder is gone.
pub fn supervisor() -> Outcome<Supervisor> { build::supervisor() }

/// Makes what the first start of this furb in the folder `session` waits for, and says whether its texts run on this machine. It writes into the home
/// of furb alone, and a drop leaves nothing half done.
pub async fn warm(places: Places, shipped: Shipped, interpreter: Rc<Interpreter>, session: PathBuf) -> Result<()> {
  home::warm(places, shipped, interpreter, session).await
}
