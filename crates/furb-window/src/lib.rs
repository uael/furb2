//! What a person sees when he types `furb`.
//!
//! A *window* shows one session in a terminal. All that it draws and each key that it knows is Python, its *widgets*, which run in a sandbox of
//! their own. A person or a kit changes them while the window is open. This crate holds what the widgets cannot reach: the terminal, the
//! socket of the session, the clock and the disk.
//!
//! # How a window goes on
//!
//! It waits for a key, for a line of the session or for the next moment at which something is due. The widgets then make one step and give the
//! whole picture, and only what changed goes to the terminal.
//!
//! - One command links the window to its session, at home and through ssh alike. It starts the daemon when none runs, and the window starts it
//!   again when it ends.
//! - What a person began to write goes to the disk, so it outlives the window.
//! - Widgets that fail or compute too long are left out and begin again, and the window says so.
//! - Once a newer build of furb stands in the place of this one, the window goes on as that build.
//!
//! Only a key or a click of the person lets the widgets speak for him: what a session says never makes the window send something in his name.

use bumpalo::collections;
use furb_config::Shipped;
use furb_machine::files::Places;
use furb_protocol::Site;
use std::{io, path::Path, process::Command, result};

/// A list that lives as long as one step of the window does. Nothing in it is freed alone, so a value in it costs an addition, and the next
/// step finds the same memory.
type List<'a, T> = collections::Vec<'a, T>;

/// A text in that memory, as `format!` makes one.
macro_rules! text {
  ($arena:expr, $($words:tt)*) => { bumpalo::format!(in $arena, "{}", format_args!($($words)*)).into_bump_str() };
}

#[cfg(test)]
#[path = "../../count.rs"]
mod count;
mod fault;
mod tree;
mod window;

/// Why a window cannot open or go on, in words for a person.
#[derive(Debug, thiserror::Error)]
pub enum Fault {
  /// A file or the terminal, and what the system said of it.
  #[error("{0}: {1}")]
  File(String, io::Error),
  /// The widgets gave a text that is no JSON.
  #[error("a text that is no JSON: {0}")]
  Json(#[from] serde_json::Error),
  /// The box in which the widgets run failed.
  #[error(transparent)]
  Agent(#[from] furb_agent::Fault),
  /// A text of furb or of a kit cannot be read.
  #[error(transparent)]
  Config(#[from] furb_config::Fault),
  /// Anything else that cannot be, such as a window with no terminal.
  #[error("{0}")]
  Refused(String),
}

/// What a window gives, or why it cannot go on.
pub type Result<T, E = Fault> = result::Result<T, E>;

/// Where all stands that a window needs.
pub struct Here<'a> {
  /// The session that it shows. For one on another machine it names the folder that keeps here what the window keeps, and no log.
  pub site: &'a Site,
  /// The texts and the settings of furb.
  pub shipped: &'a Shipped,
  /// The folders from which the settings are read.
  pub places: &'a Places,
  /// The folder of the interpreter, the Python in which the widgets run.
  pub interpreter: &'a Path,
  /// The folder that keeps the compiled interpreter.
  pub cache: &'a Path,
  /// Makes the command that joins its stdin and stdout to the socket of the session, such as `furb socket`, at home or through ssh. The word
  /// says whether it may ask the person for something, as ssh asks for a passphrase.
  pub link: &'a dyn Fn(bool) -> Command,
  /// The first line that this command reads: it says which session is meant. Its first line back holds `opened`, or `why` it stays shut.
  pub open: &'a str,
  /// What a person calls the session, when it is on another machine.
  pub far: Option<&'a str>,
}

/// Opens the window of a session, and returns once the person closes it. The terminal then stands as it stood before.
pub fn open(here: &Here<'_>) -> Result<()> { window::open(here) }
