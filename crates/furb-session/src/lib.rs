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
//! - A log that is damaged ends the loop and is set aside. The next start goes on from its last spare, and the agent hears what it lost.
//! - When the folder of the session is moved or deleted the loop ends, since nobody would find there what it keeps.
//! - Beside that only a failure of the log or of the home of furb ends the loop, with a [`Fault`].
//!
//! Who may do what stands in one file beside the agents, `people.json`, and each line of each client is held against it. So a right counts at once,
//! whatever an agent does then.
//!
//! What clients may say, and what they read, stands in [`furb_protocol`].

use compio::net::UnixListener;
use furb_agent::Interpreter;
use furb_config::Shipped;
use furb_machine::files::Places;
use std::{io, path::PathBuf, rc::Rc, result};

mod call;
mod client;
mod disk;
#[path = "../../count.rs"]
mod count;
mod fault;
mod host;
mod look;
mod people;
mod pool;
mod session;
mod work;

/// Why a session cannot begin or go on, in words for a person.
#[derive(Debug, thiserror::Error)]
pub enum Fault {
  /// A file or a folder, by its path, and what the system said of it.
  #[error("{0}: {1}")]
  File(String, io::Error),
  /// The log cannot be read or written.
  #[error(transparent)]
  Log(#[from] furb_log::Fault),
  /// The log or an agent gave a text that is no JSON.
  #[error("a text that is no JSON: {0}")]
  Json(#[from] serde_json::Error),
  /// The box in which agents run failed.
  #[error(transparent)]
  Agent(#[from] furb_agent::Fault),
  /// A text of furb or of a kit cannot be read.
  #[error(transparent)]
  Config(#[from] furb_config::Fault),
  /// Anything else that cannot be, such as a past that does not run again as the log holds it.
  #[error("{0}")]
  Refused(String),
}

/// What a session gives, or why it cannot go on.
pub type Result<T, E = Fault> = result::Result<T, E>;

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

  /// Runs the loop for the clients that come to `socket`, until the store fails.
  ///
  /// With `once` it also ends when stdin does, which is when the process that started it is gone. Commands of the session can still run
  /// then: end them by [`furb_machine::job::stop_all`].
  pub async fn live(self, socket: UnixListener, once: bool) -> Result<()> {
    host::live(self.0, socket, once).await
  }
}
