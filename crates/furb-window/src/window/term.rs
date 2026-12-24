//! term: the terminal of the person. It is raw while the window is open and as it was afterwards, and its bytes become keys with names.
use super::now;
use crate::{Fault, List, Result};
use bumpalo::Bump;
use rustix::{io::{self as calls, Errno}, termios::{self, InputModes, LocalModes, OptionalActions, OutputModes, Termios}};
use signal_hook::{consts::{SIGHUP, SIGINT, SIGTERM}, iterator::{backend::SignalDelivery, exfiltrator::SignalOnly}};
use std::{borrow::Cow, collections::BTreeSet, fmt::{self, Display}, fs, io::{self, IsTerminal as _, Stdin, Write as _}, mem, os::unix::net::UnixStream};

/// The other screen, paste as one text, the mouse with each of its moves, the focus, wide signs as one, the size as it changes, keys with
/// their names and with their release, then whether it took that, its own name, and whether it reports by OSC 7501 what a program waits for.
const ENTER: &str = "\x1b[?1049h\x1b[?2004h\x1b[?1000h\x1b[?1002h\x1b[?1003h\x1b[?1006h\x1b[?1004h\x1b[?2027h\x1b[?2048h\x1b[?2031h\x1b[>3u\x1b[?u\x1b[>q\x1b]7501;?\x1b\\\x1b[2J";
const LEAVE: &str = "\x1b]2;\x07\x1b]22;\x1b\\\x1b]7501;state=clear\x1b\\\x1b[<u\x1b[?2031l\x1b[?2048l\x1b[?2027l\x1b[?1004l\x1b[?1006l\x1b[?1003l\x1b[?1002l\x1b[?1000l\x1b[?2004l\x1b[0m\x1b[?25h\x1b[?1049l";
const PAPER: &str = "\x1b]11;?\x1b\\";
/// How each terminal names itself that draws an image in the place of the signs that stand for it. Another one that knows images shows these signs.
const DRAWS: [&str; 3] = ["kitty(", "ghostty ", "rex "];
/// The bytes of an image that one sequence may hold.
const PART: usize = 4096;
const PASTE: &[u8] = b"\x1b[200~";
const PASTE_ENDS: &[u8] = b"\x1b[201~";
/// The keys by the last byte of their sequence, and those of `~` and `u` by the number before it too.
const KEYS: [(u8, u32, &str); 45] = [
  (b'A', 0, "up"), (b'B', 0, "down"), (b'C', 0, "right"), (b'D', 0, "left"), (b'F', 0, "end"), (b'H', 0, "home"), (b'M', 0, "enter"),
  (b'P', 0, "f1"), (b'Q', 0, "f2"), (b'R', 0, "f3"), (b'S', 0, "f4"), (b'Z', 0, "shift+tab"),
  (b'~', 1, "home"), (b'~', 7, "home"), (b'~', 3, "delete"), (b'~', 4, "end"), (b'~', 8, "end"), (b'~', 5, "pageup"), (b'~', 6, "pagedown"),
  (b'~', 11, "f1"), (b'~', 12, "f2"), (b'~', 13, "f3"), (b'~', 14, "f4"), (b'~', 15, "f5"), (b'~', 17, "f6"), (b'~', 18, "f7"),
  (b'~', 19, "f8"), (b'~', 20, "f9"), (b'~', 21, "f10"), (b'~', 23, "f11"), (b'~', 24, "f12"),
  (b'u', 9, "tab"), (b'u', 13, "enter"), (b'u', 27, "esc"), (b'u', 57414, "enter"), (b'u', 127, "backspace"), (b'u', 57417, "left"), (b'u', 57418, "right"),
  (b'u', 57419, "up"), (b'u', 57420, "down"), (b'u', 57421, "pageup"), (b'u', 57422, "pagedown"), (b'u', 57423, "home"), (b'u', 57424, "end"), (b'u', 57426, "delete"),
];

