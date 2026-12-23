//! term: the terminal of the person. It is raw while the window is open and as it was afterwards, and its bytes become keys with names.
use crate::fault::{Fault, Result};
use rustix::{io::{self as calls, Errno}, termios::{self, OptionalActions, Termios}};
use std::{io::{self, IsTerminal as _, Stdin, Write as _}, path::Path};

/// The other screen, paste as one text, the mouse with its drags, the focus, wide signs as one, the size as it changes, keys with
/// their names and with their release, and what color the paper has.
const ENTER: &str = "\x1b[?1049h\x1b[?2004h\x1b[?1000h\x1b[?1002h\x1b[?1006h\x1b[?1004h\x1b[?2027h\x1b[?2048h\x1b[?2031h\x1b[>3u\x1b[2J";
const LEAVE: &str = "\x1b]7501;state=clear\x1b\\\x1b[<u\x1b[?2031l\x1b[?2048l\x1b[?2027l\x1b[?1004l\x1b[?1006l\x1b[?1002l\x1b[?1000l\x1b[?2004l\x1b[0m\x1b[?25h\x1b[?1049l";
const PAPER: &str = "\x1b]11;?\x1b\\";
const PASTE_ENDS: &[u8] = b"\x1b[201~";

pub(crate) struct Term {
  stdin: Stdin,
  was: Termios,
  rest: Vec<u8>,
  /// The last sign that was typed.
  sign: String,
}

