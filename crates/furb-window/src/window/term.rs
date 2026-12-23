//! term: the terminal of the person. It is raw while the window is open and as it was afterwards, and its bytes become keys with names.
use crate::{Fault, Result, arena::{Arena, List}};
use rustix::{io::{self as calls, Errno}, termios::{self, OptionalActions, Termios}};
use std::{borrow::Cow, fmt, io::{self, IsTerminal as _, Stdin, Write as _}, path::Path};

/// The other screen, paste as one text, the mouse with each of its moves, the focus, wide signs as one, the size as it changes, keys with
/// their names and with their release, and what color the paper has.
const ENTER: &str = "\x1b[?1049h\x1b[?2004h\x1b[?1000h\x1b[?1002h\x1b[?1003h\x1b[?1006h\x1b[?1004h\x1b[?2027h\x1b[?2048h\x1b[?2031h\x1b[>3u\x1b[2J";
const LEAVE: &str = "\x1b]22;\x1b\\\x1b]7501;state=clear\x1b\\\x1b[<u\x1b[?2031l\x1b[?2048l\x1b[?2027l\x1b[?1004l\x1b[?1006l\x1b[?1003l\x1b[?1002l\x1b[?1000l\x1b[?2004l\x1b[0m\x1b[?25h\x1b[?1049l";
const PAPER: &str = "\x1b]11;?\x1b\\";
const PASTE_ENDS: &[u8] = b"\x1b[201~";

pub(crate) struct Term {
  stdin: Stdin,
  was: Termios,
  rest: Vec<u8>,
}