pub(crate) struct Term {
  stdin: Stdin,
  /// The signals that end a window. It ends by itself then, as a person closes it, so the terminal is as before and his draft is kept.
  ends: SignalDelivery<UnixStream, SignalOnly>,
  /// How it stood before. A window in its trial has no terminal, so it draws for nobody.
  was: Option<Termios>,
  rest: Rest,
  /// What becomes of the keys that nobody read: they are gone, or a newer build that takes this terminal in a moment reads them.
  back: OptionalActions,
  /// Whether it tells the person itself what a program waits for, by OSC 7501.
  reports: bool,
  keys: Keys,
  /// The images that it holds, by their numbers, when it draws them.
  images: Option<BTreeSet<u32>>,
  /// What it hears once the program to which it is lent gave it back.
  late: Option<String>,
  /// What goes before the next frame: a clear of the screen, once the page of the window before stands there.
  clears: &'static str,
}

/// The bytes that are no whole input yet.
#[derive(Default)]
struct Rest {
  bytes: Vec<u8>,
  /// When the first of them came, or the last one of a paste.
  since: f64,
}

/// What it tells of a key.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Keys {
  Down,
  /// Also when it goes up.
  Both,
}

/// What came from the terminal.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub(crate) struct Input<'a> {
  /// `key`, `release` of a key where the terminal tells it, `type`, `paste`, `focused`, `paper` for its color, `draws` when it draws images, `releases` when it tells each `release`, `turned` when it went light or dark,
  /// `resized`, or of the mouse `down`, `up`, `drag`, `move`, `menu`, `wheelup` or `wheeldown`. Bytes that say nothing to a window give no word.
  pub(crate) what: &'static str,
  pub(crate) text: &'a str,
  /// The column and the row of the mouse.
  pub(crate) at: (usize, usize),
}

fn input<'a>(what: &'static str, text: &'a str) -> Input<'a> {
  Input { what, text, at: (0, 0) }
}

fn at(why: impl Display) -> Fault {
  Fault::at("the terminal")(why)
}

impl Term {
  pub(crate) fn enter(trial: bool) -> Result<Self> {
    let stdin = io::stdin();
    let (hears, tells) = UnixStream::pair().map_err(Fault::at("the signals"))?;
    let ends = SignalDelivery::with_pipe(hears, tells, SignalOnly, [SIGHUP, SIGINT, SIGTERM]).map_err(Fault::at("the signals"))?;
    if trial {
      return Ok(Self { stdin, ends, was: None, rest: Rest::default(), back: OptionalActions::Flush, reports: false, keys: Keys::Down, images: None, late: None, clears: "" });
    }
    if !stdin.is_terminal() || !io::stdout().is_terminal() {
      return Err(Fault("the window needs a terminal. In a script, use: furb ask <text>".to_owned()));
    }
    let mut was = termios::tcgetattr(&stdin).map_err(at)?;
    // Only a window that was killed leaves a terminal so, and its shell gets back what each one has.
    if !was.output_modes.contains(OutputModes::OPOST) {
      was.output_modes |= OutputModes::OPOST;
      was.input_modes |= InputModes::ICRNL;
      was.local_modes |= LocalModes::ICANON | LocalModes::ECHO | LocalModes::ISIG | LocalModes::IEXTEN;
    }
    let mut term = Self { stdin, ends, was: Some(was), rest: Rest::default(), back: OptionalActions::Flush, reports: false, keys: Keys::Down, images: None, late: None, clears: "" };
    term.takes()?;
    Ok(term)
  }

  /// Take the terminal for the window, at its start and after another program had it.
  pub(crate) fn takes(&mut self) -> Result<()> {
    let Some(was) = &self.was else { return Ok(()) };
    let late = self.late.take().unwrap_or_default();
    let mut raw = was.clone();
    raw.make_raw();
    termios::tcsetattr(&self.stdin, OptionalActions::Now, &raw).map_err(at)?;
    self.write(ENTER)?;
    self.ask()?;
    self.write(&late)
  }

