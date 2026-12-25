//! What each client with a page shares, whatever draws it.
//!
//! A *window* shows one session on a [`face::Face`], such as a terminal. All that it draws and each key that it knows is Python, its *widgets*, which run in a sandbox of
//! their own. A person or a kit changes them while the window is open. This crate holds what the widgets cannot reach: the layout
//! of a page, the socket of the session, the clock and the disk.
//!
//! # How a window goes on
//!
//! It waits for a key, for a line of the session or for the next moment at which something is due. The widgets then make one step and give the
//! whole picture, and its face shows what changed.
//!
//! - One command links the window to its session, at home and through ssh alike. It starts the daemon when none runs, and the window starts it
//!   again when it ends.
//! - What a person began to write goes to the disk, so it outlives the window.
//! - Widgets that fail or compute too long are left out and begin again, and the window says so.
//! - Once something newer stands where the window came from, such as a program, a widget or a setting, it makes itself ready beside this one. The
//!   window then goes on as that, or stays as it is and says why.
//!
//! Only a key or a click of the person lets the widgets speak for him: what a session says never makes the window send something in his name.
//! Widgets start a program only out of the folder of a kit that he trusts. All kits share the sandbox, so each of them can start those of another.

pub use furb_machine::{Fault, Result};

use bumpalo::collections;
use furb_config::Shipped;
use furb_machine::files::Places;
use furb_protocol::Site;
use std::{path::{Path, PathBuf}, process::Command};

/// A list that lives as long as one step of the window does. Nothing in it is freed alone, so a value in it costs an addition, and the next
/// step finds the same memory.
pub type List<'a, T> = collections::Vec<'a, T>;

/// A text in that memory, as `format!` makes one.
#[macro_export]
macro_rules! text {
  ($arena:expr, $($words:tt)*) => { bumpalo::format!(in $arena, "{}", format_args!($($words)*)).into_bump_str() };
}

#[path = "../../count.rs"]
mod count;
pub mod face;
mod tree;
mod window;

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
  /// The first line that this command reads: it says which session is meant. Its first line back holds `opened` and
  /// `session`, or `why` it stays shut. A link that begins again puts that id before it as `stood`: a session of that name that was removed is made
  /// anew by no window, since that one would hold nothing of the work.
  pub open: &'a str,
  /// What a person calls the session, when it is on another machine.
  pub far: Option<&'a str>,
  /// The agent on whose work it opens. A window that a newer build takes over stays where the person went since.
  pub agent: Option<&'a str>,
  /// The words that open one more window on this session, from any folder and with any environment. `--agent` and a name can follow.
  pub words: &'a [String],
  /// The path by which furb was started, so a newer build that takes its place there is found. On Linux it is the file behind a link.
  pub program: &'a Path,
  /// Makes what shows the window and hears the person, once the session is reached.
  pub face: &'a dyn Fn() -> Result<Box<dyn face::Face>>,
  /// The program of the furb that serves the session. The window goes over once that is another one.
  pub runs: &'a dyn Fn() -> PathBuf,
}

/// Opens the window of a session, and returns once the person closes it. Its face is gone then.
pub fn open(here: &Here<'_>) -> Result<()> { window::open(here) }
