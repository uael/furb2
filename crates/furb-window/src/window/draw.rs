//! draw: a tree of widgets becomes rows of cells, and what changed of them becomes the bytes for a terminal.
//! Only this knows how wide a text is, and `fit` and `feed` alone hide rows. `fit` says how many.
use crate::{arena::{Arena, List}, tree::Tree};
use serde::{Serialize, Serializer};
use std::{alloc::Allocator, collections::HashMap, fmt::Write as _, iter::{chain, repeat_n}, mem, ops::Range};
use unicode_segmentation::UnicodeSegmentation as _;
use unicode_width::UnicodeWidthStr as _;

const BOLD: u16 = 1;
const DIM: u16 = 2;
const ITALIC: u16 = 4;
const UNDER: u16 = 8;
const STRIKE: u16 = 16;
const REVERSE: u16 = 32;
/// The caret stands on this cell.
const CARET: u16 = 64;
/// A mark beside a text, such as the number of its line. A copy leaves it out.
const ASIDE: u16 = 128;
/// The text of a row goes on in the next one: in the same word, or after a space.
const ON: u16 = 256;
const SPACED: u16 = 512;
const MARKS: [(&str, u16, u8); 6] = [("bold", BOLD, 1), ("dimmed", DIM, 2), ("italic", ITALIC, 3), ("under", UNDER, 4), ("strike", STRIKE, 9), ("reverse", REVERSE, 7)];
const NEWLINE: u32 = 10;
const SPACE: u32 = 32;
/// The bar beside the feed. It stands beside empty rows of a text too, so it says nothing of what a row is.
const BAR: u32 = 0x2590;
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
  /// The place of the name that a click here has, from 1 on.
  on: u16,
  wide: u8,
}

type Line<'a> = List<'a, Cell>;

/// What outlives a frame. Each list keeps its memory from one frame to the next.
#[derive(Default)]
pub(crate) struct Painter {
  theme: HashMap<String, Style>,
  clusters: Vec<Box<str>>,
  /// The names that a press can have, one after the other, and where each one ends.
  names: String,
  ends: Vec<usize>,
  /// The number of each item of a feed, from 1 on.
  items: HashMap<Box<str>, usize>,
  /// What the last frame says of itself, and what of that was told.
  news: Vec<u8>,
  told: Vec<u8>,
  /// The cells that stand on the terminal, row by row, and those that come.
  old: Vec<Cell>,
  new: Vec<Cell>,
  /// The last frame without what the pointer adds to it.
  base: Vec<Cell>,
  wide: usize,
  out: String,
  /// Which row of which item each row of the feed shows, now and in the frame before, and the row of the screen where the feed begins.
  ids: Vec<Id>,
  before: Vec<Id>,
  top: usize,
  /// How many columns the feed has. What stands beside it is no part of a mark that goes over the feed.
  across: usize,
  /// The name under the pointer.
  over: String,
  drag: Option<Drag>,
}

/// A row of an item by the number of the item, or a row of the screen by 0.
type Id = (usize, usize);

/// What a drag of the mouse went over. It holds each row that it met, so a text can be longer than the screen.
struct Drag {
  from: (Id, usize),
  to: (Id, usize),
  at: (usize, usize),
  rows: Vec<(Id, Vec<Cell>)>,
  feed: bool,
}

/// One frame while it is laid out. Its rows stand in the arena of the step.
struct Frame<'p, 'a> {
  painter: &'p mut Painter,
  arena: Arena<'a>,
  laid: List<'a, (&'a str, usize)>,
  skip: usize,
  rows: &'a [usize],
  ids: List<'a, Id>,
  top: usize,
  /// The bar beside the feed: how many rows stand above the screen, how many on it, and how many there are.
  bar: &'a [Tree<'a>],
  /// What stands over the frame: a column, a row and its lines.
  floats: List<'a, (usize, usize, List<'a, Line<'a>>)>,
}

/// How tall each item of a feed is, by its name.
struct Laid<'a>(&'a [(&'a str, usize)]);

impl Serialize for Laid<'_> {
  fn serialize<S: Serializer>(&self, to: S) -> Result<S::Ok, S::Error> {
    to.collect_map(self.0.iter().copied())
  }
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
      return Self { paper: color(paper), ..Self::default() };
    }
    if word == "aside" {
      return Self { marks: ASIDE, ..Self::default() };
    }
    let marks = MARKS.iter().find(|(name, ..)| *name == word).map_or(0, |(_, bit, _)| *bit);
    Self { ink: color(word), paper: 0, marks }
  }

  fn codes(self, to: &mut String) {
    to.push_str("\x1b[0");
    for (_, bit, code) in MARKS {
      if self.marks & bit != 0 {
        let _all = write!(to, ";{code}");
      }
    }
    for (color, code) in [(self.ink, 38), (self.paper, 48)] {
      if color != 0 {
        let [_, red, green, blue] = color.to_be_bytes();
        let _all = write!(to, ";{code};2;{red};{green};{blue}");
      }
    }
    to.push('m');
  }
}

