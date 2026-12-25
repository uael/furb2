//! draw: a tree of widgets becomes rows of cells, and what changed of them becomes the bytes for a terminal.
//! Only this knows how wide a text is, and `fit` and `feed` alone hide rows. `fit` says how many.
use crate::{List, tree::{DEEP, Tree}};
use bumpalo::Bump;
use indexmap::IndexSet;
use std::{array, collections::HashMap, f64::consts::{PI, TAU}, fmt::Write as _, hash::{DefaultHasher, Hash as _, Hasher as _}, iter::{once, repeat_n}, mem, ops::{Range, RangeInclusive}};
use unicode_segmentation::UnicodeSegmentation as _;
use unicode_width::UnicodeWidthStr as _;

/// The caret stands on this cell.
const CARET: u16 = 64;
/// A mark beside a text, such as the number of its line. A copy leaves it out.
const ASIDE: u16 = 128;
/// The text of a row goes on in the next one: in the same word, or after a space.
const ON: u16 = 256;
const SPACED: u16 = 512;
/// A light goes over these cells, drawn from the clock with no step of the widgets. With `SOFT` they give the full light to any other word that glows.
const GLOW: u16 = 1024;
const SOFT: u16 = 2048;
/// A spinner turns there.
const TURNS: u16 = 4096;
/// What a spinner shows, one after the other, eight in a second.
const SPINNER: [char; 8] = ['⣇', '⡏', '⠟', '⠻', '⢹', '⣸', '⣴', '⣦'];
/// The seconds of a light from one end to the other and back.
const ROUND: f64 = 2.4;
/// The seconds that the light keeps one way to go. The next one comes in over the last half of a round.
const STAYS: f64 = 3.0 * ROUND;
/// How much of the light a word has while another one has all of it.
const QUIET: f64 = 0.3;
/// The steps of a light between dark and bright. Cells beside each other share one, and most keep theirs from one picture to the next.
const SHADES: f64 = 16.0;
/// Each word of a style with its mark and with what a terminal calls it, if it shows.
const MARKS: [(&str, u16, u8); 10] = [
  ("bold", 1, 1), ("dimmed", 2, 2), ("italic", 4, 3), ("under", 8, 4), ("strike", 16, 9), ("reverse", 32, 7), ("aside", ASIDE, 0),
  ("glow", GLOW, 0), ("glow-soft", GLOW | SOFT, 0), ("turns", TURNS, 0),
];
const NEWLINE: u32 = 10;
const SPACE: u32 = 32;
/// No ground at all, also inside of a box that has one: what the terminal has there shows, which can be a picture or a color that nobody told.
const OPEN: u32 = 1 << 25;
/// The bar beside the feed. It stands beside empty rows of a text too, so it says nothing of what a row is.
const BAR: u32 = 0x2590;
/// Lines, blocks and squares: their color says what they stand for, so the pointer leaves it as it is.
const SIGNS: RangeInclusive<u32> = 0x2500..=0x25a1;
/// The second half of a wide cell.
const HALF: u32 = 0;
/// A glyph from here on names a sign of several characters.
const CLUSTERS: u32 = 0x11_0000;
/// The least rows of the widget that takes the rest.
const LEAST: usize = 3;

/// A color is 0 for that of the terminal, else red, green and blue under a bit that says so.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
struct Style {
  ink: u32,
  paper: u32,
  marks: u16,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Cell {
  glyph: u32,
  style: Style,
  /// Where the name stands that a press here has, or 0.
  on: u32,
  wide: u8,
}

const BLANK: Cell = Cell { glyph: SPACE, style: Style { ink: 0, paper: 0, marks: 0 }, on: 0, wide: 1 };

type Line<'a> = List<'a, Cell>;
type Rows<'a> = List<'a, Line<'a>>;

/// What outlives a frame. Each list keeps its memory from one frame to the next.
#[derive(Default)]
pub(crate) struct Painter {
  theme: HashMap<String, Style>,
  clusters: IndexSet<Box<str>>,
  /// The names that a press can have, each with a zero before it, and where the last one stands.
  names: String,
  last: u32,
  /// What the last frame says of itself, and what of that was told.
  news: Vec<u8>,
  told: Vec<u8>,
  /// The cells that stand on the terminal, row by row, and those that come.
  old: Vec<Cell>,
  new: Vec<Cell>,
  /// The last frame without what the pointer adds to it.
  base: Vec<Cell>,
  wide: usize,
  /// Where the caret stands on the terminal.
  caret: Option<(usize, usize)>,
  out: String,
  /// Which row of which item each row of the feed shows, now and in the frame before, and the row of the screen where the feed begins.
  ids: Vec<Id>,
  before: Vec<Id>,
  rest: Rest,
  top: usize,
  /// How many columns the feed has. What stands beside it is no part of a mark that goes over the feed.
  across: usize,
  /// Whether the last frame shows the rows of the feed at another place than the one before.
  pub(crate) moved: bool,
  /// The name under the pointer.
  over: String,
  drag: Option<Drag>,
  /// The cells of the last frame that change by themselves, each run of them in one row with what it asks for, and the moment for which they are drawn.
  alive: Vec<(u16, Range<usize>)>,
  pub(crate) time: f64,
}

/// A row of an item by the number of the item, or a row of the screen by 0.
type Id = (u64, usize);

/// How the feed stood when its end was last on the screen.
#[derive(Default)]
struct Rest {
  /// The last item, and how many empty rows stood under it.
  last: u64,
  free: usize,
  /// The item that the frame before ended with and how many of its rows stood below the screen, then how tall each item was.
  stood: (u64, usize),
  tall: Vec<(u64, usize)>,
}

/// What a drag of the mouse went over. It holds each row that it met, so a text can be longer than the screen.
struct Drag {
  from: (Id, usize),
  to: (Id, usize),
  /// The place of the screen where it stands, or nothing for a word or a line that was taken whole.
  at: Option<(usize, usize)>,
  rows: Vec<(Id, Vec<Cell>)>,
}

/// One frame while it is laid out. Its rows stand in the memory of the step.
struct Frame<'p, 'a> {
  painter: &'p mut Painter,
  arena: &'a Bump,
  /// How tall each item of the feed is, by its name.
  laid: List<'a, (&'a str, usize)>,
  skip: usize,
  /// How often the item that was sought holds what is sought.
  hits: usize,
  rows: &'a [usize],
  /// The bar beside the feed: how many rows stand above the screen, how many on it, and how many there are.
  bar: &'a [Tree<'a>],
  /// What stands over the frame: a column, a row and its lines.
  floats: List<'a, (usize, usize, Rows<'a>)>,
}

impl Style {
  /// What stands over this one: its colors where it has some, and the marks of both.
  fn with(self, over: Self) -> Self {
    let or = |one, two| if one == 0 { two } else { one };
    Self { ink: or(over.ink, self.ink), paper: or(over.paper, self.paper), marks: self.marks | over.marks }
  }

  fn word(word: &str) -> Self {
    let color = |hex: &str| hex.strip_prefix('#').and_then(|hex| u32::from_str_radix(hex, 16).ok()).map_or(0, |rgb| 1 << 24 | rgb & 0xFF_FFFF);
    if let Some(paper) = word.strip_prefix("on:") {
      return Self { paper: if paper == "none" { OPEN } else { color(paper) }, ..Self::default() };
    }
    Self { ink: color(word), paper: 0, marks: MARKS.iter().find(|(name, ..)| *name == word).map_or(0, |(_, bit, _)| *bit) }
  }

  fn codes(self, pen: Option<Self>, to: &mut String) {
    // Where the ink alone is another one, as under a light, the rest stands already.
    let ink = self.ink != 0 && pen.is_some_and(|pen| Self { ink: self.ink, ..pen } == self);
    to.push_str(if ink { "\x1b[" } else { "\x1b[0" });
    for (_, _, code) in MARKS.iter().filter(|(_, bit, code)| !ink && self.marks & bit != 0 && *code > 0) {
      let _all = write!(to, ";{code}");
    }
    for (color, code) in [(self.ink, 38), (self.paper, 48)].into_iter().filter(|(color, code)| *color != 0 && *color != OPEN && !(ink && *code == 48)) {
      let [_, red, green, blue] = color.to_be_bytes();
      let _all = write!(to, "{}{code};2;{red};{green};{blue}", if ink { "" } else { ";" });
    }
    to.push('m');
  }
}

/// How bright the light stands on the middle of a cell, from 0 to 1, in a run of `wide` cells at a moment.
///
/// It goes six ways, one after the other: a wave from end to end and back, a breath of the whole word, a wave with a tail that grows with its speed,
/// a broad swell that rolls through, a bloom from the middle to both ends and back, and two swells that pass through each other. They are one family,
/// slow at both ends, and none lights a whole word at once. All read one clock and each comes in through the end of the one before, so nothing jumps.
fn lit(at: f64, wide: f64, time: f64) -> f64 {
  let soft = |far: f64| 0.5 + 0.5 * (far.clamp(0.0, 1.0) * PI).cos();
  let swell = |turns: f64| (turns * TAU).sin();
  let (round, half, part) = (time / ROUND, (wide / 3.0).clamp(2.5, 8.0), at / wide.max(12.0));
  let (gone, speed) = (0.5 - 0.5 * (round * TAU).cos(), swell(round));
  let ahead = (at - 0.5 - gone * (wide - 1.0)) * speed.signum();
  let ways = [
    soft(ahead.abs() / half),
    0.44 - 0.24 * ((round - 0.18 * at / wide) * TAU).cos(),
    soft(ahead / half / if ahead > 0.0 { 1.0 - 0.3 * speed.abs() } else { -1.0 - 1.1 * speed.abs() }),
    0.45 + 0.35 * swell(round - part),
    0.82 * soft(((at - wide / 2.0).abs() - gone * wide / 2.0).abs() / half),
    0.42 + 0.25 * swell(round - 0.9 * part) + 0.17 * swell(round / 1.5 + 1.3 * part),
  ];
  // how far the clock stands from the middle of the stay of a way says how much of the light that way has, and all of them together have 1
  let share = |way: u32| soft((((time + ROUND / 4.0) / STAYS - f64::from(way) + 2.5).rem_euclid(6.0) - 3.0).abs().mul_add(2.0 * STAYS / ROUND, 0.5 - STAYS / ROUND));
  ways.iter().zip(0..).map(|(way, nth)| way * share(nth)).sum()
}

