//! face: the one border between what each window shares and what draws it. A window gives its face whole pages and acts, and hears inputs. It knows
//! no byte of a terminal, no pixel and no font. All that crosses is numbers and texts, so a page can also go to another process or machine.
use crate::{List, Result, tree::Tree};
use bumpalo::Bump;
use indexmap::IndexSet;
use std::os::fd::BorrowedFd;

pub(super) const BOLD: u16 = 1;
pub(super) const DIMMED: u16 = 2;
pub(super) const ITALIC: u16 = 4;
pub(super) const UNDER: u16 = 8;
pub(super) const STRIKE: u16 = 16;
pub(super) const REVERSE: u16 = 32;
/// The caret stands on this cell.
pub(super) const CARET: u16 = 64;
/// No ground at all, also inside of a box that has one: what the face has there shows, which can be a picture or a color that nobody told.
pub(super) const OPEN: u32 = 1 << 25;
/// The second half of a wide cell.
pub(super) const HALF: u32 = 0;
/// A glyph from here on is a sign of several characters, by its number.
pub(super) const CLUSTERS: u32 = 0x11_0000;

/// A color is 0 for that of the face, else red, green and blue under a bit that says so.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(super) struct Style {
  pub(super) ink: u32,
  pub(super) paper: u32,
  pub(super) marks: u16,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) struct Cell {
  pub(super) glyph: u32,
  pub(super) style: Style,
  /// Where the name stands that a press here has, or 0.
  pub(super) on: u32,
  pub(super) wide: u8,
}

/// The signs of several characters.
pub(super) type Signs = IndexSet<Box<str>>;

/// What stands on the screen now, whole and with its last colors: hover, a selection and what moves by itself are in it.
pub(super) struct Page<'a> {
  /// Row by row, each of `wide` cells.
  pub(super) cells: &'a [Cell],
  pub(super) wide: usize,
  pub(super) signs: &'a Signs,
  /// The column and the row of the caret.
  pub(super) caret: Option<(usize, usize)>,
}

/// How much a face can show.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) struct Room {
  pub(super) wide: usize,
  pub(super) high: usize,
  /// The width and the height of a cell in pixels, for a face that draws images.
  pub(super) cell: Option<(u16, u16)>,
}

/// What came from the person or from the face itself.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(super) struct Input<'a> {
  /// `key`, `release` of a key where the face tells it, `type`, `paste`, `focused`, `paper` for its color, `draws` when it draws images, `releases` when it tells each `release`, `turned` when it went light or dark,
  /// `resized`, or of the mouse `down`, `up`, `drag`, `move`, `menu`, `wheelup` or `wheeldown`. What says nothing to a window gives no word.
  pub(super) what: &'static str,
  pub(super) text: &'a str,
  /// The column and the row of the mouse.
  pub(super) at: (usize, usize),
}

/// What a window asks of its face beside a page.
pub(super) enum Act<'a> {
  /// Tell again what each new sandbox must hear, which comes as inputs: `releases` and `paper`.
  Asks,
  /// Say this until the first page, where nothing else would say why none comes.
  Waits(&'a str),
  /// The shape of the pointer.
  Pointer(&'static str),
  /// What a widget asks by a word that the window leaves to its face, with what stood behind that word:
  /// `copy` puts a text into the clipboard, which comes in base64. `title` names the window. `notify` calls a person who looks elsewhere.
  /// `status` tells the state of the agents in one word, and more of it in base64. `image` draws a PNG in base64 where the signs with a number stand:
  /// that number, how many columns and how many rows. With no bytes the face lets go of it.
  Asked(&'a str, Tree<'a>, Tree<'a>),
  /// Another process goes on with this face: leave it as it stands.
  Over,
}

/// What shows a window and hears its person. It stays with one window at a time.
pub(super) trait Face: Send {
  fn room(&self) -> Room;
  /// Show this page. A face keeps the last one, and finds what changed.
  fn shows(&mut self, page: &Page<'_>) -> Result<()>;
  /// What the window waits for: its inputs, and what ends it.
  fn waits(&self) -> [BorrowedFd<'_>; 2];
  /// When `read` has something to say though nothing more came.
  fn due(&self) -> Option<f64>;
  /// What came, where `came` says that there is more to read. Nothing says that the face is gone or that the window shall end.
  fn read<'a>(&mut self, came: bool, arena: &'a Bump) -> Option<List<'a, Input<'a>>>;
  fn does(&mut self, act: Act<'_>) -> Result<()>;
  /// This page in words of this kind of face, which the next window shows by `begins` until it has one of its own.
  fn leaves(&self, page: &Page<'_>) -> String;
  fn begins(&mut self, left: &str) -> Result<()>;
}

/// Write what a cell shows.
pub(super) fn put(signs: &Signs, to: &mut String, glyph: u32) {
  match glyph.checked_sub(CLUSTERS) {
    Some(at) => to.push_str(usize::try_from(at).ok().and_then(|at| signs.get_index(at)).map_or(" ", |sign| sign)),
    None => to.push(char::from_u32(glyph).unwrap_or(' ')),
  }
}