#[derive(Debug, PartialEq, Eq)]
pub(crate) enum Input {
  Key(String),
  /// A key that went up again. A terminal that does not tell it gives none.
  Release(String),
  /// The last sign came once more, since its key is still down.
  Again,
  Text(String),
  Paste(String),
  Mouse { what: &'static str, x: usize, y: usize },
  Focus(bool),
  Paper(String),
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
    let term = Self { stdin, was, rest: Vec::new(), sign: String::new() };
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
  pub(crate) fn read(&mut self) -> Option<Vec<Input>> {
    let mut bytes = [0; 1 << 14];
    match calls::read(&self.stdin, &mut bytes) {
      Ok(0) => return None,
      Ok(size) => self.rest.extend_from_slice(bytes.get(..size).unwrap_or_default()),
      Err(Errno::INTR | Errno::AGAIN) => {}
      Err(_) => return None,
    }
    let mut got = Vec::new();
    while let Some((input, size)) = next(&self.rest) {
      self.rest.drain(..size);
      match input {
        Input::Nothing => {}
        Input::Again => got.push(Input::Text(self.sign.clone())),
        Input::Text(text) => {
          self.sign = text.chars().next_back().map_or_else(String::new, String::from);
          got.push(Input::Text(text));
        }
        input @ (Input::Key(_) | Input::Release(_) | Input::Paste(_) | Input::Mouse { .. } | Input::Focus(_) | Input::Paper(_) | Input::Turned) => got.push(input),
      }
    }
    Some(got)
  }

  /// Whether a key began that may be whole: an escape alone is a key too.
  pub(crate) fn halves(&self) -> bool {
    self.rest.first() == Some(&0x1b) && !self.rest.starts_with(b"\x1b[200~")
  }

  /// Nothing came after the escape, so it is the key.
  pub(crate) fn escape(&mut self) -> Input {
    self.rest.clear();
    Input::Key("esc".to_owned())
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
fn next(bytes: &[u8]) -> Option<(Input, usize)> {
  let (first, rest) = bytes.split_first()?;
  match first {
    0x1b => match rest.first()? {
      b'[' => sequence(bytes),
      b'O' => rest.get(1).map(|end| (letter(*end, 0), 3)),
      b']' | b'P' | b'_' => told(bytes),
      0x1b => Some((Input::Key("esc".to_owned()), 1)),
      _ => {
        let (input, size) = next(rest)?;
        let input = match input {
          Input::Text(text) => {
            let sign = text.chars().next()?;
            return Some((Input::Key(format!("alt+{}", if sign == ' ' { "space".to_owned() } else { sign.to_string() })), 1 + sign.len_utf8()));
          }
          Input::Key(name) => Input::Key(format!("alt+{name}")),
          other @ (Input::Release(_) | Input::Again | Input::Paste(_) | Input::Mouse { .. } | Input::Focus(_) | Input::Paper(_) | Input::Turned | Input::Nothing) => other,
        };
        Some((input, size + 1))
      }
    },
    0x00..0x20 | 0x7f => Some((Input::Key(control(*first)), 1)),
    _ => {
      let end = bytes.iter().position(|byte| *byte < 0x20 || *byte == 0x7f).unwrap_or(bytes.len());
      let whole = bytes.get(..end)?;
      match str::from_utf8(whole) {
        Ok(text) => Some((Input::Text(text.to_owned()), end)),
        Err(why) if why.valid_up_to() > 0 => Some((Input::Text(String::from_utf8_lossy(whole.get(..why.valid_up_to())?).into_owned()), why.valid_up_to())),
        Err(why) => why.error_len().map(|size| (Input::Nothing, size)),
      }
    }
  }
}

fn control(byte: u8) -> String {
  match byte {
    b'\r' => "enter".to_owned(),
    b'\t' => "tab".to_owned(),
    0x7f => "backspace".to_owned(),
    0x00 => "ctrl+space".to_owned(),
    0x1c..=0x1f => format!("ctrl+{}", char::from(byte + 0x40)),
    _ => format!("ctrl+{}", char::from(byte + 0x60)),
  }
}

/// The name of a key with what is held beside it, as a terminal counts it: one more than the sum of its bits.
fn held(name: &str, held: u32) -> Input {
  let bits = held.saturating_sub(1);
  let mut said = String::new();
  for (bit, word) in [(4, "ctrl+"), (2, "alt+"), (8, "super+"), (1, "shift+")] {
    if bits & bit != 0 {
      said += word;
    }
  }
  Input::Key(said + name)
}

fn letter(end: u8, mods: u32) -> Input {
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
  held(name, mods)
}

/// A sequence that starts with `ESC [`.
fn sequence(bytes: &[u8]) -> Option<(Input, usize)> {
  let body = bytes.get(2..)?;
  let end = body.iter().position(|byte| (0x40..=0x7e).contains(byte))?;
  let (words, last, size) = (str::from_utf8(body.get(..end)?).unwrap_or_default(), *body.get(end)?, end + 3);
  if let Some(mouse) = words.strip_prefix('<') {
    return Some((moused(mouse, last), size));
  }
  let numbers: Vec<u32> = words.split(';').map(|word| word.split(':').next().and_then(|word| word.parse().ok()).unwrap_or(0)).collect();
  // Caps lock and num lock are held beside each key and change no name.
  let (one, mods) = (numbers.first().copied().unwrap_or(0), numbers.get(1).map_or(0, |mods| (mods.saturating_sub(1) & 0b11_1111) + 1));
  let event = words.split(';').nth(1).and_then(|word| word.split(':').nth(1)).unwrap_or_default();
  let input = match (last, one) {
    (b'~', 200) => {
      let text = bytes.get(size..)?;
      let end = text.windows(PASTE_ENDS.len()).position(|part| part == PASTE_ENDS)?;
      return Some((Input::Paste(String::from_utf8_lossy(text.get(..end)?).into_owned()), size + end + PASTE_ENDS.len()));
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
      held(name, mods)
    }
    (b'u', _) => named(one, mods),
    (b'I', _) => Input::Focus(true),
    (b'O', _) => Input::Focus(false),
    (b'n', _) if words.starts_with("?997") => Input::Turned,
    _ if words.starts_with('?') => Input::Nothing,
    _ => letter(last, mods),
  };
  let input = match (event, input) {
    ("2", Input::Text(_)) => Input::Again,
    ("3", Input::Key(name)) => Input::Release(name),
    ("3", Input::Text(sign)) => Input::Release(if sign == " " { "space".to_owned() } else { sign }),
    ("3", _) => Input::Nothing,
    (_, input) => input,
  };
  Some((input, size))
}

/// A key that the terminal gives by the number of its character.
fn named(code: u32, mods: u32) -> Input {
  match code {
    9 => held("tab", mods),
    13 | 57414 => held("enter", mods),
    27 => held("esc", mods),
    32 if mods > 2 => held("space", mods),
    127 => held("backspace", mods),
    57344..=63743 => Input::Nothing,
    _ => match char::from_u32(code) {
      Some(sign) if mods <= 2 => Input::Text(if mods == 2 { sign.to_uppercase().to_string() } else { sign.to_string() }),
      Some(sign) => held(&sign.to_string(), mods),
      None => Input::Nothing,
    },
  }
}

fn moused(words: &str, last: u8) -> Input {
  let mut numbers = words.split(';').map(|word| word.parse::<usize>().unwrap_or(0));
  let (what, x, y) = (numbers.next().unwrap_or(0), numbers.next().unwrap_or(1), numbers.next().unwrap_or(1));
  let what = match what & !0b1_1100 {
    64 => "wheelup",
    65 => "wheeldown",
    0 if last == b'm' => "up",
    0 => "down",
    32 => "drag",
    _ => return Input::Nothing,
  };
  Input::Mouse { what, x: x.saturating_sub(1), y: y.saturating_sub(1) }
}

/// What the terminal answers of itself, up to its end mark. Only the color of the paper is of use.
fn told(bytes: &[u8]) -> Option<(Input, usize)> {
  let bell = bytes.iter().position(|byte| *byte == 7).map(|at| (at, at + 1));
  let mark = bytes.windows(2).skip(1).position(|two| two == b"\x1b\\").map(|at| (at + 1, at + 3));
  let (end, size) = [bell, mark].into_iter().flatten().min()?;
  let said = String::from_utf8_lossy(bytes.get(..end)?).into_owned();
  let color = said.strip_prefix("\x1b]11;rgb:").map(|color| color.split('/').filter_map(|part| part.get(..2)).collect::<String>());
  Some((color.filter(|color| color.len() == 6).map_or(Input::Nothing, |color| Input::Paper(format!("#{color}"))), size))
}

#[cfg(test)]
mod tests {
  use super::*;

  fn all(mut bytes: &[u8]) -> (Vec<Input>, usize) {
    let mut got = Vec::new();
    while let Some((input, size)) = next(bytes) {
      got.push(input);
      bytes = &bytes[size..];
    }
    (got, bytes.len())
  }

  #[test]
  fn each_key_has_its_name_and_a_half_one_waits() {
    let key = |name: &str| Input::Key(name.to_owned());
    let bytes = "hé\r\x1b[13;2u\x1b[1;3D\x1bb\x03\x1b[99;5u\x1b[Z\x7f\x1bOP\x1b[3~\x1b[27u\x1b[1;".as_bytes();
    let names = ["enter", "shift+enter", "alt+left", "alt+b", "ctrl+c", "ctrl+c", "shift+tab", "backspace", "f1", "delete", "esc"];
    let want: Vec<Input> = [Input::Text("hé".to_owned())].into_iter().chain(names.map(key)).collect();
    assert_eq!(all(bytes), (want, 4));
  }

  #[test]
  fn a_key_that_goes_up_is_no_second_press() {
    let up = |name: &str| Input::Release(name.to_owned());
    let bytes = b"\x1b[32;1:3u\x1b[97;1:3u\x1b[97;65:3u\x1b[99;5:3u\x1b[1;1:3D\x1b[3;1:3~\x1b[1;1:2D\x1b[32;1:2u\x1b[32;1u\x1b[57441;2:3u";
    let want = [up("space"), up("a"), up("a"), up("ctrl+c"), up("left"), up("delete"), Input::Key("left".to_owned()), Input::Again, Input::Text(" ".to_owned()), Input::Nothing];
    assert_eq!(all(bytes), (want.into(), 0));
  }

  #[test]
  fn a_paste_is_one_text_whatever_it_holds() {
    let got = all(b"\x1b[200~one\r\x1b[A\x03two\x1b[201~x");
    assert_eq!(got, (vec![Input::Paste("one\r\x1b[A\x03two".to_owned()), Input::Text("x".to_owned())], 0));
    assert_eq!(all(b"\x1b[200~one\rtwo").0, []);
  }

  #[test]
  fn the_mouse_and_the_paper_are_read() {
    let got = all(b"\x1b[<64;3;4M\x1b[<0;1;2M\x1b]11;rgb:1e1e/2020/ffff\x1b\\");
    assert_eq!(got.0, [Input::Mouse { what: "wheelup", x: 2, y: 3 }, Input::Mouse { what: "down", x: 0, y: 1 }, Input::Paper("#1e20ff".to_owned())]);
  }
}