/// A color on its way to another one, `part` of 1 at the nearest of the steps, so that a cell keeps its color through several pictures.
#[expect(clippy::cast_possible_truncation, clippy::cast_sign_loss, reason = "what lies between two bytes is a byte")]
fn mix(from: u32, to: u32, part: f64) -> u32 {
  let part = (part * SHADES).round() / SHADES;
  let [_, a @ ..] = from.to_be_bytes().map(f64::from);
  let [_, b @ ..] = to.to_be_bytes().map(f64::from);
  let [red, green, blue] = array::from_fn(|at| a.get(at).zip(b.get(at)).map_or(0, |(a, b)| (a + (b - a) * part).round() as u8));
  u32::from_be_bytes([1, red, green, blue])
}

fn span(line: &[Cell]) -> usize {
  line.iter().map(|cell| usize::from(cell.wide)).sum()
}

fn widest(lines: &[Line<'_>]) -> usize {
  lines.iter().map(|line| span(line)).max().unwrap_or(0)
}

fn blanks(arena: &Bump, many: usize) -> Line<'_> {
  List::from_iter_in(repeat_n(BLANK, many), arena)
}

fn pad(line: &mut Line<'_>, wide: usize) {
  line.extend(repeat_n(BLANK, wide.saturating_sub(span(line))));
}

/// Put cells before each row, and after it once it is as wide as the others may be.
fn beside<'a>(lines: &mut Rows<'a>, before: &Line<'a>, after: &[Cell], inner: usize) {
  for line in lines.iter_mut().filter(|_| !(before.is_empty() && after.is_empty())) {
    if !after.is_empty() {
      pad(line, inner);
    }
    let own = mem::replace(line, before.clone());
    line.extend(own.into_iter().chain(after.iter().copied()));
  }
}

/// The part of a line that stands in so many columns.
fn clip(line: &[Cell], wide: usize) -> &[Cell] {
  let mut used = 0;
  let end = line.iter().position(|cell| {
    used += usize::from(cell.wide);
    used > wide
  });
  line.get(..end.unwrap_or(line.len())).unwrap_or_default()
}

/// The cells of a text for `breaks`, with no place within a chip where a row could end.
fn unbroken<'a>(cells: &Line<'a>, places: &[usize], chip: impl Fn(usize) -> bool) -> Line<'a> {
  let mut whole = cells.clone();
  for (cell, _) in whole.iter_mut().zip(places).filter(|(cell, at)| cell.glyph == SPACE && chip(**at)) {
    cell.glyph = u32::from('\u{a0}');
  }
  whole
}

/// Where a text breaks: after a space where it can, or anywhere when `any`. With `keep`, a space that no longer fits begins the next row.
fn breaks<'a>(arena: &'a Bump, cells: &[Cell], (first, rest): (usize, usize), (any, keep): (bool, bool)) -> List<'a, Range<usize>> {
  let (mut found, mut room) = (List::new_in(arena), first.max(2));
  let (mut start, mut used, mut space) = (0, 0, 0);
  for (at, cell) in cells.iter().enumerate() {
    let wide = usize::from(cell.wide);
    if cell.glyph == NEWLINE || used + wide > room && cell.glyph == SPACE && !keep {
      found.push(start..at);
      (start, used, space, room) = (at + 1, 0, 0, rest.max(2));
      continue;
    }
    if used + wide > room {
      let cut = if space > start && !any { space } else { at };
      found.push(start..cut);
      (start, used, room) = (cut, span(cells.get(cut..at).unwrap_or_default()), rest.max(2));
    }
    used += wide;
    if cell.glyph == SPACE {
      space = at + 1;
    }
  }
  found.push(start..cells.len());
  found
}