fn blank(style: Style) -> Cell {
  Cell { glyph: SPACE, style, on: 0, wide: 1 }
}

fn span(line: &[Cell]) -> usize {
  line.iter().map(|cell| usize::from(cell.wide)).sum()
}

fn pad(line: &mut Line<'_>, wide: usize) {
  let more = wide.saturating_sub(span(line));
  line.extend(repeat_n(blank(Style::default()), more));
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

/// Where a text breaks: after a space where it can, or anywhere when `any`. With `keep`, a space that no longer fits begins the next row.
fn breaks<'a>(arena: Arena<'a>, cells: &[Cell], (first, rest): (usize, usize), (any, keep): (bool, bool)) -> List<'a, Range<usize>> {
  let (mut found, mut room) = (arena.list(), first.max(2));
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

/// Give a style to each place of a line where a text stands, whatever its case.
fn light(arena: Arena<'_>, line: &mut [Cell], sought: &[char], style: Style) {
  let signs = arena.all(line.iter().map(|cell| char::from_u32(cell.glyph).and_then(|sign| sign.to_lowercase().next()).unwrap_or(' ')));
  for (at, _) in signs.windows(sought.len()).enumerate().filter(|(_, part)| *part == sought) {
    for cell in line.iter_mut().skip(at).take(sought.len()) {
      cell.style = cell.style.with(style);
    }
  }
}

/// Whether a name takes no press: there is none, a text to type in, or a thing that only tells or takes the wheel.
pub(super) fn still(name: &str) -> bool {
  name.is_empty() || name.starts_with("caret ") || name.starts_with("tell ")
}

/// Put a line on a grid of cells, where a wide sign takes two.
fn grid<A: Allocator>(to: &mut Vec<Cell, A>, line: &[Cell], wide: usize) {
  let end = to.len() + wide;
  for cell in clip(line, wide) {
    to.push(*cell);
    if cell.wide > 1 {
      to.push(Cell { glyph: HALF, ..*cell });
    }
  }
  to.resize(end, blank(Style::default()));
}

impl Painter {
  pub(crate) fn dress(&mut self, theme: Tree<'_>) {
    self.theme = theme.table().iter().map(|(name, said)| ((*name).to_owned(), said.text().split(' ').fold(Style::default(), |all, one| all.with(Style::word(one))))).collect();
  }

  /// Forget what stands on the terminal, so the next frame writes each cell.
  pub(crate) fn forget(&mut self) {
    self.old.clear();
  }

  /// The rows of the last frame.
  fn stands(&self) -> impl Iterator<Item = &[Cell]> {
    self.base.chunks(self.wide.max(1))
  }

  /// How many rows the last frame has.
  fn high(&self) -> usize {
    self.base.len() / self.wide.max(1)
  }

  /// The place of a name that a press can have, from 1 on.
  fn name(&mut self, name: &str) -> u16 {
    let last = u16::try_from(self.ends.len()).unwrap_or(0);
    if last > 0 && self.named(last) == name {
      return last;
    }
    self.names.push_str(name);
    self.ends.push(self.names.len());
    u16::try_from(self.ends.len()).unwrap_or(0)
  }

  fn named(&self, on: u16) -> &str {
    let on = usize::from(on);
    let Some(end) = on.checked_sub(1).and_then(|on| self.ends.get(on)) else { return "" };
    let start = on.checked_sub(2).and_then(|on| self.ends.get(on)).copied().unwrap_or(0);
    self.names.get(start..*end).unwrap_or_default()
  }

  /// The number of an item of a feed.
  fn item(&mut self, key: &str) -> usize {
    if let Some(item) = self.items.get(key) {
      return *item;
    }
    let item = self.items.len() + 1;
    self.items.insert(key.into(), item);
    item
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
    y.checked_sub(self.top).and_then(|at| self.ids.get(at)).copied().unwrap_or((0, y))
  }

  /// Begin to mark at this place, or mark nothing.
  pub(crate) fn mark(&mut self, from: Option<(usize, usize)>) {
    self.drag = from.filter(|(_, x)| *x < self.across).map(|(y, x)| {
      let from = (self.id(y), x);
      Drag { from, to: from, at: (y, x), rows: Vec::new(), feed: from.0.0 > 0 }
    });
    self.meet();
  }

  /// Mark up to this place. It says how the feed must move when the place is at an edge of it.
  pub(crate) fn drag(&mut self, y: usize, x: usize) -> i32 {
    let (top, end) = (self.top, self.top + self.ids.len());
    let Some(drag) = &mut self.drag else { return 0 };
    drag.at = (y, x);
    let feed = drag.feed;
    self.meet();
    if !feed { 0 } else if y <= top { 1 } else if y + 1 >= end { -1 } else { 0 }
  }