  /// Lend the terminal to another program, as it was before the window came. Until the window takes it back no byte goes there.
  pub(crate) fn lends(&mut self) -> Result<()> {
    self.write(LEAVE)?;
    let Some(was) = &self.was else { return Ok(()) };
    self.late = Some(String::new());
    termios::tcsetattr(&self.stdin, OptionalActions::Flush, was).map_err(at)
  }

  /// Ask for the color of the paper, which comes as an input.
  pub(crate) fn ask(&mut self) -> Result<()> {
    self.write(PAPER)
  }

  pub(crate) fn stdin(&self) -> &Stdin {
    &self.stdin
  }

  /// It has something to read once a signal asks the window to end.
  pub(crate) fn ends(&self) -> &UnixStream {
    self.ends.get_read()
  }

  pub(crate) fn size(&self) -> (usize, usize) {
    // One in its trial still belongs to the terminal of the window that tries it.
    let size = termios::tcgetwinsize(&self.stdin).or_else(|_| fs::File::open("/dev/tty").map_or(Err(Errno::NOTTY), termios::tcgetwinsize));
    size.ok().filter(|size| size.ws_col > 0).map_or((80, 24), |size| (usize::from(size.ws_col), usize::from(size.ws_row)))
  }

  /// Whether it tells when a key goes up, as far as it said so yet.
  pub(crate) fn releases(&self) -> bool {
    self.keys == Keys::Both
  }

  /// The width and the height of a cell in pixels, for a terminal that draws images.
  pub(crate) fn cell(&self) -> Option<(u16, u16)> {
    self.images.as_ref()?;
    let size = termios::tcgetwinsize(&self.stdin).ok()?;
    let part = |pixels: u16, cells: u16, usual| pixels.checked_div(cells).filter(|part| *part > 0).unwrap_or(usual);
    Some((part(size.ws_xpixel, size.ws_col, 8), part(size.ws_ypixel, size.ws_row, 16)))
  }

  /// Give the terminal a PNG in base64, which it draws over so many columns and rows where the signs with this number stand. With no bytes it lets go of it.
  pub(crate) fn image(&mut self, number: u32, (wide, high): (usize, usize), bytes: &str) -> Result<()> {
    let Some(images) = &mut self.images else { return Ok(()) };
    if images.remove(&number) {
      self.write(&format!("\x1b_Ga=d,d=I,i={number},q=2\x1b\\"))?;
    }
    if bytes.is_empty() || !bytes.bytes().all(|byte| byte.is_ascii_alphanumeric() || b"+/=".contains(&byte)) {
      return Ok(());
    }
    self.images.get_or_insert_default().insert(number);
    let (mut rest, mut head) = (bytes, format!("a=T,U=1,f=100,i={number},c={wide},r={high},q=2,"));
    while !rest.is_empty() {
      let (part, more) = rest.split_at(rest.len().min(PART));
      self.write(&format!("\x1b_G{head}m={};{part}\x1b\\", u8::from(!more.is_empty())))?;
      rest = more;
      head.clear();
    }
    Ok(())
  }

  /// Show a frame, unless the terminal is lent: a new one comes once it is back.
  pub(crate) fn shows(&mut self, frame: &str) -> Result<()> {
    if self.late.is_some() || frame.is_empty() {
      return Ok(());
    }
    let clears = mem::take(&mut self.clears);
    self.write(clears)?;
    self.write(frame)
  }

  /// Show the page that the window before left here, until the first frame of this one.
  pub(crate) fn begins(&mut self, page: &str) -> Result<()> {
    self.clears = "\x1b[?2026h\x1b[0m\x1b[2J";
    self.write(page)
  }