/// The signs of a text in small letters, each with its row and its place there. The rows of one line are one line here, and what stands beside it is no part of it.
fn signs<'a>(arena: &'a Bump, lines: &[Line<'_>]) -> List<'a, (char, usize, usize)> {
  let (mut signs, mut goes_on) = (List::new_in(arena), false);
  for (y, line) in lines.iter().enumerate() {
    let from = if goes_on { line.iter().take_while(|cell| cell.glyph == SPACE || cell.style.marks & ASIDE != 0).count() } else { 0 };
    let end = line.iter().position(|cell| cell.style.marks & (ON | SPACED) != 0);
    let words = line.iter().enumerate().take(end.map_or(line.len(), |end| end + 1)).skip(from);
    signs.extend(words.map(|(x, cell)| (char::from_u32(cell.glyph).and_then(|sign| sign.to_lowercase().next()).unwrap_or(' '), y, x)));
    goes_on = end.is_some();
    // the space between two rows stands at the end of the first one, or on none
    match end.and_then(|end| line.get(end)) {
      None => signs.push(('\n', y, line.len())),
      Some(last) if last.style.marks & SPACED != 0 && last.glyph != SPACE => signs.push((' ', y, line.len())),
      Some(_) => {}
    }
  }
  signs
}

/// Whether a name takes no press: there is none, a text to type in, or a thing that only tells or takes the wheel.
pub(super) fn still(name: &str) -> bool {
  name.is_empty() || name.starts_with("caret ") || name.starts_with("tell ")
}

/// Put a line on a row of the screen from a column on, where a wide sign takes two cells. What is under the blanks before its words and behind them stays.
fn lay(row: &mut [Cell], line: &[Cell], from: usize) {
  let line = clip(line, row.len().saturating_sub(from));
  let before = line.iter().take_while(|cell| **cell == BLANK).count();
  let end = line.iter().rposition(|cell| *cell != BLANK).map_or(0, |last| last + 1);
  let halves = line.iter().take(end).skip(before).flat_map(|cell| [Some(*cell), (cell.wide > 1).then_some(Cell { glyph: HALF, ..*cell })]).flatten();
  row.iter_mut().skip(from + before).zip(halves).for_each(|(place, cell)| *place = cell);
}

/// Make a space of each half of a wide sign that stands alone, since a float covered the other one. The terminal cannot draw it.
fn whole(row: &mut [Cell]) {
  let (mut before, mut behind) = (false, false);
  for cell in row.iter_mut() {
    if cell.glyph == HALF && !before {
      *cell = Cell { glyph: SPACE, wide: 1, ..*cell };
    }
    before = cell.glyph != HALF && cell.wide > 1;
  }
  for cell in row.iter_mut().rev() {
    if cell.glyph != HALF && cell.wide > 1 && !behind {
      *cell = Cell { glyph: SPACE, wide: 1, ..*cell };
    }
    behind = cell.glyph == HALF;
  }
}

/// The number of an item of a feed by its name.
fn item(key: &str) -> u64 {
  let mut hash = DefaultHasher::new();
  key.hash(&mut hash);
  hash.finish() | 1
}

fn put(clusters: &IndexSet<Box<str>>, to: &mut String, glyph: u32) {
  match glyph.checked_sub(CLUSTERS) {
    Some(at) => to.push_str(usize::try_from(at).ok().and_then(|at| clusters.get_index(at)).map_or(" ", |sign| sign)),
    None => to.push(char::from_u32(glyph).unwrap_or(' ')),
  }
}

impl Painter {
  pub(crate) fn dress(&mut self, theme: Tree<'_>) {
    self.theme.clear();
    let looks: Vec<_> = theme.table().iter().map(|(name, said)| ((*name).to_owned(), self.look(said.text()))).collect();
    self.theme.extend(looks);
    self.forget();
  }

  /// Forget what stands on the terminal and what the widgets heard, so the next frame writes each cell and tells all of itself.
  pub(crate) fn forget(&mut self) {
    self.old.clear();
    self.told.clear();
  }

  /// The rows of the last frame.
  fn stands(&self) -> impl DoubleEndedIterator<Item = &[Cell]> + ExactSizeIterator {
    self.base.chunks(self.wide.max(1))
  }

  /// The place of a name that a press can have, or 0 for none.
  fn name(&mut self, name: &str) -> u32 {
    if !name.is_empty() && self.named(self.last) != name {
      self.names.push('\0');
      self.last = u32::try_from(self.names.len()).unwrap_or(0);
      self.names.push_str(name);
    }
    if name.is_empty() { 0 } else { self.last }
  }

  fn named(&self, on: u32) -> &str {
    usize::try_from(on).ok().filter(|on| *on > 0).and_then(|on| self.names.get(on..)?.split('\0').next()).unwrap_or_default()
  }

  /// The name that a press at this place has.
  pub(crate) fn at(&self, x: usize, y: usize) -> &str {
    self.stands().nth(y).and_then(|line| line.get(x)).map_or("", |cell| self.named(cell.on))
  }

  /// The pointer stands at this place, or nowhere. It says whether that changes the frame.
  pub(crate) fn hover(&mut self, place: Option<(usize, usize)>) -> bool {
    let name = place.map_or("", |(x, y)| self.at(x, y));
    let new = self.over != name;
    if new {
      self.over = name.to_owned();
    }
    new
  }

  /// The name under the pointer.
  pub(crate) fn over(&self) -> &str {
    &self.over
  }

  fn id(&self, y: usize) -> Id {
    y.checked_sub(self.top).and_then(|at| self.ids.get(at)).copied().filter(|id| id.0 > 0).unwrap_or((0, y))
  }

  /// What a place of the screen is to a drag: on an empty row of the feed, the end of the last row above that has an item.
  fn spot(&self, y: usize, x: usize) -> (Id, usize) {
    let above = y.checked_sub(self.top).and_then(|at| self.ids.get(..=at)).unwrap_or_default();
    above.iter().rfind(|id| id.0 > 0).map_or((self.id(y), x), |id| (*id, if *id == self.id(y) { x } else { self.across }))
  }

  pub(crate) fn marked(&self) -> bool {
    self.drag.is_some()
  }

  /// Begin to mark at this place, or mark nothing.
  pub(crate) fn mark(&mut self, from: Option<(usize, usize)>) {
    self.drag = from.filter(|(_, x)| *x < self.across).map(|(y, x)| Drag { from: self.spot(y, x), to: self.spot(y, x), at: Some((y, x)), rows: Vec::new() });
    self.meet();
  }

  /// Mark up to this place. It says how the feed must move when the place is at an edge of it.
  pub(crate) fn drag(&mut self, y: usize, x: usize) -> i32 {
    let Some(drag) = &mut self.drag else { return 0 };
    drag.at = Some((y, x));
    let feed = drag.from.0.0 > 0;
    self.meet();
    if feed { i32::from(y <= self.top) - i32::from(y + 1 >= self.top + self.ids.len()) } else { 0 }
  }

  /// The next thing under or over a place that takes a press, as a column and a row. With no place it is the first of the screen or the last of the room.
  pub(crate) fn beside(&self, from: Option<(usize, usize)>, down: bool) -> Option<(usize, usize)> {
    let (x, y) = from.unwrap_or((0, if down { 0 } else { self.top + self.ids.len() }));
    let (here, wide) = (self.at(x, y), self.wide.max(1));
    let takes = |at: &usize| {
      let name = self.at(at % wide, at / wide);
      !(still(name) || name == here || name == "bar")
    };
    let from = y * wide + x;
    let found = if down { (from + 1..self.base.len()).find(takes) } else { (0..from).rev().find(takes) }?;
    let (x, y) = (found % wide, found / wide);
    Some(((0..x).rev().take_while(|left| self.at(*left, y) == self.at(x, y)).last().unwrap_or(x), y))
  }

  /// How far down the feed a row of the screen stands: so many rows, of so many.
  pub(crate) fn along(&self, y: usize) -> Option<(usize, usize)> {
    let tall = self.ids.len().checked_sub(1).filter(|tall| *tall > 0)?;
    Some((y.saturating_sub(self.top).min(tall), tall))
  }

  /// Mark the word at this place, or the whole line that stands there.
  pub(crate) fn take(&mut self, y: usize, x: usize, line: bool) {
    self.mark(Some((y, x)));
    if self.spot(y, x) != (self.id(y), x) {
      return;
    }
    let part = |cell: &Cell| cell.glyph > 127 || char::from_u32(cell.glyph).is_some_and(|sign| sign.is_alphanumeric() || "_-./".contains(sign));
    let goes = |row: &&[Cell]| row.iter().any(|cell| cell.style.marks & (ON | SPACED) != 0);
    let row = self.stands().nth(y).unwrap_or_default();
    let (mut from, mut to) = ((y, x), (y, x));
    if line {
      from = (y - self.stands().take(y).rev().take_while(goes).count(), 0);
      to = (y + self.stands().skip(y).take_while(goes).count(), row.len());
    } else if row.get(x).is_some_and(part) {
      from.1 -= row.iter().take(x).rev().take_while(|cell| part(cell)).count();
      to.1 += row.iter().skip(x + 1).take_while(|cell| part(cell)).count();
    }
    let (from, to) = ((self.id(from.0), from.1), (self.id(to.0), to.1));
    if let Some(drag) = &mut self.drag {
      (drag.from, drag.to, drag.at) = (from, to, None);
    }
  }

  /// Give a drag the rows that the frame shows now, beside those that it met before.
  fn meet(&mut self) {
    let Some(mut drag) = self.drag.take() else { return };
    let feed = drag.from.0.0 > 0;
    let shown = if feed { self.top..self.top + self.ids.len() } else { 0..self.stands().len() };
    let new: Vec<_> = self.stands().enumerate().take(shown.end).skip(shown.start).map(|(y, row)| (self.id(y), row.to_vec())).filter(|(id, _)| !feed || id.0 > 0).collect();
    let place = |rows: &[(Id, Vec<Cell>)], of: &[(Id, Vec<Cell>)]| of.first().and_then(|(first, _)| rows.iter().position(|(id, _)| id == first));
    if let Some(at) = place(&drag.rows, &new) {
      drag.rows.splice(at..drag.rows.len().min(at + new.len()), new);
    } else if let Some(at) = place(&new, &drag.rows) {
      drag.rows.splice(..drag.rows.len().min(new.len() - at), new);
    } else if drag.rows.is_empty() {
      drag.rows = new;
    }
    if let Some((y, x)) = drag.at {
      drag.to = self.spot(y.clamp(shown.start, shown.end.saturating_sub(1).max(shown.start)), x);
    }
    self.drag = Some(drag);
  }

  /// The columns that a drag marks of the row with this name.
  fn marks(&self, id: Id) -> Range<usize> {
    let place = |id: Id| self.drag.as_ref()?.rows.iter().position(|(one, _)| *one == id);
    let ends = self.drag.as_ref().and_then(|drag| Some([(place(drag.from.0)?, drag.from.1), (place(drag.to.0)?, drag.to.1)]));
    let (Some(mut ends), Some(here)) = (ends, place(id)) else { return 0..0 };
    ends.sort_unstable();
    let [from, to] = ends;
    if from == to && self.drag.as_ref().is_some_and(|drag| drag.at.is_some()) || here < from.0 || here > to.0 {
      return 0..0;
    }
    (if here == from.0 { from.1 } else { 0 })..(if here == to.0 { (to.1 + 1).min(self.across) } else { self.across })
  }

  /// Each row that is marked: its text without what stands beside it, what joins it to the next one when both are one line, how far in its
  /// words begin, and where the mark does.
  pub(crate) fn picked(&self) -> Vec<(String, Option<&'static str>, usize, usize)> {
    self.drag.iter().flat_map(|drag| &drag.rows).filter_map(|(id, line)| {
      let marks = self.marks(*id);
      let (mut text, mut on, mut aside) = (String::new(), 0, false);
      for cell in line.iter().take(marks.end).skip(marks.start).filter(|cell| cell.glyph != HALF) {
        let beside = cell.style.marks & ASIDE != 0;
        aside |= beside && !matches!(cell.glyph, SPACE | BAR | 48..58); // a number alone stands beside an empty line of code
        put(&self.clusters, &mut text, if beside { SPACE } else { cell.glyph });
        on |= cell.style.marks;
      }
      let lead = line.iter().filter(|cell| cell.glyph != HALF).take_while(|cell| cell.glyph == SPACE || cell.style.marks & ASIDE != 0).count();
      let joined = if on & SPACED != 0 { Some(" ") } else { (on & ON != 0).then_some("") };
      (!(marks.is_empty() || aside && text.trim().is_empty())).then(|| (text.trim_end().to_owned(), joined, lead, marks.start))
    }).collect()
  }

  /// Whether the last frame says of itself what nobody was told yet.
  pub(crate) fn tells(&self) -> bool {
    self.news != self.told
  }

  /// How tall each item of the feed is, how many of its rows are hidden below, where each row of the input begins, how many rows a search found and how
  /// many the feed has, when it changed.
  pub(crate) fn news(&mut self) -> Option<&str> {
    if self.news == self.told {
      return None;
    }
    self.told.clone_from(&self.news);
    str::from_utf8(&self.told).ok()
  }

  fn look(&self, words: &str) -> Style {
    words.split(' ').fold(Style::default(), |all, one| all.with(self.theme.get(one).copied().unwrap_or_else(|| Style::word(one))))
  }

  /// The text that brings the terminal from the last frame to this one.
  pub(crate) fn frame(&mut self, tree: Tree<'_>, (wide, high): (usize, usize), arena: &Bump) -> serde_json::Result<&str> {
    self.across = wide;
    self.names.clear();
    (self.last, self.top) = (0, 0);
    mem::swap(&mut self.before, &mut self.ids);
    self.ids.clear();
    if self.wide != wide || self.base.len() != wide * high {
      self.rest = Rest::default();
      self.before.clear();
    }
    let mut frame = Frame { painter: self, arena, laid: List::new_in(arena), skip: 0, hits: 0, rows: &[], bar: &[], floats: List::new_in(arena) };
    let lines = frame.block(tree, wide, Some(high));
    let Frame { laid, skip, hits, rows, bar, floats, .. } = frame;
    self.news.clear();
    // The empty rows under an end that got shorter hold none of the list, and `skip` counts them, so the way up to its first row is longer by them.
    serde_json::to_writer(&mut self.news, &("laid", laid.as_slice(), skip, rows, hits, self.ids.len().saturating_sub(self.rest.free)))?;
    if self.wide != wide {
      self.forget();
    }
    self.wide = wide;
    let mut same = self.before.iter().enumerate().filter(|(_, id)| id.0 != 0);
    self.moved = same.find_map(|(y, id)| Some(self.ids.iter().position(|one| one == id)? != y)).unwrap_or(false);
    if self.moved {
      self.over.clear();
    }
    let mut base = mem::take(&mut self.base);
    base.clear();
    base.resize(wide * high, BLANK);
    base.chunks_mut(wide.max(1)).zip(&lines).for_each(|(row, line)| lay(row, line, 0));
    if let [from, size, of] = bar && of.size() > 0 {
      let (style, on, tall, of) = (self.look("line aside"), self.name("bar"), self.ids.len(), of.size());
      let long = size.size().saturating_mul(tall).div_ceil(of).max(2);
      let from = (from.size().saturating_mul(tall) / of).min(tall.saturating_sub(long));
      for (at, row) in base.chunks_mut(wide.max(1)).skip(self.top).take(tall).enumerate() {
        if let Some(cell) = row.get_mut(self.across.saturating_sub(1)) {
          *cell = Cell { glyph: if (from..from + long).contains(&at) { BAR } else { SPACE }, style, on, wide: 1 };
        }
      }
    }
    for (x, y, lines) in floats {
      let (x, y) = (x.min(wide.saturating_sub(widest(&lines))), y.min(high.saturating_sub(lines.len())));
      base.chunks_mut(wide.max(1)).skip(y).zip(&lines).for_each(|(row, line)| {
        lay(row, line, x);
        whole(row);
      });
    }
    self.base = base;
    self.alive.clear();
    let kind = |cell: &Cell| cell.style.marks & (GLOW | SOFT | TURNS);
    let (mut end, runs) = (0, self.base.chunks(wide.max(1)).flat_map(|row| row.chunk_by(move |one, two| kind(one) == kind(two))));
    let runs = runs.map(|run| { end += run.len(); (run.first().map_or(0, kind), end - run.len()..end) });
    self.alive.extend(runs.filter(|(kind, _)| *kind != 0));
    self.meet();
    Ok(self.again())
  }

  /// Whether the last frame holds something that moves with no word of the widgets.
  pub(crate) fn lives(&self) -> bool {
    !self.alive.is_empty()
  }

  /// Draw what moves by itself as it stands at this moment. One word at a time has the whole light, the lowest that asks for it: many that move draw the eye away from what is read.
  /// The light itself wanders into the accent and back, so the same way never looks the same.
  #[expect(clippy::cast_possible_truncation, clippy::cast_sign_loss, clippy::cast_precision_loss, reason = "a time after 1970 and the cells of one row stand far inside of each type")]
  fn moves(&self, new: &mut [Cell]) {
    let [light, dim, accent] = ["lit", "dim", "accent"].map(|name| self.look(name).ink);
    let light = mix(light, if accent == 0 { light } else { accent }, 0.28 - 0.28 * (self.time / 11.0 * TAU).cos());
    let full = self.alive.iter().filter(|(kind, _)| kind & GLOW != 0).max_by_key(|(kind, run)| (kind & SOFT == 0, run.start));
    let turned = SPINNER.get((self.time * 8.0) as usize % SPINNER.len()).copied().unwrap_or(' ');
    for one @ (kind, run) in &self.alive {
      let cells = new.get_mut(run.clone()).unwrap_or_default();
      let wide = cells.len() as f64;
      let (share, time) = if full == Some(one) { (1.0, self.time) } else { (QUIET, self.time / 2.0) };
      for (at, cell) in cells.iter_mut().enumerate() {
        if kind & TURNS != 0 && SPINNER.iter().any(|one| u32::from(*one) == cell.glyph) {
          cell.glyph = u32::from(turned);
        }
        if kind & GLOW != 0 {
          let ink = if cell.style.ink == 0 { dim } else { cell.style.ink };
          cell.style.ink = mix(ink, light, share * lit(at as f64 + 0.5, wide, time));
        }
      }
    }
  }

  /// The text for what the pointer or the time changed alone. No widget of the window runs for it.
  pub(crate) fn again(&mut self) -> &str {
    let (mark, over, accent) = (self.look("mark"), self.look("over"), self.look("accent").ink);
    let mut new = mem::take(&mut self.new);
    new.clone_from(&self.base);
    self.moves(&mut new);
    if !still(&self.over) {
      for cell in new.iter_mut().filter(|cell| self.named(cell.on) == self.over) {
        cell.style = match cell.glyph {
          BAR if self.over == "bar" => Style { ink: accent, ..cell.style },
          // the ink of a cell of an image is the number of that image
          sign if sign >= CLUSTERS || SIGNS.contains(&sign) => Style { ink: cell.style.ink, ..cell.style.with(over) },
          _ => cell.style.with(over),
        };
      }
    }
    if self.drag.is_some() {
      for (y, row) in new.chunks_mut(self.wide.max(1)).enumerate() {
        let marks = self.marks(self.id(y));
        for cell in row.iter_mut().take(marks.end).skip(marks.start).filter(|cell| cell.style.marks & ASIDE == 0) {
          cell.style = cell.style.with(mark);
        }
      }
    }
    self.changes(&new);
    self.new = mem::replace(&mut self.old, new);
    &self.out
  }

  /// The text of the whole page as it stands, for a terminal that shows none of it.
  pub(crate) fn page(&mut self) -> &str {
    let shown = mem::take(&mut self.old);
    self.changes(&shown);
    self.old = shown;
    &self.out
  }

  fn changes(&mut self, new: &[Cell]) {
    let (to, wide) = (&mut self.out, self.wide.max(1));
    to.clear();
    to.push_str("\x1b[?2026h\x1b[?25l");
    let (start, mut pen, mut caret, mut next) = (to.len(), None, None, usize::MAX);
    for (at, cell) in new.iter().enumerate().filter(|(_, cell)| cell.glyph != HALF) {
      let (x, y) = (at % wide, at / wide);
      if cell.style.marks & CARET != 0 {
        caret = Some((x, y));
      }
      if self.old.get(at).is_some_and(|was| was.glyph == cell.glyph && was.style == cell.style) {
        continue;
      }
      if next != at || x == 0 {
        let _all = write!(to, "\x1b[{};{}H", y + 1, x + 1);
      }
      if pen != Some(cell.style) {
        cell.style.codes(pen, to);
        pen = Some(cell.style);
      }
      // Terminals differ on how far a sign of several characters goes.
      next = if cell.glyph >= CLUSTERS { usize::MAX } else { at + usize::from(cell.wide) };
      put(&self.clusters, to, cell.glyph);
    }
    if to.len() == start && caret == self.caret {
      to.clear();
      return;
    }
    self.caret = caret;
    to.push_str("\x1b[0m");
    if let Some((x, y)) = caret {
      let _all = write!(to, "\x1b[{};{}H\x1b[?25h", y + 1, x + 1);
    }
    to.push_str("\x1b[?2026l");
  }
}

impl<'a> Frame<'_, 'a> {
  fn list<T>(&self) -> List<'a, T> {
    List::new_in(self.arena)
  }

  fn all<T>(&self, items: impl IntoIterator<Item = T>) -> List<'a, T> {
    List::from_iter_in(items, self.arena)
  }

  fn push(&mut self, line: &mut Line<'a>, sign: &str, style: Style) {
    let mut signs = sign.chars();
    let Some(first) = signs.next() else { return };
    if sign.ends_with('\n') {
      line.push(Cell { glyph: NEWLINE, style, on: 0, wide: 0 });
    } else if first == '\t' {
      line.extend([Cell { style, ..BLANK }; 2]);
    } else if !first.is_control() && sign.width() > 0 {
      let glyph = if signs.next().is_none() { u32::from(first) } else { self.cluster(sign) };
      line.push(Cell { glyph, style, on: 0, wide: 1 + u8::from(sign.width() > 1) });
    }
  }

  fn cluster(&mut self, sign: &str) -> u32 {
    let clusters = &mut self.painter.clusters;
    let at = clusters.get_index_of(sign).unwrap_or_else(|| clusters.insert_full(sign.into()).0);
    CLUSTERS + u32::try_from(at).unwrap_or(0)
  }

  fn said(&mut self, text: &str, look: &str) -> Line<'a> {
    let (mut line, style) = (List::with_capacity_in(text.len(), self.arena), self.painter.look(look));
    for sign in text.graphemes(true) {
      self.push(&mut line, sign, style);
    }
    line
  }

  fn cells(&mut self, pieces: Tree<'a>) -> Line<'a> {
    let mut line = self.list();
    for piece in pieces.list() {
      let (part, on) = (self.said(piece.at(0).text(), piece.at(1).text()), self.painter.name(piece.at(2).text()));
      line.extend(part.into_iter().map(|cell| Cell { on, ..cell }));
    }
    line
  }

  /// The rows of a widget. A widget that takes the rest gives exactly `high` rows when that is known.
  fn block(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> Rows<'a> {
    let (tag, opts) = (node.at(0).text(), node.at(1));
    let mut before = blanks(self.arena, opts.get("left").size().min(wide / 2));
    before.extend(self.cells(opts.get("before")));
    let after = self.cells(opts.get("after"));
    let inner = wide.saturating_sub(span(&before) + span(&after) + opts.get("inset").size()).max(1);
    if tag == "f" && high.is_some() {
      self.painter.across = wide;
    }
    let mut lines = match tag {
      "t" => self.text(node, opts, inner),
      "c" => self.column(node.at(2).list(), inner, high),
      "r" => self.row(node.at(2).list(), inner, high),
      "b" => self.block(node.at(2), inner, None),
      "m" => self.middle(node, inner, high),
      "f" => self.feed(node, inner, high),
      "e" => self.edit(node, opts, inner),
      "o" => {
        let lines = self.block(node.at(2), opts.get("w").size().clamp(1, inner), None);
        self.floats.push((opts.get("x").size(), opts.get("y").size(), lines));
        self.list()
      }
      other => {
        let line = self.said(if other == DEEP { DEEP } else { text!(self.arena, "no widget has the kind {other:?}") }, "bad");
        self.all([line])
      }
    };
    let most = opts.get("most").size();
    if most > 0 && tag != "e" {
      lines = self.fit(lines, most, opts.get("tail").yes());
    }
    beside(&mut lines, &before, &after, inner);
    let (fill, on) = (self.painter.look(opts.get("fill").text()), self.painter.name(opts.get("on").text()));
    for line in lines.iter_mut().filter(|_| fill != Style::default() || on > 0) {
      if fill != Style::default() {
        pad(line, wide);
      }
      for cell in line {
        (cell.style, cell.on) = (fill.with(cell.style), if cell.on == 0 { on } else { cell.on });
      }
    }
    lines
  }

  /// At most so many rows, of which one says how many are hidden.
  fn fit(&mut self, mut lines: Rows<'a>, most: usize, tail: bool) -> Rows<'a> {
    let hidden = lines.len().saturating_sub(most.max(1)) + 1;
    if hidden == 1 {
      return lines;
    }
    let beside = if tail { lines.last() } else { lines.first() };
    let inset = beside.map_or(0, |line| line.iter().take_while(|cell| cell.glyph == SPACE).count());
    let told = self.said(text!(self.arena, "{:inset$}… {hidden} more rows", ""), "faint");
    if tail {
      lines.drain(..hidden);
      lines.insert(0, told);
    } else {
      lines.truncate(lines.len() - hidden);
      lines.push(told);
    }
    lines
  }

  fn text(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> Rows<'a> {
    let (lead, right, body) = (self.cells(opts.get("lead")), self.cells(opts.get("right")), self.cells(node.at(2)));
    let rest = self.cells(opts.get("rest")).first().copied();
    let indent = span(&lead);
    let measure = Some(opts.get("measure").size()).filter(|most| *most > 0).map_or(wide, |most| most.min(wide));
    let inner = measure.saturating_sub(indent).max(2);
    let right = clip(&right, wide / 2);
    let first = if right.is_empty() { inner } else { inner.min(wide.saturating_sub(indent + span(right) + 1)).max(2) };
    let mut more = self.list();
    let found = if opts.get("cut").yes() {
      let mut line = body.split(|cell| cell.glyph == NEWLINE).next().unwrap_or_default();
      if span(line) > first {
        // of code and output the hidden signs are counted, since 3 and 3,000 look alike
        let signs = |line: &[Cell]| line.iter().filter(|cell| cell.glyph != HALF).count();
        let (whole, counts) = (signs(line), opts.get("char").yes() && first > 24);
        line = clip(line, first - if counts { text!(self.arena, "…+{whole}").chars().count() } else { 1 });
        if counts {
          more = self.said(text!(self.arena, "…+{}", whole - signs(line)), "faint aside");
        } else {
          self.push(&mut more, "…", line.last().map_or_default(|cell| cell.style));
        }
      }
      self.all(once(0..line.len()))
    } else {
      breaks(self.arena, &body, (first, inner), (opts.get("char").yes(), false))
    };
    let mut rows = self.list();
    for (at, part) in found.iter().enumerate() {
      let mut row = if at == 0 { lead.clone() } else { blanks(self.arena, indent) };
      row.extend_from_slice(body.get(part.clone()).unwrap_or_default());
      row.extend_from_slice(&more);
      // the last cell says how its text goes on in the next row
      if let (false, Some(next), Some(last)) = (part.is_empty(), found.get(at + 1), row.last_mut()) {
        let gap = body.get(part.end..next.start).unwrap_or_default();
        if gap.iter().all(|cell| cell.glyph == SPACE) {
          last.style.marks |= if gap.is_empty() && last.glyph != SPACE { ON } else { SPACED };
          // a ground ends with the last word of its row
          row.iter_mut().rev().take(part.len()).take_while(|cell| cell.glyph == SPACE).for_each(|cell| cell.style.paper = 0);
        }
      }
      if at == 0 && (rest.is_some() || !right.is_empty()) {
        let gap = wide.saturating_sub(span(&row) + span(right));
        row.extend(repeat_n(rest.unwrap_or(BLANK), gap));
        row.extend_from_slice(right);
      }
      rows.push(row);
    }
    rows
  }

  /// One widget under the other. When all do not fit, the tallest one gives rows first, and never the one with the caret.
  fn column(&mut self, nodes: &'a [Tree<'a>], wide: usize, high: Option<usize>) -> Rows<'a> {
    let grows = |node: &Tree<'a>| high.is_some() && matches!(node.at(0).text(), "f" | "m");
    let mut made = self.list();
    for node in nodes {
      made.push(if grows(node) { self.list() } else { self.block(*node, wide, None) });
    }
    let Some(high) = high else { return self.all(made.into_iter().flatten()) };
    // a widget that is lifted stands over the rows before it, so it moves none of them
    let mut lifted = self.list();
    for (at, (_, lines)) in nodes.iter().zip(&mut made).enumerate().filter(|(_, (node, _))| node.at(1).get("lift").yes()) {
      lifted.push((at, mem::replace(lines, self.list())));
    }
    let least = if nodes.iter().any(grows) { LEAST } else { 0 };
    let above = |made: &[Rows<'a>], at: usize| made.iter().take(at).map(List::len).sum::<usize>();
    while let over @ 1.. = (above(&made, nodes.len()) + least).saturating_sub(high) {
      let free = made.iter_mut().filter(|lines| lines.len() > 1 && !lines.iter().flatten().any(|cell| cell.style.marks & CARET != 0));
      let Some(tallest) = free.max_by_key(|lines| lines.len()) else { break };
      let lines = mem::replace(tallest, self.list());
      let most = lines.len().saturating_sub(over).max(1);
      *tallest = self.fit(lines, most, false);
    }
    let mut rest = high.saturating_sub(above(&made, nodes.len()));
    for (node, lines) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *lines = self.block(*node, wide, Some(mem::take(&mut rest)));
    }
    if let Some(at) = nodes.iter().position(|node| node.at(0).text() == "f") {
      self.painter.top = above(&made, at);
    }
    for (at, lines) in lifted.into_iter().filter(|(_, lines)| !lines.is_empty()) {
      self.floats.push((0, above(&made, at).saturating_sub(lines.len()), lines));
    }
    self.all(made.into_iter().flatten())
  }

  /// Widgets side by side. When those with a width of their own do not fit, the widest gives first, so the rows of a table stay in line.
  fn row(&mut self, nodes: &'a [Tree<'a>], wide: usize, high: Option<usize>) -> Rows<'a> {
    let grows = |node: &Tree<'a>| node.at(1).get("grow").yes();
    let mut widths = self.all(nodes.iter().map(|node| if node.at(0).text() == "o" { 0 } else { node.at(1).get("w").size() }));
    while widths.iter().sum::<usize>() > wide.max(4 * nodes.len()) {
      let Some(widest) = widths.iter_mut().max() else { break };
      *widest -= 1;
    }
    let (mut rest, mut made) = (wide, self.list());
    for (node, fixed) in nodes.iter().zip(widths) {
      if grows(node) {
        made.push((0, self.list()));
        continue;
      }
      let mut lines = self.block(*node, if fixed > 0 { fixed.min(rest) } else { rest }.max(1), high);
      if fixed > 0 {
        // the next row of a cell is no next row of its line
        lines.iter_mut().flatten().for_each(|cell| cell.style.marks &= !(ON | SPACED));
      }
      let used = if fixed > 0 { fixed } else { widest(&lines) }.min(rest);
      rest -= used;
      made.push((used, lines));
    }
    let many = nodes.iter().filter(|node| grows(node)).count().max(1);
    for (node, part) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *part = (rest / many, self.block(*node, (rest / many).max(1), high));
    }
    let high = made.iter().map(|(_, lines)| lines.len()).max().unwrap_or(0);
    self.all((0..high).map(|at| {
      let (mut line, mut end) = (self.list(), 0);
      for (used, lines) in &made {
        line.extend_from_slice(lines.get(at).map_or(&[], |part| clip(part, *used)));
        end += used;
        pad(&mut line, end);
      }
      line
    }))
  }

  fn middle(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> Rows<'a> {
    let mut lines = self.block(node.at(2), wide, None);
    let left = blanks(self.arena, wide.saturating_sub(widest(&lines)) / 2);
    beside(&mut lines, &left, &[], 0);
    if let Some(high) = high {
      lines.truncate(high);
      let top = (high - lines.len()) / 2;
      lines = self.all(repeat_n(self.list(), top).chain(lines));
      lines.resize(high, self.list());
    }
    lines
  }

  /// The end of a list of named widgets, without the rows that `skip` hides. One more screen above is laid out too, so the next scroll knows it.
  ///
  /// Who reads the end sees rows go up alone: what gets shorter there leaves empty rows under it, and what comes next fills them.
  fn feed(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> Rows<'a> {
    let opts = node.at(1);
    let (skip, high) = (opts.get("skip").size(), high.unwrap_or(usize::MAX / 4));
    let (hit, to, full) = (opts.get("hit"), opts.get("to").yes(), opts.get("full").yes());
    let (mut parts, mut tall, mut met) = (self.list(), 0, false);
    for one in node.at(2).list().iter().rev() {
      let (key, lines) = (one.at(0).text(), self.block(one.at(1), wide, None));
      self.laid.push((key, lines.len()));
      let shown = tall < high + skip || to && !met;
      met |= key == hit.at(0).text();
      tall += lines.len();
      if shown {
        parts.push((item(key), lines));
      } else if tall > 2 * high + skip {
        break;
      }
    }
    let was = mem::replace(&mut self.painter.rest.tall, parts.iter().map(|(item, lines)| (*item, lines.len())).collect());
    let mut lines = self.list();
    for (item, part) in parts.into_iter().rev() {
      self.painter.ids.extend((0..part.len()).map(|at| (item, at)));
      lines.extend(part);
    }
    let high = high.min(lines.len().max(if high < usize::MAX / 4 { high } else { 0 }));
    let (last, held) = (node.at(2).list().last().map_or(0, |one| item(one.at(0).text())), opts.get("hold").text());
    let sought = self.sought(&mut lines, opts.get("seek").text(), hit).filter(|_| to).map(usize::cast_signed);
    let Painter { ids, before, rest, .. } = &mut *self.painter;
    let place = |(y, id): (usize, &Id)| Some(ids.iter().position(|one| one == id)?.cast_signed() - y.cast_signed());
    // The first row that both frames have, or the first one of the item that a person pressed: how far it stood above its place in the list.
    let up = before.iter().enumerate().filter(|(_, id)| if held.is_empty() { id.0 != 0 } else { id.0 == item(held) }).find_map(place);
    // What a person reads stays while he does not scroll: a row of an item that is as tall as it was, since one that grows can stand above it.
    let still = before.iter().enumerate().filter(|(_, id)| was.iter().any(|one| one.0 == id.0 && rest.tall.contains(one))).find_map(place).or(up);
    // Another page has none of the empty rows that stood under the one before, and those under a list that was shorter than the screen fill as soon as more of it comes.
    rest.free *= usize::from((skip == 0 || up.is_some()) && was.iter().map(|one| one.1).sum::<usize>() >= high);
    let [most, hidden, free] = [lines.len().cast_signed() - high.cast_signed(), skip.cast_signed(), rest.free.cast_signed()];
    // An item that opened is seen whole, or from its first row on when it is taller than the screen.
    let own = |id: &Id| id.0 == item(held);
    let whole = ids.iter().rposition(own).map_or(0, |end| ids.len() - end - 1).cast_signed().max(most - ids.iter().position(own).unwrap_or(0).cast_signed());
    // An end that got much shorter slides down until a third of the screen is empty at most. What a person folded himself stays under his pointer.
    let floor = if skip == 0 && held.is_empty() && sought.is_none() { -free.max(high.cast_signed() / 3) } else { isize::MIN };
    // How many rows stand below the screen. Under zero it is how many are empty.
    let below = match up {
      _ if full && skip == 0 && held.is_empty() && sought.is_none() => 0,
      // What a person seeks stands in the middle, or where it is in sight already.
      Some(up) if sought.is_some_and(|row| (up..up + high.cast_signed()).contains(&row)) => most - up,
      _ if let Some(row) = sought => (most - row + high.cast_signed() / 2).max(0),
      Some(up) if !held.is_empty() => (most - up).min(whole),
      _ if let Some(up) = still && opts.get("stay").yes() && rest.stood == (last, skip) => (most - up).max(-free),
      Some(up) if skip == 0 && rest.stood.1 == 0 => (most - up).min(0),
      _ if skip > 0 || rest.stood.1 > 0 && rest.last == last => hidden - free,
      _ => 0,
    }.max(floor).min(most);
    let ends = skip == 0 || !held.is_empty() || sought.is_some();
    self.skip = usize::try_from(if ends { below } else { below + free }).unwrap_or(0);
    (rest.last, rest.free) = if ends { (last, usize::try_from(-below).unwrap_or(0)) } else { (rest.last, rest.free) };
    rest.stood = (last, self.skip);
    self.bar = if most > 0 || skip > 0 { opts.get("bar").list() } else { &[] };
    lines.truncate(lines.len() - usize::try_from(below).unwrap_or(0));
    let over = lines.len().saturating_sub(high.saturating_sub(usize::try_from(-below).unwrap_or(0)));
    lines.drain(..over);
    self.painter.ids.drain(..over);
    lines.resize(high, self.list());
    self.painter.ids.resize(high, (0, 0));
    lines
  }

  /// Light each place where a text stands, and one of an item more than the others: the so many-th from its end. It gives the row where that one begins.
  fn sought(&mut self, lines: &mut [Line<'a>], text: &str, hit: Tree<'a>) -> Option<usize> {
    let sought = self.all(text.chars().flat_map(char::to_lowercase));
    if sought.is_empty() {
      return None;
    }
    let (signs, own) = (signs(self.arena, lines), item(hit.at(0).text()));
    let places = self.all(signs.windows(sought.len()).enumerate().filter(|(_, part)| part.iter().map(|(sign, ..)| sign).eq(&sought)).map(|(at, _)| at));
    let row = |at: usize| signs.get(at).map_or(0, |(_, y, _)| *y);
    let hits = self.all(places.iter().copied().filter(|at| self.painter.ids.get(row(*at)).is_some_and(|id| id.0 == own)));
    self.hits = hits.len();
    let one = hits.iter().rev().nth(hit.at(1).size().min(hits.len().saturating_sub(1))).copied();
    let (found, mark) = (self.painter.look("found"), self.painter.look("mark"));
    for at in places {
      for (_, y, x) in signs.iter().skip(at).take(sought.len()) {
        if let Some(cell) = lines.get_mut(*y).and_then(|line| line.get_mut(*x)) {
          cell.style = cell.style.with(if one == Some(at) { found } else { mark });
        }
      }
    }
    one.map(row)
  }

  fn edit(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> Rows<'a> {
    let (value, caret, lead) = (node.at(2).text(), node.at(3).size(), self.cells(opts.get("lead")));
    let edge = span(&lead);
    let inner = wide.saturating_sub(edge).max(2);
    let (mut cells, mut places, mut at) = (self.list(), self.list(), 0);
    let mark = Cell { style: Style { marks: CARET, ..Style::default() }, ..BLANK };
    // code has its inks piece by piece, each with how many characters it has, and is a text to write in as any other
    let (mut code, mut until, mut style) = (opts.get("code").list().iter(), 0, Style::default());
    for sign in value.graphemes(true) {
      let many = sign.chars().count();
      let here = (at..at + many).contains(&caret);
      while at >= until && let Some(piece) = code.next() {
        (until, style) = (until + piece.at(0).size(), self.painter.look(piece.at(1).text()));
      }
      cells.extend((here && sign.ends_with('\n')).then_some(mark));
      let new = cells.len();
      self.push(&mut cells, sign, style);
      cells.iter_mut().skip(new).take(usize::from(here)).for_each(|cell| cell.style.marks |= CARET);
      places.resize(cells.len(), at);
      at += many;
    }
    if caret >= at {
      // the hint begins where the first letter will stand, so the caret stands on it
      let hint = self.said(if value.is_empty() { opts.get("hint").text() } else { "" }, "faint");
      cells.extend(if hint.is_empty() { bumpalo::vec![in self.arena; mark] } else { hint });
      if let Some(cell) = cells.get_mut(places.len()) {
        cell.style.marks |= CARET;
      }
      places.push(at);
    }
    let inks = opts.get("inks").list();
    let ink = |at: usize| inks.iter().find(|one| (one.at(0).size()..one.at(1).size()).contains(&at));
    let rows = breaks(self.arena, &unbroken(&cells, &places, |at| ink(at).is_some()), (inner, inner), (false, true));
    self.rows = self.all(rows.iter().map(|row| places.get(row.start).copied().unwrap_or(at))).into_bump_slice();
    let most = opts.get("most").size().max(1);
    let stands = cells.iter().position(|cell| cell.style.marks & CARET != 0).and_then(|at| rows.iter().position(|row| row.contains(&at))).unwrap_or(0);
    let top = (stands + 1).saturating_sub(most);
    let picked = if let from @ Tree::Number(_) = opts.get("from") { from.size().min(caret)..from.size().max(caret) } else { 0..0 };
    let mark = self.painter.look("mark");
    let mut lines = self.list();
    for (at_row, row) in rows.iter().enumerate().skip(top).take(most) {
      let mut line = if at_row == 0 { lead.clone() } else { blanks(self.arena, edge) };
      line.extend(cells.get(row.clone()).unwrap_or_default().iter().filter(|cell| cell.glyph != NEWLINE).copied());
      self.rest(&mut line, if at_row + 1 == rows.len() && caret >= at && !value.is_empty() { opts.get("rest").text() } else { "" }, wide);
      pad(&mut line, wide);
      // a press sets the caret where it falls, and past the end of a row at that end
      let end = places.get(row.end).copied().unwrap_or(at);
      for (x, cell) in line.iter_mut().enumerate() {
        let here = row.start + x.saturating_sub(edge);
        let to = if here < row.end { places.get(here).copied().unwrap_or(end) } else { end };
        let chip = if x >= edge && here < row.end { ink(to) } else { None };
        cell.on = self.painter.name(text!(self.arena, "caret {}", chip.map_or(to, |one| one.at(0).size())));
        let over = [chip.map(|one| self.painter.look(one.at(2).text())), (x >= edge && here < row.end && picked.contains(&to)).then_some(mark)];
        cell.style = over.into_iter().flatten().fold(cell.style, Style::with);
      }
      lines.push(line);
    }
    self.beyond(&mut lines, (top, rows.len().saturating_sub(top + most)), wide);
    lines
  }

  /// Put what could follow a text behind it, from the cell of the caret on. It takes free cells alone, so it moves nothing.
  fn rest(&mut self, line: &mut Line<'a>, rest: &str, wide: usize) {
    let mut told = self.said(rest.split('\n').next().unwrap_or_default(), "faint aside");
    let room = (wide + 1).saturating_sub(span(line));
    if room < 2 || told.is_empty() {
      return;
    }
    if span(&told) > room {
      told.truncate(clip(&told, room - 1).len());
      told.extend(self.said("…", "faint aside"));
    }
    if let Some(first) = told.first_mut() {
      first.style.marks |= CARET;
    }
    line.pop();
    line.extend(told);
  }

  /// Say at the ends of a text how many of its rows stand above and below what is seen.
  fn beyond(&mut self, lines: &mut [Line<'a>], (above, below): (usize, usize), wide: usize) {
    for (hidden, sign, line) in [(above, "↑", 0), (below, "↓", lines.len().saturating_sub(1))] {
      if hidden > 0 && let Some(line) = lines.get_mut(line) {
        let told = self.said(text!(self.arena, " {sign} {hidden}"), "dim");
        let room = wide.saturating_sub(span(&told));
        line.truncate(clip(line, room).len());
        pad(line, room);
        line.extend_from_slice(&told);
      }
    }
  }
}

#[cfg(test)]
mod tests {
  use super::*;
  use serde_json::{Value, json};

  fn framed(painter: &mut Painter, tree: &Value, wide: usize, high: usize) -> String {
    let bump = Bump::new();
    painter.frame(Tree::of(&tree.to_string(), &bump).unwrap(), (wide, high), &bump).unwrap().to_owned()
  }

  fn drawn(tree: &Value, wide: usize, high: usize) -> (Painter, Vec<String>) {
    let mut painter = Painter::default();
    framed(&mut painter, tree, wide, high);
    let rows = shown(&painter);
    (painter, rows)
  }

  fn shown(painter: &Painter) -> Vec<String> {
    painter.stands().map(|row| {
      let signs: String = row.iter().filter(|cell| cell.glyph != HALF).map(|cell| cell.glyph.checked_sub(CLUSTERS).map_or_else(|| char::from_u32(cell.glyph).unwrap().to_string(), |at| painter.clusters[at as usize].to_string())).collect();
      signs.trim_end().to_owned()
    }).collect()
  }

  #[test]
  fn a_wide_sign_takes_two_columns_and_never_half_a_place() {
    let (_, rows) = drawn(&json!(["t", {}, [["日本語 ok 👩‍💻!", ""]]]), 5, 4);
    assert_eq!(rows, ["日本", "語 ok", "👩‍💻!", ""]);
  }

  /// Words on a ground that broke over two rows painted the blank at the end of the first one too.
  #[test]
  fn the_ground_of_broken_words_ends_with_the_last_word_of_the_row() {
    let (painter, rows) = drawn(&json!(["t", {}, [["aa bb cc", "on:#112233"]]]), 6, 2);
    assert_eq!(rows, ["aa bb", "cc"]);
    let ground: Vec<String> = painter.stands().map(|row| row.iter().map(|cell| if cell.style.paper == 0 { '.' } else { '#' }).collect()).collect();
    assert_eq!(ground, ["#####.", "##...."]);
  }

  /// A menu that opened over half of a wide sign left a piece of itself there once it closed.
  #[test]
  fn a_wide_sign_that_is_half_covered_is_a_space_and_comes_back_whole() {
    let mut painter = Painter::default();
    let mut step = |over: Option<usize>| {
      let page = json!(["t", {}, [["日本語ab", ""]]]);
      let page = over.map_or_else(|| page.clone(), |x| json!(["c", {}, [page, ["o", {"x": x, "w": 1}, ["t", {}, [["X", ""]]]]]]));
      let text = framed(&mut painter, &page, 10, 1);
      (shown(&painter).join(""), text)
    };
    assert_eq!(step(Some(1)).0, " X本語ab");
    assert!(step(None).1.contains("日"));
    assert_eq!(step(Some(2)).0, "日X 語ab");
    assert!(step(None).1.contains("本"));
  }

  /// A notice in the plain ink stood over the page, and a letter from below it stood between two of its words.
  #[test]
  fn between_the_words_of_a_float_nothing_of_the_page_shows() {
    let (_, rows) = drawn(&json!(["c", {}, [["t", {}, [["abcdefgh", ""]]], ["o", {"x": 0, "w": 7}, ["t", {}, [["  X Y  ", ""]]]]]]), 8, 1);
    assert_eq!(rows, ["abX Yfgh"]);
  }

  #[test]
  fn code_that_a_person_writes_has_its_inks_and_breaks_as_words_do() {
    let (painter, rows) = drawn(&json!(["e", {"most": 2, "code": [[3, "#ff0000"], [3, ""], [5, "#ff0000"], [0, ""]]}, "def é 12 45!", 12]), 7, 2);
    assert_eq!(rows, ["def é", "12 45!"]);
    assert_eq!(painter.base.iter().map(|cell| if cell.style.ink == 0 { '.' } else { 'x' }).collect::<String>(), "xxx....xxxxx..");
  }

  #[test]
  fn a_light_rolls_from_way_to_way_over_a_word_with_no_step_of_the_widgets_and_no_jump() {
    let mut painter = Painter { theme: HashMap::from([("lit".to_owned(), Style::word("#ffffff"))]), ..Painter::default() };
    framed(&mut painter, &json!(["t", {}, [["⣇ ", "turns"], ["works on", "#000000 glow"], [" it", ""]]]), 14, 1);
    assert!(painter.lives());
    let mut at = |time: f64| {
      painter.time = time;
      painter.again();
      painter.old.iter().skip(2).take(9).map(|cell| cell.style.ink & 0xFF).collect::<Vec<_>>()
    };
    let (first, middle, last, back) = (at(0.0), at(ROUND * 0.25), at(ROUND * 0.5), at(ROUND * 0.75));
    assert!(first[0] > 200 && first[7] == 0 && last[7] > 200 && last[0] == 0, "{first:?} {last:?}");
    assert_eq!((&middle, middle[8]), (&back, 0), "it comes back as it went, and lights no word beside it");
    let ways = [0_u32, 1, 2, 3, 4, 5].map(|way| [0.1, 0.35, 0.6].map(|part| at(f64::from(way).mul_add(STAYS, part * ROUND))));
    assert!((1..6).all(|way| !ways[..way].contains(&ways[way])), "{ways:?}");
    let pictures = (0_u32..1500).map(|n| at(f64::from(n) / 30.0)).collect::<Vec<_>>();
    let leaps = pictures.windows(2).map(|two| two[0].iter().zip(&two[1]).map(|(one, two)| one.abs_diff(*two)).max().unwrap_or(0)).collect::<Vec<_>>();
    let over = |n: u32| (f64::from(n) / 30.0).rem_euclid(STAYS) > STAYS - ROUND / 2.0;
    assert!((0..).zip(&leaps).all(|(n, leap)| *leap < if over(n) { 52 } else { 65 }), "a cell leaps from one picture to the next, of 255: {leaps:?}");
  }

  /// The words of all agents that worked had a light as strong as what he read, and many that move at once are too much.
  #[test]
  fn one_word_at_a_time_has_the_whole_light_and_a_theme_can_stop_it() {
    let most = |rows: [&str; 3]| {
      let mut painter = Painter { theme: HashMap::from([("lit".to_owned(), Style::word("#ffffff"))]), ..Painter::default() };
      let rows = rows.map(|style| json!(["t", {}, [["works on", format!("#000000 {style}")]]]));
      framed(&mut painter, &json!(["c", {}, rows]), 8, 3);
      let mut most = [0; 3];
      for n in 0_u32..72 {
        painter.time = f64::from(n) / 30.0;
        painter.again();
        for (most, row) in most.iter_mut().zip(painter.old.chunks(8)) {
          *most = row.iter().map(|cell| cell.style.ink & 0xFF).fold(*most, u32::max);
        }
      }
      most.map(|ink| ink > 200)
    };
    assert_eq!(most(["glow", "glow", "glow-soft"]), [false, true, false]);
    assert_eq!(most(["glow-soft", "", "glow-soft"]), [false, false, true]);
    let theme = ["glow", "glow-soft", "turns"].map(|word| (word.to_owned(), Style::word("")));
    let mut painter = Painter { theme: HashMap::from(theme), ..Painter::default() };
    framed(&mut painter, &json!(["t", {}, [["⣇ ", "accent turns"], ["works on", "dim glow"], [" it", "glow-soft"]]]), 14, 1);
    assert!(!painter.lives());
  }

  #[test]
  fn a_spinner_turns_with_the_clock() {
    let mut painter = drawn(&json!(["t", {}, [["⣇ runs", "turns"], [" ⣇", ""]]]), 14, 1).0;
    painter.time = 0.3;
    painter.again();
    assert_eq!(shown_now(&painter), "⠟ runs ⣇");
    assert!(!drawn(&json!(["t", {}, [["it rests", ""]]]), 14, 1).0.lives());
  }

  /// An image went away while the pointer was on it, since the light took the number from its cells.
  #[test]
  fn a_pointer_lights_words_and_leaves_the_color_of_a_square_and_the_number_of_an_image() {
    let mut painter = Painter { theme: HashMap::from([("over".to_owned(), Style::word("#ffffff"))]), ..Painter::default() };
    framed(&mut painter, &json!(["t", {"on": "kind"}, [["■ ", "#102030"], ["Kits", "#405060"], ["\u{10eeee}\u{305}", "#000007"]]]), 10, 1);
    let (square, image) = (painter.old[0].style.ink, painter.old[6].style.ink);
    assert!(painter.hover(Some((3, 0))));
    painter.again();
    assert_eq!([0, 2, 6].map(|at| painter.old[at].style.ink), [square, Style::word("#ffffff").ink, image]);
  }

  /// Over ssh each picture of a light wrote the whole style of each cell that it reached, some 5 KB in a window of a phone.
  #[test]
  fn a_light_writes_only_the_inks_that_it_changes() {
    let mut painter = Painter { theme: HashMap::from([("lit".to_owned(), Style::word("#ffffff")), ("dim".to_owned(), Style::word("#000000 on #202020 bold")), ("accent".to_owned(), Style::word("#e0935a"))]), ..Painter::default() };
    framed(&mut painter, &json!(["t", {}, [["it works on a word that is as long as a row", "dim glow"]]]), 68, 1);
    let all = [0_u32, 1, 2, 3, 4, 5].map(|way| (0_u32..66).map(|n| { painter.time = f64::from(way).mul_add(STAYS, f64::from(n) / 30.0); painter.again().len() }).sum::<usize>());
    assert!(all.iter().all(|bytes| *bytes < 26_000), "{all:?}");
  }

  fn shown_now(painter: &Painter) -> String {
    painter.old.iter().filter_map(|cell| char::from_u32(cell.glyph)).collect::<String>().trim_end().to_owned()
  }

  #[test]
  fn what_could_follow_a_text_stands_behind_its_caret_and_adds_no_row() {
    let rows = |value: &str, caret: usize, rest: &str| drawn(&json!(["e", {"most": 3, "rest": rest}, value, caret]), 8, 3).1;
    assert_eq!(rows("sit", 3, " push now"), ["sit pus…", "", ""]);
    assert_eq!(rows("sit", 3, " log\nmore"), ["sit log", "", ""]);
    assert_eq!(rows("sit", 2, " log"), ["sit", "", ""], "the caret is not at its end");
    assert_eq!(rows("", 0, "sit"), ["", "", ""]);
    assert_eq!(rows("one\ntwo", 7, " more"), ["one", "two more", ""]);
    assert_eq!(rows("1234567", 7, "89"), ["1234567", "", ""], "no cell is free behind the caret");
  }

  /// The bar of a box was painted with the color that the terminal had told, and stood in a black cell on a page with a picture behind it.
  #[test]
  fn a_sign_with_no_ground_stands_on_the_page_also_inside_of_a_box() {
    let mut painter = Painter::default();
    let page = json!(["t", {"fill": "on:#112233"}, [["|", "#445566 on:none"], ["a", ""]]]);
    let text = framed(&mut painter, &page, 4, 1);
    let (bar, words) = text.split_once('|').unwrap();
    assert!(!bar.contains("48;2") && words.contains("48;2;17;34;51"), "{text:?}");
  }

  #[test]
  fn a_chip_in_a_text_has_one_name_and_stands_on_one_row() {
    let (painter, rows) = drawn(&json!(["e", {"most": 3, "inks": [[4, 9, "on:#112233"]]}, "see [a b] o", 11]), 8, 3);
    assert_eq!(rows, ["see", "[a b] o", ""]);
    let row = painter.stands().nth(1).unwrap();
    assert!(row[..5].iter().all(|cell| cell.on == row[0].on && cell.style.paper == 0x0111_2233));
    assert!(row[5].on != row[0].on && row[5].style.paper == 0);
  }

  #[test]
  fn an_end_that_gets_much_shorter_leaves_a_third_empty_at_most() {
    let feed = |full: bool, many: usize| json!(["f", {"full": full}, [["a", ["t", {}, [["a1\na2\na3\na4\na5\na6\na7\na8\na9", ""]]]], ["b", ["t", {}, [[vec!["b"; many].join("\n"), ""]]]]]]);
    let mut painter = Painter::default();
    let mut free = |full, many| {
      framed(&mut painter, &feed(full, many), 9, 9);
      let news: Value = serde_json::from_slice(&painter.news).unwrap();
      (shown(&painter).iter().rev().take_while(|row| row.is_empty()).count(), news[5].clone())
    };
    let stands = |empty, room| (empty, json!(room));
    let ways = [free(false, 9), free(false, 7), free(false, 1), free(false, 1), free(true, 1)];
    assert_eq!(ways, [stands(0, 9), stands(2, 7), stands(3, 6), stands(3, 6), stands(0, 9)], "the room for the list is told without its empty rows");
  }

  /// The first frame after a tall block shrank has too few items, since their number was chosen by the heights of the frame before.
  #[test]
  fn a_list_that_was_short_for_one_frame_leaves_a_third_empty_at_most() {
    let item = |key: &str, many: usize| json!([key, ["t", {}, [[vec![key; many].join("\n"), ""]]]]);
    let mut painter = Painter::default();
    let mut free = |items: Vec<Value>| {
      framed(&mut painter, &json!(["f", {}, items]), 9, 9);
      shown(&painter).iter().rev().take_while(|row| row.is_empty()).count()
    };
    let ways = [free(vec![item("a", 9), item("b", 9)]), free(vec![item("b", 2)]), free(vec![item("a", 9), item("b", 2)])];
    assert_eq!(ways, [0, 7, 3]);
  }

  #[test]
  fn rows_that_do_not_fit_are_counted_and_the_caret_stays() {
    let ten = json!(["t", {}, [["1\n2\n3\n4\n5\n6\n7\n8\n9\n10", ""]]]);
    let (_, rows) = drawn(&json!(["c", {}, [["f", {}, [["a", ["t", {}, [["said", ""]]]]]], ten, ["e", {"most": 3}, "me", 2]]]), 20, 8);
    assert_eq!(rows, ["said", "", "", "1", "2", "3", "… 7 more rows", "me"]);
  }

  /// In a cut line of code or output 3 hidden signs and 3,000 looked alike.
  #[test]
  fn a_cut_line_of_code_says_how_many_signs_it_hides() {
    let row = |opts: Value, wide: usize| drawn(&json!(["t", opts, [["ab日cdefghij".repeat(10), ""]]]), wide, 1).1.remove(0);
    let (code, name) = (row(json!({"cut": true, "char": true, "right": [["9 s", ""]]}), 40), row(json!({"cut": true}), 40));
    let (stands, hidden) = code.split_once("…+").unwrap();
    let hidden: usize = hidden.split_whitespace().next().unwrap().parse().unwrap();
    assert_eq!(stands.chars().count() + hidden, 110, "{code}");
    assert!(code.ends_with(" 9 s") && name.ends_with('…'), "{code} {name}");
    assert!(row(json!({"cut": true, "char": true}), 12).ends_with('…'), "a narrow cell keeps its words");
  }

  /// A drag that went past the end of a short talk marked nothing, and one that began there marked what stood above the pointer.
  #[test]
  fn a_drag_over_the_empty_rows_under_a_talk_marks_up_to_its_end() {
    let talk = json!(["c", {}, [["t", {}, [["top", ""]]], ["f", {}, [["a", ["t", {}, [["said 0\nsaid 1\nsaid 2", ""]]]]]], ["e", {"most": 3}, "me", 2]]]);
    let (mut painter, rows) = drawn(&talk, 20, 8);
    assert_eq!(rows, ["top", "said 0", "said 1", "said 2", "", "", "", "me"]);
    let mut went = |from: (usize, usize), to: (usize, usize)| {
      painter.mark(Some(from));
      painter.drag(to.0, to.1);
      painter.picked().into_iter().map(|(row, ..)| row).collect::<Vec<_>>()
    };
    assert_eq!(went((2, 0), (5, 5)), ["said 1", "said 2"]);
    assert_eq!(went((5, 5), (3, 0)), ["said 2"]);
    assert_eq!(went((5, 5), (6, 1)), Vec::<String>::new());
    painter.take(5, 5, true);
    assert_eq!(painter.picked(), [], "an empty row has no line to take");
  }

  /// The empty lines of a block of code went out of each copy once their numbers showed.
  #[test]
  fn an_empty_line_of_code_stays_in_what_is_taken_and_a_frame_does_not() {
    let line = |lead: &str, said: &str| json!(["t", {"lead": [[lead, "aside"]]}, [[said, ""]]]);
    let (mut painter, _) = drawn(&json!(["c", {}, [line("1  ", "one"), line("2  ", ""), line("3  ", "two"), line("└  ", ""), line("4  ", "three")]]), 20, 5);
    painter.mark(Some((0, 0)));
    painter.drag(4, 19);
    assert_eq!(painter.picked().iter().map(|(row, ..)| row.trim()).collect::<Vec<_>>(), ["one", "", "two", "three"]);
  }

  #[test]
  fn a_feed_shows_its_end_and_tells_how_tall_each_item_is() {
    let items: Vec<Value> = (0..50).map(|n| json!([format!("i{n}"), ["t", {}, [[format!("{n}\n-"), ""]]]])).collect();
    let (mut painter, rows) = drawn(&json!(["f", {"skip": 1}, items]), 9, 4);
    assert_eq!(rows, ["-", "48", "-", "49"]);
    let news: Value = serde_json::from_str(painter.news().unwrap()).unwrap();
    assert_eq!((&news[1][0], news[1].as_array().unwrap().len()), (&json!(["i49", 2]), 5));
    assert_eq!(painter.news(), None);
  }

  /// Each place of a tall item in turn, from its end back and one step more, then one that is in sight already.
  #[test]
  fn what_is_sought_comes_into_sight_also_where_its_words_stand_on_two_rows() {
    let said = (0..60).map(|n| if n % 20 == 7 { format!("{n} the Old\nHarbor") } else { n.to_string() }).collect::<Vec<_>>().join("\n").replace("Old\n", "Old ");
    let seek = |painter: &mut Painter, nth: usize| {
      framed(painter, &json!(["f", {"seek": "old harbor", "hit": ["one", nth], "to": true}, [["one", ["t", {}, [[said, ""]]]], ["two", ["t", {}, [["end", ""]]]]]]), 12, 9);
      let (rows, news) = (shown(painter), serde_json::from_str::<Value>(str::from_utf8(&painter.news).unwrap()).unwrap());
      (rows.iter().position(|row| row.ends_with("the Old")).map(|at| (at, rows[at + 1].clone())), rows[8].clone(), news[4].clone())
    };
    let mut painter = Painter::default();
    let found = |last: &str| (Some((4, "Harbor".to_owned())), last.to_owned(), json!(3));
    assert_eq!(seek(&mut painter, 0), found("50"));
    assert_eq!(seek(&mut painter, 1), found("30"));
    assert_eq!(seek(&mut painter, 2), found("10"));
    assert_eq!(seek(&mut painter, 9), found("10"), "past the first one it stays there");
  }

  #[test]
  fn what_gets_shorter_at_the_end_moves_no_row_down() {
    let feed = |skip: usize, items: &[(&str, &str)]| json!(["f", {"skip": skip}, items.iter().map(|(key, text)| json!([key, ["t", {}, [[text, ""]]]])).collect::<Vec<_>>()]);
    let mut painter = Painter::default();
    let mut step = |skip, items: &[(&str, &str)]| {
      framed(&mut painter, &feed(skip, items), 9, 9);
      shown(&painter).join(" ")
    };
    let said = "a1\na2\na3\na4\na5\na6\na7";
    assert_eq!(step(0, &[("a", said), ("b", "b1\nb2\nb3\nb4")]), "a3 a4 a5 a6 a7 b1 b2 b3 b4");
    assert_eq!(step(0, &[("a", said), ("b", "b1")]).trim_end(), "a3 a4 a5 a6 a7 b1", "the rest of it is gone, and nothing moved");
    assert_eq!(step(0, &[("a", said), ("b", "b1"), ("c", "c1\nc2")]).trim_end(), "a3 a4 a5 a6 a7 b1 c1 c2", "what comes next fills the rows");
    assert_eq!(step(1, &[("a", said), ("b", "b1"), ("c", "c1\nc2")]), "a2 a3 a4 a5 a6 a7 b1 c1 c2", "a turn of the wheel moves by its own rows alone");
    assert_eq!(step(0, &[("a", said), ("b", "b1"), ("c", "c1\nc2")]).trim_end(), "a3 a4 a5 a6 a7 b1 c1 c2");
    assert_eq!(step(0, &[("a", said), ("b", "b1"), ("c", "c1\nc2\nc3\nc4")]), "a4 a5 a6 a7 b1 c1 c2 c3 c4");
  }

  #[test]
  fn no_text_can_send_a_command_to_the_terminal() {
    let mut painter = Painter::default();
    let text = framed(&mut painter, &json!(["t", {}, [["a\u{1b}]52;c;aGk=\u{7}\u{9b}2Jb", ""]]]), 30, 1);
    assert!(text.contains("a]52;c;aGk=2Jb"));
  }

  #[test]
  fn the_second_frame_writes_only_what_changed() {
    let mut painter = Painter::default();
    framed(&mut painter, &json!(["t", {}, [["one two", ""]]]), 30, 2);
    let text = framed(&mut painter, &json!(["t", {}, [["one six", ""]]]), 30, 2);
    assert_eq!(text, "\x1b[?2026h\x1b[?25l\x1b[1;5H\x1b[0msix\x1b[0m\x1b[?2026l");
  }
}