  /// The next thing under or over a place that takes a press, as a column and a row. With no place it is the first of the screen or the last of the room.
  pub(crate) fn beside(&self, from: Option<(usize, usize)>, down: bool) -> Option<(usize, usize)> {
    let (x, y) = from.unwrap_or((0, if down { 0 } else { self.top + self.ids.len() }));
    let (here, wide) = (self.at(x, y), self.wide.max(1));
    let place = |at: usize| (at % wide, at / wide);
    let takes = |(x, y): &(usize, usize)| {
      let name = self.at(*x, *y);
      !(still(name) || name == here || name == "bar")
    };
    let from = y * wide + x;
    let (x, y) = if down { (from + 1..self.base.len()).map(place).find(takes) } else { (0..from).rev().map(place).find(takes) }?;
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
    let part = |cell: &Cell| cell.glyph > 127 || char::from_u32(cell.glyph).is_some_and(|sign| sign.is_alphanumeric() || "_-./".contains(sign));
    let goes = |y: usize| self.stands().nth(y).is_some_and(|row| row.iter().any(|cell| cell.style.marks & (ON | SPACED) != 0));
    let row = self.stands().nth(y).unwrap_or_default();
    let (mut from, mut to) = ((y, x), (y, x));
    if line {
      from = ((0..y).rev().take_while(|y| goes(*y)).last().unwrap_or(y), 0);
      to = ((y..self.high()).take_while(|y| goes(*y)).last().map_or(y, |y| y + 1), row.len());
    } else if row.get(x).is_some_and(part) {
      from.1 = row.iter().take(x).rposition(|cell| !part(cell)).map_or(0, |at| at + 1);
      to.1 = x + row.iter().skip(x).position(|cell| !part(cell)).unwrap_or(row.len() - x) - 1;
    }
    let (one, two) = (self.id(from.0), self.id(to.0));
    if let Some(drag) = &mut self.drag {
      (drag.from, drag.to, drag.at) = ((one, from.1), (two, to.1), (usize::MAX, 0));
    }
  }

  /// Give a drag the rows that the frame shows now, beside those that it met before.
  fn meet(&mut self) {
    let Some(mut drag) = self.drag.take() else { return };
    let shown = if drag.feed { self.top..self.top + self.ids.len() } else { 0..self.high() };
    let rows = self.stands().enumerate().skip(shown.start).take(shown.len()).map(|(y, row)| (self.id(y), row.to_vec()));
    let new: Vec<(Id, Vec<Cell>)> = rows.filter(|(id, _)| !drag.feed || id.0 > 0).collect();
    if let Some((first, _)) = new.first() {
      if let Some(at) = drag.rows.iter().position(|(id, _)| id == first) {
        let end = drag.rows.len().min(at + new.len());
        drag.rows.splice(at..end, new);
      } else if let Some(at) = drag.rows.first().and_then(|(old, _)| new.iter().position(|(id, _)| id == old)) {
        let end = drag.rows.len().min(new.len() - at);
        drag.rows.splice(..end, new);
      } else if drag.rows.is_empty() {
        drag.rows = new;
      }
    }
    if drag.at.0 != usize::MAX {
      let y = drag.at.0.clamp(shown.start, shown.end.saturating_sub(1).max(shown.start));
      drag.to = (self.id(y), drag.at.1);
    }
    self.drag = Some(drag);
  }