  pub(crate) fn write(&mut self, text: &str) -> Result<()> {
    if self.was.is_none() {
      return Ok(());
    }
    if let Some(late) = &mut self.late {
      late.push_str(text);
      return Ok(());
    }
    let mut out = io::stdout().lock();
    out.write_all(text.as_bytes()).and_then(|()| out.flush()).map_err(at)
  }

  /// Call a person who looks elsewhere. A terminal that reports has his question by the status of the window already.
  pub(crate) fn calls(&mut self, said: &str) -> Result<()> {
    // The second bell reaches him where the terminal knows no notice.
    if self.reports { Ok(()) } else { self.write(&format!("\x1b]9;{said}\x07\x07")) }
  }

  /// What was typed, where `came` says that there is more to read. Nothing says that the terminal is gone, or that a signal ends the window.
  pub(crate) fn read<'a>(&mut self, came: bool, arena: &'a Bump) -> Option<List<'a, Input<'a>>> {
    // The interrupt that a person types goes to the program that has the terminal, and to the window beside it.
    let lent = self.late.is_some();
    if self.ends.pending().any(|signal| signal != SIGINT || !lent) {
      return None;
    }
    let mut bytes = [0; 1 << 14];
    let size = match came.then(|| calls::read(&self.stdin, &mut bytes)) {
      Some(Ok(size)) if size > 0 => size,
      None | Some(Err(Errno::INTR | Errno::AGAIN)) => 0,
      Some(_) => return None,
    };
    let mut got = self.rest.read(bytes.get(..size).unwrap_or_default(), now(), arena);
    for input in &got {
      match input.what {
        "reports" => self.reports = true,
        "releases" => self.keys = Keys::Both,
        "draws" => drop(self.images.get_or_insert_default()),
        _ => {}
      }
    }
    got.retain(|input| input.what != "reports");
    Some(got)
  }

  /// When [`Self::read`] has something to say though nothing more came.
  pub(crate) fn due(&self) -> Option<f64> {
    self.rest.due()
  }

  /// The last frame stays on the screen until the first one of the newer build ends, and what he types meanwhile stays too.
  pub(crate) fn goes_over(&mut self) {
    if self.write("\x1b[?2026h").is_ok() {
      self.back = OptionalActions::Now;
    }
  }
}

impl Rest {
  /// When nobody waits any longer for the end of these bytes. An answer of the terminal comes in one piece, and a paste over a slow link does not.
  fn due(&self) -> Option<f64> {
    let most = match *self.bytes {
      [] => return None,
      [0x1b] => 0.03,
      _ if self.bytes.starts_with(PASTE) => 30.0,
      _ => 1.0,
    };
    Some(self.since + most)
  }

  /// Each input that is whole with these bytes behind the others. Of those whose end is overdue a lone escape is the key, a paste is what came of
  /// it, since each of its lines would else press enter, and of all else the first byte goes.
  fn read<'a>(&mut self, new: &[u8], now: f64, arena: &'a Bump) -> List<'a, Input<'a>> {
    let (mut got, had, paste) = (List::new_in(arena), self.bytes.len(), self.bytes.starts_with(PASTE));
    let late = new.is_empty() && self.due().is_some_and(|due| due <= now);
    if new.is_empty() && !late {
      return got;
    }
    self.bytes.extend_from_slice(if late && paste { PASTE_ENDS } else { new });
    if had == 0 || paste {
      self.since = now;
    }
    if paste && !self.bytes.get(had.saturating_sub(PASTE_ENDS.len())..).unwrap_or_default().windows(PASTE_ENDS.len()).any(|part| part == PASTE_ENDS) {
      return got;
    }
    let all = &*arena.alloc_slice_copy(&self.bytes);
    let mut rest = all;
    while let Some((input, size)) = next(rest, arena).or_else(|| (late && rest.len() == all.len()).then(|| (if rest == [0x1b] { input("key", "esc") } else { Input::default() }, 1))) {
      rest = rest.get(size..).unwrap_or_default();
      // Of many moves that come at once only the last one counts.
      if matches!(input.what, "move" | "drag") && got.last().is_some_and(|before: &Input| before.what == input.what) {
        got.pop();
      }
      if !input.what.is_empty() {
        got.push(input);
      }
    }
    if rest.len() < all.len() {
      self.since = now;
    }
    self.bytes.drain(..all.len() - rest.len());
    got
  }
}

