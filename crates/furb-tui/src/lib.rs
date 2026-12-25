//! The terminal as a face of a window.
//!
//! It turns pages into the bytes that change what stands on the screen, and the bytes of keys, the mouse and the terminal itself into inputs. Its unit
//! is a column. It knows no session, no widget and no layout: those stand in [`furb_client`].

use furb_client::{Result, face::Face};

mod term;

#[path = "../../count.rs"]
mod count;

/// Takes the terminal of this process until the face is dropped, which then stands as it stood before.
pub fn enter() -> Result<Box<dyn Face>> { Ok(Box::new(term::Term::enter()?)) }

/// Gives back a terminal that a window left for the next one, which then never opened. Say it before any word of furb to a person.
pub fn gives_back() { term::gives_back() }