#[derive(Debug, PartialEq, Eq)]
pub(crate) enum Input<'a> {
  Key(&'a str),
  /// A key that went up again. A terminal that does not tell it gives none.
  Release(&'a str),
  Text(&'a str),
  Paste(&'a str),
  Mouse { what: &'static str, x: usize, y: usize },
  Focus(bool),
  Paper(&'a str),
  /// The terminal turned light or dark.
  Turned,
  /// Bytes that say nothing to a window.
  Nothing,
}

fn at(why: impl Into<io::Error>) -> Fault {
  Fault::at(Path::new("the terminal"))(why.into())
}

impl Term {
  pub(crate) fn enter() -> Result<Self> {
    let stdin = io::stdin();
    if !stdin.is_terminal() || !io::stdout().is_terminal() {
      return Err(Fault::Refused("the window needs a terminal. In a script, use: furb ask <text>".to_owned()));
    }
    let was = termios::tcgetattr(&stdin).map_err(at)?;
    let mut raw = was.clone();
    raw.make_raw();
    termios::tcsetattr(&stdin, OptionalActions::Now, &raw).map_err(at)?;
    let term = Self { stdin, was, rest: Vec::new() };
    term.write(ENTER.as_bytes())?;
    term.ask()?;
    Ok(term)
  }

  /// Ask for the color of the paper, which comes as an input.
  pub(crate) fn ask(&self) -> Result<()> {
    self.write(PAPER.as_bytes())
  }

  pub(crate) fn stdin(&self) -> &Stdin {
    &self.stdin
  }

  pub(crate) fn size(&self) -> (usize, usize) {
    termios::tcgetwinsize(&self.stdin).ok().filter(|size| size.ws_col > 0).map_or((80, 24), |size| (usize::from(size.ws_col), usize::from(size.ws_row)))
  }

  #[expect(clippy::unused_self, reason = "only an open terminal is written to")]
  pub(crate) fn write(&self, bytes: &[u8]) -> Result<()> {
    let mut out = io::stdout().lock();
    out.write_all(bytes).and_then(|()| out.flush()).map_err(at)
  }

  /// What was typed. Nothing says that the terminal is gone.
  pub(crate) fn read<'a>(&mut self, arena: Arena<'a>) -> Option<List<'a, Input<'a>>> {
    let mut bytes = [0; 1 << 14];
    match calls::read(&self.stdin, &mut bytes) {
      Ok(0) => return None,
      Ok(size) => self.rest.extend_from_slice(bytes.get(..size).unwrap_or_default()),
      Err(Errno::INTR | Errno::AGAIN) => {}
      Err(_) => return None,
    }
    let (mut got, mut rest) = (arena.list(), &*arena.all(self.rest.iter().copied()).leak());
    while let Some((input, size)) = next(rest, arena) {
      rest = rest.get(size..).unwrap_or_default();
      // Of many moves that come at once only the last one counts.
      if let (Input::Mouse { what: what @ ("move" | "drag"), .. }, Some(Input::Mouse { what: before, .. })) = (&input, got.last())
        && what == before
      {
        got.pop();
      }
      if input != Input::Nothing {
        got.push(input);
      }
    }
    self.rest.drain(..self.rest.len() - rest.len());
    Some(got)
  }

  /// Whether an escape came alone, which is a key too. What goes on after it is a sequence, and the rest of that still comes, however late.
  pub(crate) fn halves(&self) -> bool {
    self.rest == [0x1b]
  }

  /// Nothing came after the escape, so it is the key.
  pub(crate) fn escape(&mut self) -> Input<'static> {
    self.rest.clear();
    Input::Key("esc")
  }
}

impl Drop for Term {
  fn drop(&mut self) {
    let left = self.write(LEAVE.as_bytes()).is_ok();
    let back = termios::tcsetattr(&self.stdin, OptionalActions::Flush, &self.was).is_ok();
    debug_assert!(left && back, "the terminal is gone");
  }
}

/// The first input of these bytes with its size, or nothing while it is not whole.
fn next<'a>(bytes: &'a [u8], arena: Arena<'a>) -> Option<(Input<'a>, usize)> {
  let (first, rest) = bytes.split_first()?;
  match first {
    0x1b => match rest.first()? {
      b'[' => sequence(bytes, arena),
      b'O' => rest.get(1).map(|end| (letter(*end, 0, arena), 3)),
      b']' | b'P' | b'_' => told(bytes, arena),
      0x1b => Some((Input::Key("esc"), 1)),
      _ => {
        let (input, size) = next(rest, arena)?;
        let input = match input {
          Input::Text(text) => {
            let sign = text.chars().next()?;
            return Some((Input::Key(if sign == ' ' { "alt+space" } else { arena.text(format_args!("alt+{sign}")) }), 1 + sign.len_utf8()));
          }
          Input::Key(name) => Input::Key(arena.text(format_args!("alt+{name}"))),
          other @ (Input::Release(_) | Input::Paste(_) | Input::Mouse { .. } | Input::Focus(_) | Input::Paper(_) | Input::Turned | Input::Nothing) => other,
        };
        Some((input, size + 1))
      }
    },
    0x00..0x20 | 0x7f => Some((Input::Key(control(*first, arena)), 1)),
    _ => {
      let end = bytes.iter().position(|byte| *byte < 0x20 || *byte == 0x7f).unwrap_or(bytes.len());
      let whole = bytes.get(..end)?;
      match str::from_utf8(whole) {
        Ok(text) => Some((Input::Text(text), end)),
        Err(why) if why.valid_up_to() > 0 => Some((Input::Text(str::from_utf8(whole.get(..why.valid_up_to())?).ok()?), why.valid_up_to())),
        Err(why) => why.error_len().map(|size| (Input::Nothing, size)),
      }
    }
  }
}

fn control(byte: u8, arena: Arena<'_>) -> &str {
  match byte {
    b'\r' => "enter",
    b'\t' => "tab",
    0x7f => "backspace",
    0x00 => "ctrl+space",
    0x1c..=0x1f => arena.text(format_args!("ctrl+{}", char::from(byte + 0x40))),
    _ => arena.text(format_args!("ctrl+{}", char::from(byte + 0x60))),
  }
}

/// The name of a key with what is held beside it, as a terminal counts it: one more than the sum of its bits.
fn held<'a>(name: &'a str, held: u32, arena: Arena<'a>) -> Input<'a> {
  let bits = held.saturating_sub(1) % 16;
  let [ctrl, alt, command, shift] = [(4, "ctrl+"), (2, "alt+"), (8, "super+"), (1, "shift+")].map(|(bit, word)| if bits & bit == 0 { "" } else { word });
  Input::Key(if bits == 0 { name } else { arena.text(format_args!("{ctrl}{alt}{command}{shift}{name}")) })
}

fn letter(end: u8, mods: u32, arena: Arena<'_>) -> Input<'_> {
  let name = match end {
    b'A' => "up",
    b'B' => "down",
    b'C' => "right",
    b'D' => "left",
    b'F' => "end",
    b'H' => "home",
    b'M' => "enter",
    b'P' => "f1",
    b'Q' => "f2",
    b'R' => "f3",
    b'S' => "f4",
    b'Z' => "shift+tab",
    _ => return Input::Nothing,
  };
  held(name, mods, arena)
}

/// A sequence that starts with `ESC [`.
fn sequence<'a>(bytes: &'a [u8], arena: Arena<'a>) -> Option<(Input<'a>, usize)> {
  let body = bytes.get(2..)?;
  let end = body.iter().position(|byte| (0x40..=0x7e).contains(byte))?;
  let (words, last, size) = (str::from_utf8(body.get(..end)?).unwrap_or_default(), *body.get(end)?, end + 3);
  if let Some(mouse) = words.strip_prefix('<') {
    return Some((moused(mouse, last), size));
  }
  let mut numbers = words.split(';').map(|word| word.split(':').next().and_then(|word| word.parse().ok()).unwrap_or(0));
  // Caps lock and num lock are held beside each key and change no name.
  let (one, mods) = (numbers.next().unwrap_or(0), numbers.next().map_or(0, |mods: u32| (mods.saturating_sub(1) & 0b11_1111) + 1));
  let up = words.split(';').nth(1).is_some_and(|word| word.ends_with(":3"));
  let input = match (last, one) {
    (b'~', 200) => {
      let text = bytes.get(size..)?;
      let end = text.windows(PASTE_ENDS.len()).position(|part| part == PASTE_ENDS)?;
      let text = match String::from_utf8_lossy(text.get(..end)?) {
        Cow::Borrowed(text) => text,
        Cow::Owned(text) => arena.copy(&text),
      };
      return Some((Input::Paste(text), size + end + PASTE_ENDS.len()));
    }
    (b'~', _) => {
      let name = match one {
        1 | 7 => "home",
        3 => "delete",
        4 | 8 => "end",
        5 => "pageup",
        6 => "pagedown",
        11..=15 => ["f1", "f2", "f3", "f4", "f5"].get(usize::try_from(one).ok()? - 11)?,
        17..=21 => ["f6", "f7", "f8", "f9", "f10"].get(usize::try_from(one).ok()? - 17)?,
        23 => "f11",
        24 => "f12",
        _ => return Some((Input::Nothing, size)),
      };
      held(name, mods, arena)
    }
    (b'u', _) => named(one, mods, arena),
    (b'I', _) => Input::Focus(true),
    (b'O', _) => Input::Focus(false),
    (b'n', _) if words.starts_with("?997") => Input::Turned,
    _ if words.starts_with('?') => Input::Nothing,
    _ => letter(last, mods, arena),
  };
  let input = match input {
    Input::Key(name) if up => Input::Release(name),
    Input::Text(sign) if up => Input::Release(if sign == " " { "space" } else { sign }),
    input @ (Input::Key(_) | Input::Release(_) | Input::Text(_) | Input::Paste(_) | Input::Mouse { .. } | Input::Focus(_) | Input::Paper(_) | Input::Turned | Input::Nothing) => input,
  };
  Some((input, size))
}

/// A key that the terminal gives by the number of its character.
fn named(code: u32, mods: u32, arena: Arena<'_>) -> Input<'_> {
  match code {
    9 => held("tab", mods, arena),
    13 | 57414 => held("enter", mods, arena),
    27 => held("esc", mods, arena),
    32 if mods > 2 => held("space", mods, arena),
    127 => held("backspace", mods, arena),
    57344..=63743 => Input::Nothing,
    _ => match char::from_u32(code) {
      Some(sign) if mods == 2 => Input::Text(arena.text(format_args!("{}", sign.to_uppercase()))),
      Some(sign) if mods < 2 => Input::Text(arena.text(format_args!("{sign}"))),
      Some(sign) => held(arena.text(format_args!("{sign}")), mods, arena),
      None => Input::Nothing,
    },
  }
}

fn moused(words: &str, last: u8) -> Input<'static> {
  let mut numbers = words.split(';').map(|word| word.parse::<usize>().unwrap_or(0));
  let (what, x, y) = (numbers.next().unwrap_or(0), numbers.next().unwrap_or(1), numbers.next().unwrap_or(1));
  let what = match what & !0b1_1100 {
    64 => "wheelup",
    65 => "wheeldown",
    0 if last == b'm' => "up",
    0 => "down",
    2 if last == b'M' => "menu",
    32 => "drag",
    35 => "move",
    _ => return Input::Nothing,
  };
  Input::Mouse { what, x: x.saturating_sub(1), y: y.saturating_sub(1) }
}

/// What the terminal answers of itself, up to its end mark. Only the color of the paper is of use.
fn told<'a>(bytes: &'a [u8], arena: Arena<'a>) -> Option<(Input<'a>, usize)> {
  let bell = bytes.iter().position(|byte| *byte == 7).map(|at| (at, at + 1));
  let mark = bytes.windows(2).skip(1).position(|two| two == b"\x1b\\").map(|at| (at + 1, at + 3));
  let (end, size) = [bell, mark].into_iter().flatten().min()?;
  let color = str::from_utf8(bytes.get(..end)?).ok().and_then(|said| said.strip_prefix("\x1b]11;rgb:"));
  let color = color.map(|color| arena.text(format_args!("#{}", fmt::from_fn(|to| color.split('/').filter_map(|part| part.get(..2)).try_for_each(|part| to.write_str(part))))));
  Some((color.filter(|color| color.len() == 7).map_or(Input::Nothing, Input::Paper), size))
}

#[cfg(test)]
mod tests {
  use super::*;
  use bumpalo::Bump;

  fn all(mut bytes: &'static [u8]) -> (Vec<Input<'static>>, usize) {
    let (mut got, arena) = (Vec::new(), Arena::of(Box::leak(Box::new(Bump::new()))));
    while let Some((input, size)) = next(bytes, arena) {
      got.push(input);
      bytes = &bytes[size..];
    }
    (got, bytes.len())
  }

  #[test]
  fn each_key_has_its_name_and_a_half_one_waits() {
    let bytes = "hé\r\x1b[13;2u\x1b[1;3D\x1bb\x03\x1b[99;5u\x1b[Z\x7f\x1bOP\x1b[3~\x1b[27u\x1b[1;".as_bytes();
    let names = ["enter", "shift+enter", "alt+left", "alt+b", "ctrl+c", "ctrl+c", "shift+tab", "backspace", "f1", "delete", "esc"];
    let want: Vec<Input> = [Input::Text("hé")].into_iter().chain(names.map(Input::Key)).collect();
    assert_eq!(all(bytes), (want, 4));
  }

  #[test]
  fn a_key_that_goes_up_is_no_second_press() {
    let up = Input::Release;
    let bytes = b"\x1b[32;1:3u\x1b[97;1:3u\x1b[97;65:3u\x1b[99;5:3u\x1b[1;1:3D\x1b[3;1:3~\x1b[1;1:2D\x1b[32;1:2u\x1b[32;1u\x1b[57441;2:3u";
    let want = [up("space"), up("a"), up("a"), up("ctrl+c"), up("left"), up("delete"), Input::Key("left"), Input::Text(" "), Input::Text(" "), Input::Nothing];
    assert_eq!(all(bytes), (want.into(), 0));
  }

  #[test]
  fn a_paste_is_one_text_whatever_it_holds() {
    let got = all(b"\x1b[200~one\r\x1b[A\x03two\x1b[201~x");
    assert_eq!(got, (vec![Input::Paste("one\r\x1b[A\x03two"), Input::Text("x")], 0));
    assert_eq!(all(b"\x1b[200~one\rtwo").0, []);
  }

  #[test]
  fn the_mouse_and_the_paper_are_read() {
    let got = all(b"\x1b[<64;3;4M\x1b[<0;1;2M\x1b]11;rgb:1e1e/2020/ffff\x1b\\");
    assert_eq!(got.0, [Input::Mouse { what: "wheelup", x: 2, y: 3 }, Input::Mouse { what: "down", x: 0, y: 1 }, Input::Paper("#1e20ff")]);
  }
}