impl Drop for Term {
  fn drop(&mut self) {
    let Some(was) = self.was.clone() else { return };
    // A terminal that is gone needs none of it.
    for number in self.images.take().into_iter().flatten() {
      drop(self.write(&format!("\x1b_Ga=d,d=I,i={number},q=2\x1b\\")));
    }
    drop(self.write(LEAVE));
    let _back = termios::tcsetattr(&self.stdin, self.back, &was);
  }
}

/// The first input of these bytes with its size, or nothing while it is not whole.
fn next<'a>(bytes: &'a [u8], arena: &'a Bump) -> Option<(Input<'a>, usize)> {
  let (first, rest) = bytes.split_first()?;
  match first {
    0x1b => match rest.first()? {
      b'[' => sequence(bytes, arena),
      b'O' => rest.get(1).map(|end| (key((*end, 0), 0, false, arena), 3)),
      b']' | b'P' | b'_' => told(bytes, arena),
      0x1b => Some((input("key", "esc"), 1)),
      _ => {
        let (found, size) = next(rest, arena)?;
        Some(match found.what {
          "type" => {
            let sign = found.text.chars().next()?;
            (input("key", if sign == ' ' { "alt+space" } else { text!(arena, "alt+{sign}") }), 1 + sign.len_utf8())
          }
          "key" => (input("key", text!(arena, "alt+{}", found.text)), size + 1),
          _ => (found, size + 1),
        })
      }
    },
    0x00..0x20 | 0x7f => {
      let name = named((b'u', u32::from(*first))).unwrap_or_else(|| match first {
        0 => "ctrl+space",
        0x1c.. => text!(arena, "ctrl+{}", char::from(first + 0x40)),
        _ => text!(arena, "ctrl+{}", char::from(first + 0x60)),
      });
      Some((input("key", name), 1))
    }
    _ => {
      let whole = bytes.split(|byte| *byte < 0x20 || *byte == 0x7f).next()?;
      match str::from_utf8(whole) {
        Ok(text) => Some((input("type", text), whole.len())),
        Err(why) if why.valid_up_to() > 0 => Some((input("type", str::from_utf8(whole.get(..why.valid_up_to())?).ok()?), why.valid_up_to())),
        Err(why) => why.error_len().map(|size| (Input::default(), size)),
      }
    }
  }
}

fn named((last, code): (u8, u32)) -> Option<&'static str> {
  KEYS.iter().find(|(end, number, _)| *end == last && (*number == code || *number == 0)).map(|(.., name)| *name)
}

/// A key by the end of its sequence and the number in it, with what is held beside it as bits. One that writes a sign gives that sign.
fn key(which: (u8, u32), held: u32, up: bool, arena: &Bump) -> Input<'_> {
  let what = if up { "release" } else { "key" };
  let name = match (named(which), char::from_u32(which.1)) {
    (Some(name), _) => name,
    (None, Some(sign)) if which.0 == b'u' && !('\u{e000}'..='\u{f8ff}').contains(&sign) => {
      let name = if held == 1 { text!(arena, "{}", sign.to_uppercase()) } else { text!(arena, "{sign}") };
      if held < 2 && !up {
        return input("type", name);
      }
      let name = if sign == ' ' { "space" } else { name };
      if held < 2 {
        return input(what, name);
      }
      name
    }
    _ => return Input::default(),
  };
  let [ctrl, alt, command, shift] = [(4, "ctrl+"), (2, "alt+"), (8, "super+"), (1, "shift+")].map(|(bit, word)| if held & bit == 0 { "" } else { word });
  input(what, if held == 0 { name } else { text!(arena, "{ctrl}{alt}{command}{shift}{name}") })
}