  /// The columns that a drag marks of the row with this name.
  fn marks(&self, id: Id) -> Range<usize> {
    let Some(drag) = &self.drag else { return 0..0 };
    let place = |id: Id| drag.rows.iter().position(|(one, _)| *one == id);
    let (Some(one), Some(two), Some(here)) = (place(drag.from.0), place(drag.to.0), place(id)) else { return 0..0 };
    let (one, two) = ((one, drag.from.1), (two, drag.to.1));
    let (from, to) = (one.min(two), one.max(two));
    if from == to && drag.at.0 != usize::MAX || here < from.0 || here > to.0 {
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
        if cell.style.marks & ASIDE == 0 {
          put(&self.clusters, &mut text, cell.glyph);
        } else {
          aside |= cell.glyph != SPACE && cell.glyph != BAR;
          text.push(' ');
        }
        on |= cell.style.marks & (ON | SPACED);
      }
      let lead = line.iter().filter(|cell| cell.glyph != HALF).take_while(|cell| cell.glyph == SPACE || cell.style.marks & ASIDE != 0).count();
      let joined = (on != 0).then_some(if on & SPACED == 0 { "" } else { " " });
      (!(marks.is_empty() || aside && text.trim().is_empty())).then(|| (text.trim_end().to_owned(), joined, lead, marks.start))
    }).collect()
  }

  /// How tall each item of the feed is, how many of its rows are hidden below, and where each row of the input begins, when it changed.
  pub(crate) fn news(&mut self) -> Option<&[u8]> {
    if self.news == self.told {
      return None;
    }
    self.told.clone_from(&self.news);
    Some(&self.told)
  }

  fn look(&self, words: &str) -> Style {
    words.split(' ').fold(Style::default(), |all, one| all.with(self.theme.get(one).copied().unwrap_or_else(|| Style::word(one))))
  }

  /// The text that brings the terminal from the last frame to this one.
  pub(crate) fn frame(&mut self, tree: Tree<'_>, (wide, high): (usize, usize), arena: Arena<'_>) -> serde_json::Result<&str> {
    self.across = wide;
    self.names.clear();
    self.ends.clear();
    mem::swap(&mut self.before, &mut self.ids);
    let mut frame = Frame { painter: self, arena, laid: arena.list(), skip: 0, rows: &[], ids: arena.list(), top: 0, bar: &[], floats: arena.list() };
    let lines = frame.block(tree, wide, Some(high));
    let Frame { laid, skip, rows, ids, top, bar, floats, .. } = frame;
    self.news.clear();
    serde_json::to_writer(&mut self.news, &("laid", Laid(&laid), skip, rows))?;
    if self.wide != wide {
      self.forget();
    }
    (self.wide, self.top) = (wide, top);
    self.ids.clear();
    self.ids.extend_from_slice(&ids);
    let mut base = mem::take(&mut self.base);
    base.clear();
    for y in 0..high {
      grid(&mut base, lines.get(y).map_or(&[], Vec::as_slice), wide);
    }
    if let [from, size, of] = bar && of.size() > 0 {
      let (style, on, tall, of) = (self.look("line"), self.name("bar"), ids.len(), of.size());
      let long = size.size().saturating_mul(tall).div_ceil(of).max(2);
      let from = (from.size().saturating_mul(tall) / of).min(tall.saturating_sub(long));
      for (at, row) in base.chunks_mut(wide.max(1)).skip(top).take(tall).enumerate() {
        if let Some(cell) = row.get_mut(self.across.saturating_sub(1)) {
          *cell = Cell { glyph: if (from..from + long).contains(&at) { BAR } else { SPACE }, style: Style { marks: ASIDE, ..style }, on, wide: 1 };
        }
      }
    }
    for (x, y, lines) in floats {
      let across = lines.iter().map(|line| span(line)).max().unwrap_or(0);
      let (x, y) = (x.min(wide.saturating_sub(across)), y.min(high.saturating_sub(lines.len())));
      for (line, row) in lines.iter().zip(base.chunks_mut(wide.max(1)).skip(y)) {
        let mut over = arena.list();
        grid(&mut over, line, across);
        for (cell, place) in over.into_iter().zip(row.iter_mut().skip(x)).filter(|(cell, _)| *cell != blank(Style::default())) {
          *place = cell;
        }
      }
    }
    self.base = base;
    self.meet();
    Ok(self.again())
  }

  /// The text for what the pointer changed alone. No widget of the window runs for it.
  pub(crate) fn again(&mut self) -> &str {
    let (mark, over, accent) = (self.look("mark"), self.look("over"), self.look("accent").ink);
    let mut new = mem::take(&mut self.new);
    new.clone_from(&self.base);
    if !still(&self.over) {
      for cell in new.iter_mut().filter(|cell| self.named(cell.on) == self.over) {
        cell.style = if cell.glyph == BAR { Style { ink: accent, ..cell.style } } else { cell.style.with(over) };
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
    self.changes(&new, self.wide);
    self.new = mem::replace(&mut self.old, new);
    &self.out
  }

  fn changes(&mut self, new: &[Cell], wide: usize) {
    let to = &mut self.out;
    to.clear();
    to.push_str("\x1b[?2026h\x1b[?25l");
    let (mut pen, mut caret) = (None, None);
    let mut olds = self.old.chunks(wide.max(1));
    for (y, row) in new.chunks(wide.max(1)).enumerate() {
      let old = olds.next();
      let mut next = usize::MAX;
      for (x, cell) in row.iter().enumerate() {
        if cell.style.marks & CARET != 0 && cell.glyph != HALF {
          caret = Some((x, y));
        }
        let same = old.and_then(|old| old.get(x)).is_some_and(|was| was.glyph == cell.glyph && was.style == cell.style);
        if same || cell.glyph == HALF {
          continue;
        }
        if next != x {
          let _all = write!(to, "\x1b[{};{}H", y + 1, x + 1);
        }
        if pen != Some(cell.style) {
          cell.style.codes(to);
          pen = Some(cell.style);
        }
        next = x + usize::from(cell.wide);
        if cell.glyph >= CLUSTERS {
          next = usize::MAX; // terminals differ on how far such a sign goes
        }
        put(&self.clusters, to, cell.glyph);
      }
    }
    to.push_str("\x1b[0m");
    if let Some((x, y)) = caret {
      let _all = write!(to, "\x1b[{};{}H\x1b[?25h", y + 1, x + 1);
    }
    to.push_str("\x1b[?2026l");
  }
}

fn put(clusters: &[Box<str>], to: &mut String, glyph: u32) {
  match glyph.checked_sub(CLUSTERS) {
    Some(at) => to.push_str(usize::try_from(at).ok().and_then(|at| clusters.get(at)).map_or(" ", |sign| sign)),
    None => to.push(char::from_u32(glyph).unwrap_or(' ')),
  }
}

impl<'a> Frame<'_, 'a> {
  fn push(&mut self, line: &mut Line<'a>, sign: &str, style: Style) {
    let mut signs = sign.chars();
    let Some(first) = signs.next() else { return };
    if sign.ends_with('\n') {
      line.push(Cell { glyph: NEWLINE, style, on: 0, wide: 0 });
    } else if first == '\t' {
      line.extend([blank(style); 2]);
    } else if !first.is_control() && sign.width() > 0 {
      let glyph = if signs.next().is_none() { u32::from(first) } else { self.cluster(sign) };
      line.push(Cell { glyph, style, on: 0, wide: 1 + u8::from(sign.width() > 1) });
    }
  }

  fn cluster(&mut self, sign: &str) -> u32 {
    let clusters = &mut self.painter.clusters;
    let at = clusters.iter().position(|one| **one == *sign).unwrap_or_else(|| {
      clusters.push(sign.into());
      clusters.len() - 1
    });
    CLUSTERS + u32::try_from(at).unwrap_or(0)
  }

  fn cells(&mut self, pieces: Tree<'a>) -> Line<'a> {
    let mut line = self.arena.list();
    for piece in pieces.list() {
      let from = line.len();
      self.signs(&mut line, piece.at(0).text(), piece.at(1).text());
      if let Tree::Text(name) = piece.at(2) {
        let on = self.painter.name(name);
        line.iter_mut().skip(from).for_each(|cell| cell.on = on);
      }
    }
    line
  }

  fn signs(&mut self, line: &mut Line<'a>, text: &str, look: &str) {
    let style = self.painter.look(look);
    line.reserve(text.len());
    for sign in text.graphemes(true) {
      self.push(line, sign, style);
    }
  }

  fn said(&mut self, text: &str, look: &str) -> Line<'a> {
    let mut line = self.arena.list();
    self.signs(&mut line, text, look);
    line
  }

  /// The rows of a widget. A widget that takes the rest gives exactly `high` rows when that is known.
  fn block(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let (tag, opts) = (node.at(0).text(), node.at(1));
    let left = opts.get("left").size().min(wide / 2);
    let inner = (wide - left).saturating_sub(opts.get("inset").size()).max(1);
    if tag == "f" && high.is_some() {
      self.painter.across = wide;
    }
    let mut lines = match tag {
      "t" => self.text(node, opts, inner),
      "c" => self.column(node.at(2).list(), inner, high),
      "r" => self.row(node.at(2).list(), inner, high),
      "b" => self.framed(node, opts, inner),
      "m" => self.middle(node, inner, high),
      "f" => self.feed(node, inner, high),
      "e" => self.edit(node, opts, inner),
      "o" => {
        let lines = self.block(node.at(2), opts.get("w").size().clamp(1, inner), None);
        self.floats.push((opts.get("x").size(), opts.get("y").size(), lines));
        self.arena.list()
      }
      other => {
        let line = self.said(self.arena.text(format_args!("no widget has the kind {other:?}")), "bad");
        self.arena.all([line])
      }
    };
    let most = opts.get("most").size();
    if most > 0 && tag != "e" {
      lines = self.fit(lines, most, opts.get("tail").yes());
    }
    let (fill, name) = (self.painter.look(opts.get("fill").text()), opts.get("on").text());
    let on = if name.is_empty() { 0 } else { self.painter.name(name) };
    for line in &mut lines {
      if left > 0 {
        *line = self.arena.all(chain(repeat_n(blank(Style::default()), left), mem::replace(line, self.arena.list())));
      }
      if fill != Style::default() {
        pad(line, wide);
        for cell in &mut *line {
          cell.style = fill.with(cell.style);
        }
      }
      if on > 0 {
        line.iter_mut().filter(|cell| cell.on == 0).for_each(|cell| cell.on = on);
      }
    }
    lines
  }

  /// At most so many rows, of which one says how many are hidden.
  fn fit(&mut self, mut lines: List<'a, Line<'a>>, most: usize, tail: bool) -> List<'a, Line<'a>> {
    let hidden = lines.len().saturating_sub(most.max(1)) + 1;
    if hidden == 1 {
      return lines;
    }
    let beside = if tail { lines.last() } else { lines.first() };
    let inset = beside.map_or(0, |line| line.iter().take_while(|cell| cell.glyph == SPACE).count());
    let told = self.said(self.arena.text(format_args!("{:inset$}… {hidden} more rows", "")), "faint");
    if tail {
      lines = self.arena.all(chain([told], lines.into_iter().skip(hidden)));
    } else {
      lines.truncate(lines.len() - hidden);
      lines.push(told);
    }
    lines
  }

  fn text(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> List<'a, Line<'a>> {
    let (lead, right, body) = (self.cells(opts.get("lead")), self.cells(opts.get("right")), self.cells(node.at(2)));
    let rest = self.cells(opts.get("rest")).first().copied();
    let indent = span(&lead);
    let measure = match opts.get("measure").size() {
      0 => wide,
      some => some.min(wide),
    };
    let inner = measure.saturating_sub(indent).max(2);
    let right = clip(&right, wide / 2);
    let first = if right.is_empty() { inner } else { inner.min(wide.saturating_sub(indent + span(right) + 1)).max(2) };
    // each part with the mark that says how it goes on in the next one
    let (mut parts, mut more) = (self.arena.list(), None);
    if opts.get("cut").yes() {
      let line = body.split(|cell| cell.glyph == NEWLINE).next().unwrap_or_default();
      if span(line) > first {
        let short = clip(line, first - 1);
        more = Some(short.last().map_or_else(Style::default, |cell| cell.style));
        parts.push((short, 0));
      } else {
        parts.push((line, 0));
      }
    } else {
      let found = breaks(self.arena, &body, (first, inner), (opts.get("char").yes(), false));
      parts.extend(found.iter().enumerate().map(|(at, part)| {
        let gap = found.get(at + 1).map(|next| body.get(part.end..next.start).unwrap_or_default());
        let joins = gap.map_or(0, |gap| if gap.is_empty() { ON } else if gap.iter().all(|cell| cell.glyph == SPACE) { SPACED } else { 0 });
        (body.get(part.clone()).unwrap_or_default(), joins)
      }));
    }
    let mut rows = self.arena.list();
    for (at, (part, joins)) in parts.into_iter().enumerate() {
      let mut row = self.arena.list();
      if at == 0 { row.extend_from_slice(&lead) } else { row.extend(repeat_n(blank(Style::default()), indent)) }
      row.extend_from_slice(part);
      if !part.is_empty() && let Some(last) = row.last_mut() {
        last.style.marks |= joins;
      }
      if let Some(style) = more {
        self.push(&mut row, "…", style);
      }
      if at == 0 && (rest.is_some() || !right.is_empty()) {
        let gap = wide.saturating_sub(span(&row) + span(right));
        row.extend(repeat_n(rest.unwrap_or_else(|| blank(Style::default())), gap));
        row.extend_from_slice(right);
      }
      rows.push(row);
    }
    rows
  }

  /// One widget under the other. When all do not fit, the tallest one gives rows first, and never the one with the caret.
  fn column(&mut self, nodes: &'a [Tree<'a>], wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let grows = |node: &Tree<'a>| high.is_some() && matches!(node.at(0).text(), "f" | "m");
    let mut made = self.arena.list();
    for node in nodes {
      made.push(if grows(node) { self.arena.list() } else { self.block(*node, wide, None) });
    }
    let Some(high) = high else { return self.arena.all(made.into_iter().flatten()) };
    // a widget that is lifted stands over the rows before it, so it moves none of them
    let mut lifted = self.arena.list();
    for (at, (_, lines)) in nodes.iter().zip(&mut made).enumerate().filter(|(_, (node, _))| node.at(1).get("lift").yes()) {
      lifted.push((at, mem::replace(lines, self.arena.list())));
    }
    let least = if nodes.iter().any(grows) { LEAST } else { 0 };
    let total = |made: &[List<'a, Line<'a>>]| made.iter().map(Vec::len).sum::<usize>();
    while total(&made) + least > high {
      let over = total(&made) + least - high;
      let free = made.iter_mut().filter(|lines| lines.len() > 1 && !lines.iter().flatten().any(|cell| cell.style.marks & CARET != 0));
      let Some(tallest) = free.max_by_key(|lines| lines.len()) else { break };
      let lines = mem::replace(tallest, self.arena.list());
      let most = lines.len().saturating_sub(over).max(1);
      *tallest = self.fit(lines, most, false);
    }
    let mut rest = high.saturating_sub(total(&made));
    for (node, lines) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *lines = self.block(*node, wide, Some(mem::take(&mut rest)));
    }
    let above = |at: usize| made.iter().take(at).map(Vec::len).sum::<usize>();
    if let Some(at) = nodes.iter().position(|node| node.at(0).text() == "f") {
      self.top = above(at);
    }
    for (at, lines) in lifted.into_iter().filter(|(_, lines)| !lines.is_empty()) {
      self.floats.push((0, above(at).saturating_sub(lines.len()), lines));
    }
    self.arena.all(made.into_iter().flatten())
  }

  /// Widgets side by side. When those with a width of their own do not fit, the widest gives first, so the rows of a table stay in line.
  fn row(&mut self, nodes: &'a [Tree<'a>], wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let grows = |node: &Tree<'a>| node.at(1).get("grow").yes();
    let mut widths = self.arena.all(nodes.iter().map(|node| if node.at(0).text() == "o" { 0 } else { node.at(1).get("w").size() }));
    while widths.iter().sum::<usize>() > wide.max(4 * nodes.len()) {
      let Some(widest) = widths.iter_mut().max() else { break };
      *widest -= 1;
    }
    let mut rest = wide;
    let mut made: List<'a, (usize, List<'a, Line<'a>>)> = self.arena.list();
    for (node, fixed) in nodes.iter().zip(widths) {
      if grows(node) {
        made.push((0, self.arena.list()));
        continue;
      }
      let mut lines = self.block(*node, if fixed > 0 { fixed.min(rest) } else { rest }.max(1), high);
      if fixed > 0 {
        // the next row of a cell is no next row of its line
        lines.iter_mut().flatten().for_each(|cell| cell.style.marks &= !(ON | SPACED));
      }
      let used = if fixed > 0 { fixed } else { lines.iter().map(|line| span(line)).max().unwrap_or(0) }.min(rest);
      rest -= used;
      made.push((used, lines));
    }
    let many = nodes.iter().filter(|node| grows(node)).count().max(1);
    for (node, part) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *part = (rest / many, self.block(*node, (rest / many).max(1), high));
    }
    let high = made.iter().map(|(_, lines)| lines.len()).max().unwrap_or(0);
    self.arena.all((0..high).map(|at| {
      let mut line = self.arena.list();
      for (used, lines) in &made {
        let part = lines.get(at).map_or(&[][..], |part| clip(part, *used));
        line.extend_from_slice(part);
        line.extend(repeat_n(blank(Style::default()), used.saturating_sub(span(part))));
      }
      line
    }))
  }

  fn framed(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> List<'a, Line<'a>> {
    let (before, after) = (self.cells(opts.get("before")), self.cells(opts.get("after")));
    let inner = wide.saturating_sub(span(&before) + span(&after)).max(2);
    let mut lines = self.block(node.at(2), inner, None);
    for line in &mut lines {
      if !after.is_empty() {
        pad(line, inner);
      }
      *line = self.arena.all(chain(before.iter().copied(), mem::replace(line, self.arena.list())));
      line.extend_from_slice(&after);
    }
    lines
  }

  fn middle(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let mut lines = self.block(node.at(2), wide, None);
    let left = wide.saturating_sub(lines.iter().map(|line| span(line)).max().unwrap_or(0)) / 2;
    for line in &mut lines {
      *line = self.arena.all(chain(repeat_n(blank(Style::default()), left), mem::replace(line, self.arena.list())));
    }
    if let Some(high) = high {
      lines.truncate(high);
      let top = (high - lines.len()) / 2;
      lines = self.arena.all(chain(repeat_n(self.arena.list(), top), lines));
      lines.resize(high, self.arena.list());
    }
    lines
  }

  /// The end of a list of named widgets, without the rows that `skip` hides. One more screen above is laid out too, so the next scroll knows it.
  fn feed(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let opts = node.at(1);
    let (skip, high) = (opts.get("skip").size(), high.unwrap_or(usize::MAX / 4));
    let (mut parts, mut tall) = (self.arena.list(), 0);
    for item in node.at(2).list().iter().rev() {
      let (key, lines) = (item.at(0).text(), self.block(item.at(1), wide, None));
      self.laid.push((key, lines.len()));
      let shown = tall < high + skip;
      tall += lines.len();
      if shown {
        parts.push((self.painter.item(key), lines));
      } else if tall > 2 * high + skip {
        break;
      }
    }
    let (mut ids, mut lines) = (self.arena.list(), self.arena.list());
    for (item, part) in parts.into_iter().rev() {
      ids.extend((0..part.len()).map(|at| (item, at)));
      lines.extend(part);
    }
    self.skip = skip.min(lines.len().saturating_sub(high));
    // An item that grew or shrank keeps its first row where a person pressed it.
    if let Some(held) = self.painter.items.get(opts.get("hold").text())
      && let Some(y) = self.painter.before.iter().position(|(item, _)| item == held)
      && let Some(at) = ids.iter().position(|id| Some(id) == self.painter.before.get(y))
    {
      self.skip = (lines.len() + y).saturating_sub(high + at).min(lines.len().saturating_sub(high));
    }
    lines.truncate(lines.len() - self.skip);
    if high < usize::MAX / 4 {
      let over = lines.len().saturating_sub(high);
      // what does not fill the screen stands at its top, so a new row moves none that is there
      lines = self.arena.all(lines.into_iter().skip(over));
      lines.resize(high, self.arena.list());
      self.ids = self.arena.all(ids.into_iter().skip(over).take(high));
      self.ids.truncate(high);
      self.ids.resize(high, (0, 0));
    }
    self.bar = opts.get("bar").list();
    let sought = self.arena.all(opts.get("seek").text().chars().flat_map(char::to_lowercase));
    if !sought.is_empty() {
      let found = self.painter.look("found");
      for line in &mut lines {
        light(self.arena, line, &sought, found);
      }
    }
    lines
  }

  fn edit(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> List<'a, Line<'a>> {
    let (value, caret) = (node.at(2).text(), node.at(3).size());
    let lead = self.cells(opts.get("lead"));
    let inner = wide.saturating_sub(span(&lead)).max(2);
    let (mut cells, mut places, mut at) = (self.arena.list(), self.arena.list(), 0);
    let mark = Cell { style: Style { marks: CARET, ..Style::default() }, ..blank(Style::default()) };
    for sign in value.graphemes(true) {
      let many = sign.chars().count();
      let here = (at..at + many).contains(&caret);
      if here && sign.ends_with('\n') {
        cells.push(mark);
      }
      let new = cells.len();
      self.push(&mut cells, sign, Style::default());
      if here && let Some(cell) = cells.get_mut(new) {
        cell.style.marks |= CARET;
      }
      places.resize(cells.len(), at);
      at += many;
    }
    if caret >= at {
      cells.push(mark);
      places.push(at);
    }
    if value.is_empty() {
      self.signs(&mut cells, opts.get("hint").text(), "faint");
    }
    let rows = breaks(self.arena, &cells, (inner, inner), (false, true));
    self.rows = self.arena.all(rows.iter().map(|row| places.get(row.start).copied().unwrap_or(at))).leak();
    let most = opts.get("most").size().max(1);
    let stands = rows.iter().position(|row| cells.get(row.clone()).is_some_and(|row| row.iter().any(|cell| cell.style.marks & CARET != 0))).unwrap_or(0);
    let top = (stands + 1).saturating_sub(most);
    let mut lines = self.arena.all(rows.iter().enumerate().skip(top).take(most).map(|(at, row)| {
      let mut line = if at == 0 { lead.clone() } else { self.arena.all(repeat_n(blank(Style::default()), span(&lead))) };
      line.extend(cells.get(row.clone()).unwrap_or_default().iter().filter(|cell| cell.glyph != NEWLINE).copied());
      line
    }));
    let picked = if let from @ Tree::Number(_) = opts.get("from") { from.size().min(caret)..from.size().max(caret) } else { 0..0 };
    let mark = self.painter.look("mark");
    // a press sets the caret where it falls, and past the end of a row at that end
    for (line, row) in lines.iter_mut().zip(rows.iter().skip(top)) {
      let (lead, end) = (span(&lead), places.get(row.end).copied().unwrap_or(at));
      pad(line, wide);
      for (x, cell) in line.iter_mut().enumerate() {
        let here = (row.start + x.saturating_sub(lead)).min(row.end);
        let to = if here < row.end { places.get(here).copied().unwrap_or(end) } else { end };
        cell.on = self.painter.name(self.arena.text(format_args!("caret {to}")));
        if x >= lead && here < row.end && picked.contains(&to) {
          cell.style = cell.style.with(mark);
        }
      }
    }
    self.beyond(&mut lines, (top, rows.len().saturating_sub(top + most)), wide);
    lines
  }

  /// Say at the ends of a text how many of its rows stand above and below what is seen.
  fn beyond(&mut self, lines: &mut [Line<'a>], (above, below): (usize, usize), wide: usize) {
    for (hidden, sign, line) in [(above, "↑", 0), (below, "↓", lines.len().saturating_sub(1))] {
      if hidden > 0 && let Some(line) = lines.get_mut(line) {
        let told = self.said(self.arena.text(format_args!(" {sign} {hidden}")), "dim");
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
  use bumpalo::Bump;
  use serde_json::{Value, json};

  fn framed(painter: &mut Painter, tree: &Value, wide: usize, high: usize) -> String {
    let bump = Bump::new();
    let arena = Arena::of(&bump);
    painter.frame(Tree::of(&tree.to_string(), arena).unwrap(), (wide, high), arena).unwrap().to_owned()
  }

  fn drawn(tree: &Value, wide: usize, high: usize) -> (Painter, Vec<String>) {
    let mut painter = Painter::default();
    framed(&mut painter, tree, wide, high);
    let rows = painter.stands().map(|row| {
      let signs: String = row.iter().filter(|cell| cell.glyph != HALF).map(|cell| cell.glyph.checked_sub(CLUSTERS).map_or_else(|| char::from_u32(cell.glyph).unwrap().to_string(), |at| painter.clusters[at as usize].to_string())).collect();
      signs.trim_end().to_owned()
    }).collect();
    (painter, rows)
  }

  #[test]
  fn a_wide_sign_takes_two_columns_and_never_half_a_place() {
    let (_, rows) = drawn(&json!(["t", {}, [["日本語 ok 👩‍💻!", ""]]]), 5, 4);
    assert_eq!(rows, ["日本", "語 ok", "👩‍💻!", ""]);
  }

  #[test]
  fn rows_that_do_not_fit_are_counted_and_the_caret_stays() {
    let ten = json!(["t", {}, [["1\n2\n3\n4\n5\n6\n7\n8\n9\n10", ""]]]);
    let (_, rows) = drawn(&json!(["c", {}, [["f", {}, [["a", ["t", {}, [["said", ""]]]]]], ten, ["e", {"most": 3}, "me", 2]]]), 20, 8);
    assert_eq!(rows, ["said", "", "", "1", "2", "3", "… 7 more rows", "me"]);
  }

  #[test]
  fn a_feed_shows_its_end_and_tells_how_tall_each_item_is() {
    let items: Vec<Value> = (0..50).map(|n| json!([format!("i{n}"), ["t", {}, [[format!("{n}\n-"), ""]]]])).collect();
    let (mut painter, rows) = drawn(&json!(["f", {"skip": 1}, items]), 9, 4);
    assert_eq!(rows, ["-", "48", "-", "49"]);
    let news: Value = serde_json::from_slice(painter.news().unwrap()).unwrap();
    assert_eq!((&news[1]["i46"], news[1].get("i10")), (&json!(2), None));
    assert_eq!(painter.news(), None);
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