/// A sequence that starts with `ESC [`.
fn sequence<'a>(bytes: &'a [u8], arena: &'a Bump) -> Option<(Input<'a>, usize)> {
  let body = bytes.get(2..)?;
  let end = body.iter().position(|byte| (0x40..=0x7e).contains(byte))?;
  let (words, last, size) = (str::from_utf8(body.get(..end)?).unwrap_or_default(), *body.get(end)?, end + 3);
  if let Some(mouse) = words.strip_prefix('<') {
    return Some((moused(mouse, last), size));
  }
  let mut numbers = words.split(';').map(|word| word.split(':').next().and_then(|word| word.parse::<u32>().ok()).unwrap_or(0));
  // The terminal counts one more than the bits. Caps lock and num lock are held beside each key and change no name.
  let (one, held) = (numbers.next().unwrap_or(0), numbers.next().unwrap_or(0).saturating_sub(1) & 0b1111);
  let found = match (last, one) {
    (b'~', 200) => {
      let text = bytes.get(size..)?;
      let end = text.windows(PASTE_ENDS.len()).position(|part| part == PASTE_ENDS)?;
      let text = match String::from_utf8_lossy(text.get(..end)?) {
        Cow::Borrowed(text) => text,
        Cow::Owned(text) => arena.alloc_str(&text),
      };
      return Some((input("paste", text), size + end + PASTE_ENDS.len()));
    }
    (b'I', _) => input("focused", "yes"),
    (b'O', _) => input("focused", ""),
    (b'n', _) if words.starts_with("?997") => input("turned", ""),
    (b't', 48) => input("resized", ""),
    // The second bit of what it took is the release of a key.
    (b'u', _) if let Some(took) = words.strip_prefix('?') => input(if took.parse::<u32>().is_ok_and(|took| took & 2 != 0) { "releases" } else { "" }, ""),
    _ if words.starts_with('?') => Input::default(),
    which => key(which, held, words.split(';').nth(1).is_some_and(|word| word.ends_with(":3")), arena),
  };
  Some((found, size))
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
    // The two buttons at the side of a mouse are keys, since the place of the pointer means nothing to them.
    128 if last == b'M' => return input("key", "back"),
    129 if last == b'M' => return input("key", "forward"),
    _ => "",
  };
  Input { what, text: "", at: (x.saturating_sub(1), y.saturating_sub(1)) }
}

/// What the terminal answers of itself, up to its end mark. Of use are the color of the paper, that it knows the status of a program, and its
/// name, which says whether it draws images.
fn told<'a>(bytes: &'a [u8], arena: &'a Bump) -> Option<(Input<'a>, usize)> {
  let bell = bytes.iter().position(|byte| *byte == 7).map(|at| (at, at + 1));
  let mark = bytes.windows(2).skip(1).position(|two| two == b"\x1b\\").map(|at| (at + 1, at + 3));
  let (end, size) = [bell, mark].into_iter().flatten().min()?;
  let said = str::from_utf8(bytes.get(..end)?).unwrap_or_default();
  if said.starts_with("\x1b]7501;?") {
    return Some((input("reports", ""), size));
  }
  if let Some(name) = said.strip_prefix("\x1bP>|") {
    return Some((input(if DRAWS.iter().any(|one| name.to_ascii_lowercase().starts_with(one)) { "draws" } else { "" }, ""), size));
  }
  let color = said.strip_prefix("\x1b]11;rgb:");
  let color = color.map(|color| text!(arena, "#{}", fmt::from_fn(|to| color.split('/').filter_map(|part| part.get(..2)).try_for_each(|part| to.write_str(part)))));
  Some((color.filter(|color| color.len() == 7).map_or_default(|color| input("paper", color)), size))
}

#[cfg(test)]
mod tests {
  use super::*;

  #[expect(clippy::disallowed_methods, reason = "each input that a test compares borrows from the arena, and the test ends soon")]
  fn all(mut bytes: &'static [u8]) -> (Vec<Input<'static>>, usize) {
    let (mut got, arena) = (Vec::new(), Box::leak(Box::new(Bump::new())));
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
    let want: Vec<Input> = [input("type", "hé")].into_iter().chain(names.map(|name| input("key", name))).collect();
    assert_eq!(all(bytes), (want, 4));
  }

  /// Alt with ] on a terminal that sends an escape for it, or a byte that is no UTF-8 before enter, left the keyboard dead until the window was killed.
  #[test]
  fn what_never_gets_its_end_holds_no_key_for_long() {
    let (arena, mut rest) = (Bump::new(), Rest::default());
    let mut at = |now: f64, bytes: &[u8]| rest.read(bytes, now, &arena).into_iter().map(|one| (one.what, one.text)).collect::<Vec<_>>();
    assert_eq!((at(1.0, b"\x1b"), at(1.01, b""), at(1.02, b"[A")), (vec![], vec![], vec![("key", "up")]), "something else woke the window in the middle of a key");
    assert_eq!((at(2.0, b"\x1b"), at(2.1, b"")), (vec![], vec![("key", "esc")]));
    assert_eq!((at(3.0, b"\x1b]"), at(3.9, b"hello\r"), at(4.1, b"")), (vec![], vec![], vec![("type", "]hello"), ("key", "enter")]));
    assert_eq!((at(5.0, b"\xc3\r"), at(6.1, b"")), (vec![], vec![("key", "enter")]));
    assert_eq!((at(7.0, b"\x1b[200~one\r"), at(30.0, b"two\x1b[20"), at(40.0, b"")), (vec![], vec![], vec![]));
    assert_eq!(at(41.0, b"1~x"), [("paste", "one\rtwo"), ("type", "x")]);
    assert_eq!((at(50.0, b"\x1b[200~one\rtwo"), at(80.5, b""), at(81.0, b"x")), (vec![], vec![("paste", "one\rtwo")], vec![("type", "x")]));
  }

  #[test]
  fn a_key_that_goes_up_is_no_second_press() {
    let up = |name| input("release", name);
    let bytes = b"\x1b[32;1:3u\x1b[97;1:3u\x1b[97;65:3u\x1b[99;5:3u\x1b[1;1:3D\x1b[3;1:3~\x1b[1;1:2D\x1b[32;1:2u\x1b[32;1u\x1b[57441;2:3u";
    let want = [up("space"), up("a"), up("a"), up("ctrl+c"), up("left"), up("delete"), input("key", "left"), input("type", " "), input("type", " "), Input::default()];
    assert_eq!(all(bytes), (want.into(), 0));
  }

  #[test]
  fn a_paste_is_one_text_whatever_it_holds() {
    let got = all(b"\x1b[200~one\r\x1b[A\x03two\x1b[201~x");
    assert_eq!(got, (vec![input("paste", "one\r\x1b[A\x03two"), input("type", "x")], 0));
    assert_eq!(all(b"\x1b[200~one\rtwo").0, []);
  }

  #[test]
  fn the_mouse_and_what_the_terminal_says_are_read() {
    let got = all(b"\x1b[<64;3;4M\x1b[<0;1;2M\x1b]11;rgb:1e1e/2020/ffff\x1b\\\x1b]7501;?:states=idle,blocked\x07\x1bP>|kitty(0.41.1)\x1b\\\x1bP>|WezTerm 2024\x1b\\");
    assert_eq!(got.0, [Input { what: "wheelup", text: "", at: (2, 3) }, Input { what: "down", text: "", at: (0, 1) }, input("paper", "#1e20ff"), input("reports", ""), input("draws", ""), input("", "")]);
    assert_eq!(all(b"\x1b[?3u\x1b[?1u\x1b[?0u"), (vec![input("releases", ""), input("", ""), input("", "")], 0));
  }
}
