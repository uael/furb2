//! draw: a tree of widgets becomes rows of cells, and what changed of them becomes the bytes for a terminal.
//! Only this knows how wide a text is, and `fit` and `feed` alone hide rows. `fit` says how many.
use crate::{arena::{Arena, List}, tree::Tree};
use serde::{Serialize, Serializer};
use std::{collections::HashMap, fmt::Write as _, iter::{agent, repeat_n}, mem, ops::Range};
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
const MARKS: [(&str, u16, u8); 6] = [("bold", BOLD, 1), ("dimmed", DIM, 2), ("italic", ITALIC, 3), ("under", UNDER, 4), ("strike", STRIKE, 9), ("reverse", REVERSE, 7)];
const NEWLINE: u32 = 10;
const SPACE: u32 = 32;
/// The sign of a line that goes across.
const RULE: u32 = 0x2500;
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
  /// The names that a click can have, one after the other, and where each one ends.
  names: String,
  ends: Vec<usize>,
  /// What the last frame says of itself, and what of that was told.
  news: Vec<u8>,
  told: Vec<u8>,
  /// The cells that stand on the terminal, row by row, and those that come.
  old: Vec<Cell>,
  new: Vec<Cell>,
  wide: usize,
  out: String,
  /// Where a drag of the mouse began and where it is, each as a row and a column.
  marked: Option<[(usize, usize); 2]>,
}

/// One frame while it is laid out. Its rows stand in the arena of the step.
struct Frame<'p, 'a> {
  painter: &'p mut Painter,
  arena: Arena<'a>,
  laid: List<'a, (&'a str, usize)>,
  skip: usize,
  rows: &'a [usize],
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

impl Painter {
  pub(crate) fn dress(&mut self, theme: Tree<'_>) {
    self.theme = theme.table().iter().map(|(name, said)| ((*name).to_owned(), said.text().split(' ').fold(Style::default(), |all, one| all.with(Style::word(one))))).collect();
  }

  /// Forget what stands on the terminal, so the next frame writes each cell.
  pub(crate) fn forget(&mut self) {
    self.old.clear();
  }

  /// The rows that stand on the terminal.
  fn stands(&self) -> impl Iterator<Item = &[Cell]> {
    self.old.chunks(self.wide.max(1))
  }

  /// The name that a click at this place has.
  pub(crate) fn at(&self, x: usize, y: usize) -> &str {
    let on = self.stands().nth(y).and_then(|line| line.get(x)).map_or(0, |cell| usize::from(cell.on));
    let Some(end) = on.checked_sub(1).and_then(|on| self.ends.get(on)) else { return "" };
    let start = on.checked_sub(2).and_then(|on| self.ends.get(on)).copied().unwrap_or(0);
    self.names.get(start..*end).unwrap_or_default()
  }

  /// Mark what a drag went over, from (row, column) to (row, column), or nothing.
  pub(crate) fn mark(&mut self, marked: Option<[(usize, usize); 2]>) {
    self.marked = marked;
  }

  /// The columns of a row that are marked.
  fn marks(&self, y: usize) -> Range<usize> {
    let Some([one, two]) = self.marked else { return 0..0 };
    let (from, to) = (one.min(two), one.max(two));
    if y < from.0 || y > to.0 {
      return 0..0;
    }
    (if y == from.0 { from.1 } else { 0 })..(if y == to.0 { to.1 + 1 } else { usize::MAX })
  }

  /// The text that is marked, without the bar beside a message and the frame around the input.
  pub(crate) fn picked(&self) -> String {
    let rows = self.stands().enumerate().filter(|(y, _)| !self.marks(*y).is_empty()).map(|(y, line)| {
      let marks = self.marks(y);
      let mut text = String::new();
      for cell in line.iter().take(marks.end).skip(marks.start).filter(|cell| cell.glyph != HALF) {
        put(&self.clusters, &mut text, cell.glyph);
      }
      text.trim_start_matches(['▎', '│']).trim_end_matches([' ', '│']).to_owned()
    });
    let rows: Vec<String> = rows.collect();
    let inset = rows.iter().filter(|row| !row.trim().is_empty()).map(|row| row.len() - row.trim_start().len()).min().unwrap_or(0);
    rows.iter().map(|row| row.get(inset..).unwrap_or_default()).collect::<Vec<_>>().join("\n")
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
    self.names.clear();
    self.ends.clear();
    let mut frame = Frame { painter: self, arena, laid: arena.list(), skip: 0, rows: &[] };
    let lines = frame.block(tree, wide, Some(high));
    let Frame { laid, skip, rows, .. } = frame;
    self.news.clear();
    serde_json::to_writer(&mut self.news, &("laid", Laid(&laid), skip, rows))?;
    let mark = self.look("mark");
    let mut new = mem::take(&mut self.new);
    new.clear();
    for y in 0..high {
      let start = new.len();
      for cell in clip(lines.get(y).map_or(&[], Vec::as_slice), wide) {
        new.push(*cell);
        if cell.wide > 1 {
          new.push(Cell { glyph: HALF, ..*cell });
        }
      }
      new.resize(start + wide, blank(Style::default()));
      let marks = self.marks(y);
      for cell in new.iter_mut().skip(start).take(marks.end).skip(marks.start) {
        cell.style = cell.style.with(mark);
      }
    }
    if self.wide != wide {
      self.forget();
    }
    self.changes(&new, wide);
    self.wide = wide;
    self.new = mem::replace(&mut self.old, new);
    Ok(&self.out)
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
      self.signs(&mut line, piece.at(0).text(), piece.at(1).text());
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
    let inner = wide - left;
    let mut lines = match tag {
      "t" => self.text(node, opts, inner),
      "c" => self.column(node.at(2).list(), inner, high),
      "r" => self.row(node.at(2).list(), inner),
      "b" => self.framed(node, opts, inner),
      "m" => self.middle(node, inner, high),
      "f" => self.feed(node, inner, high),
      "e" => self.edit(node, opts, inner),
      "g" => self.grid(node, opts, inner),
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
    if !name.is_empty() {
      self.painter.names.push_str(name);
      self.painter.ends.push(self.painter.names.len());
    }
    for line in &mut lines {
      if left > 0 {
        *line = self.arena.all(agent(repeat_n(blank(Style::default()), left), mem::replace(line, self.arena.list())));
      }
      if fill != Style::default() {
        pad(line, wide);
        for cell in &mut *line {
          cell.style = fill.with(cell.style);
        }
      }
      if !name.is_empty() {
        let on = u16::try_from(self.painter.ends.len()).unwrap_or(0);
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
      lines = self.arena.all(agent([told], lines.into_iter().skip(hidden)));
    } else {
      lines.truncate(lines.len() - hidden);
      lines.push(told);
    }
    lines
  }

  fn text(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> List<'a, Line<'a>> {
    let (lead, right, body) = (self.cells(opts.get("lead")), self.cells(opts.get("right")), self.cells(node.at(2)));
    let indent = span(&lead);
    let inner = wide.saturating_sub(indent).max(2);
    let right = clip(&right, wide / 2);
    let first = if right.is_empty() { inner } else { inner.saturating_sub(span(right) + 1).max(2) };
    let (mut parts, mut more) = (self.arena.list(), None);
    if opts.get("cut").yes() {
      let line = body.split(|cell| cell.glyph == NEWLINE).next().unwrap_or_default();
      if span(line) > first {
        let short = clip(line, first - 1);
        more = Some(short.last().map_or_else(Style::default, |cell| cell.style));
        parts.push(short);
      } else {
        parts.push(line);
      }
    } else {
      parts.extend(breaks(self.arena, &body, (first, inner), (opts.get("char").yes(), false)).into_iter().map(|part| body.get(part).unwrap_or_default()));
    }
    let mut rows = self.arena.list();
    for (at, part) in parts.into_iter().enumerate() {
      let mut row = self.arena.list();
      if at == 0 { row.extend_from_slice(&lead) } else { row.extend(repeat_n(blank(Style::default()), indent)) }
      row.extend_from_slice(part);
      if let Some(style) = more {
        self.push(&mut row, "…", style);
      }
      if at == 0 && !right.is_empty() {
        pad(&mut row, wide.saturating_sub(span(right)));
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
    self.arena.all(made.into_iter().flatten())
  }

  fn row(&mut self, nodes: &'a [Tree<'a>], wide: usize) -> List<'a, Line<'a>> {
    let grows = |node: &Tree<'a>| node.at(1).get("grow").yes();
    let mut rest = wide;
    let mut made: List<'a, (usize, List<'a, Line<'a>>)> = self.arena.list();
    for node in nodes {
      if grows(node) {
        made.push((0, self.arena.list()));
        continue;
      }
      let fixed = node.at(1).get("w").size();
      let lines = self.block(*node, if fixed > 0 { fixed.min(rest) } else { rest }.max(1), None);
      let used = if fixed > 0 { fixed } else { lines.iter().map(|line| span(line)).max().unwrap_or(0) }.min(rest);
      rest -= used;
      made.push((used, lines));
    }
    let many = nodes.iter().filter(|node| grows(node)).count().max(1);
    for (node, part) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *part = (rest / many, self.block(*node, (rest / many).max(1), None));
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
    let (edge, look) = (opts.get("edge").text(), opts.get("style").text());
    let beside = |arena: Arena<'a>| arena.all(repeat_n(blank(Style::default()), opts.get("pad").size()));
    let (before, after) = match edge {
      "bar" => (self.said("▎ ", look), self.arena.list()),
      "none" => (beside(self.arena), beside(self.arena)),
      _ => (self.said("│ ", look), self.said(" │", look)),
    };
    let inner = wide.saturating_sub(span(&before) + span(&after)).max(2);
    let mut lines = self.block(node.at(2), inner, None);
    for line in &mut lines {
      if !after.is_empty() {
        pad(line, inner);
      }
      *line = self.arena.all(agent(before.iter().copied(), mem::replace(line, self.arena.list())));
      line.extend_from_slice(&after);
    }
    if !matches!(edge, "bar" | "none") {
      let (top, end) = (self.rule(opts, "title", wide), self.rule(opts, "foot", wide));
      lines.insert(0, top);
      lines.push(end);
    }
    lines
  }

  fn rule(&mut self, opts: Tree<'a>, name: &str, wide: usize) -> Line<'a> {
    let (look, [start, end]) = (opts.get("style").text(), if name == "title" { ["╭─", "╮"] } else { ["╰─", "╯"] });
    let mut line = self.said(start, look);
    let said = self.cells(opts.get(name));
    line.extend_from_slice(clip(&said, wide.saturating_sub(4)));
    let more = wide.saturating_sub(span(&line) + 1);
    line.extend(repeat_n(Cell { glyph: RULE, ..blank(self.painter.look(look)) }, more));
    self.signs(&mut line, end, look);
    line
  }

  fn middle(&mut self, node: Tree<'a>, wide: usize, high: Option<usize>) -> List<'a, Line<'a>> {
    let mut lines = self.block(node.at(2), wide, None);
    for line in &mut lines {
      let left = wide.saturating_sub(span(line)) / 2;
      *line = self.arena.all(agent(repeat_n(blank(Style::default()), left), mem::replace(line, self.arena.list())));
    }
    if let Some(high) = high {
      lines.truncate(high);
      let top = (high - lines.len()) / 2;
      lines = self.arena.all(agent(repeat_n(self.arena.list(), top), lines));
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
      let lines = self.block(item.at(1), wide, None);
      self.laid.push((item.at(0).text(), lines.len()));
      let shown = tall < high + skip;
      tall += lines.len();
      if shown {
        parts.push(lines);
      } else if tall > 2 * high + skip {
        break;
      }
    }
    let mut lines = self.arena.all(parts.into_iter().rev().flatten());
    self.skip = skip.min(lines.len().saturating_sub(high));
    lines.truncate(lines.len() - self.skip);
    if high < usize::MAX / 4 {
      let (above, over) = (high.saturating_sub(lines.len()), lines.len().saturating_sub(high));
      lines = self.arena.all(agent(repeat_n(self.arena.list(), above), lines.into_iter().skip(over)));
    }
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
    let below = rows.len().saturating_sub(top + most);
    for (hidden, sign, line) in [(top, "↑", 0), (below, "↓", lines.len().saturating_sub(1))] {
      if hidden > 0 && let Some(line) = lines.get_mut(line) {
        let told = self.said(self.arena.text(format_args!(" {sign} {hidden}")), "dim");
        let room = wide.saturating_sub(span(&told));
        line.truncate(clip(line, room).len());
        pad(line, room);
        line.extend_from_slice(&told);
      }
    }
    lines
  }

  fn grid(&mut self, node: Tree<'a>, opts: Tree<'a>, wide: usize) -> List<'a, Line<'a>> {
    let mut rows = self.arena.list();
    for row in node.at(2).list() {
      let mut cells = self.arena.list();
      for cell in row.list() {
        cells.push(self.cells(*cell));
      }
      rows.push(cells);
    }
    let many = rows.iter().map(Vec::len).max().unwrap_or(0);
    let mut widths = self.arena.all((0..many).map(|at| rows.iter().filter_map(|row| row.get(at)).map(|cell| span(cell)).max().unwrap_or(0).max(1)));
    while widths.iter().sum::<usize>() + 2 * many > wide.max(4 * many) {
      let Some(widest) = widths.iter_mut().max() else { break };
      *widest -= 1;
    }
    let head = self.painter.look(opts.get("head").text());
    let mut lines = self.arena.list();
    for (at, row) in rows.iter().enumerate() {
      let cells = self.arena.all(row.iter().zip(&widths).map(|(cell, wide)| breaks(self.arena, cell, (*wide, *wide), (false, false))));
      for part in 0..cells.iter().map(Vec::len).max().unwrap_or(0) {
        let mut line = self.arena.list();
        for ((cell, parts), wide) in row.iter().zip(&cells).zip(&widths) {
          let said = parts.get(part).and_then(|part| cell.get(part.clone())).unwrap_or_default();
          line.extend_from_slice(said);
          line.extend(repeat_n(blank(Style::default()), (*wide + 2).saturating_sub(span(said))));
        }
        if at == 0 {
          for cell in &mut line {
            cell.style = head.with(cell.style);
          }
        }
        lines.push(line);
      }
      if at == 0 {
        let rule = Cell { glyph: RULE, ..blank(self.painter.look("line")) };
        lines.push(self.arena.all(repeat_n(rule, widths.iter().sum::<usize>() + 2 * many.saturating_sub(1))));
      }
    }
    lines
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
    assert_eq!(rows, ["", "", "said", "1", "2", "3", "… 7 more rows", "me"]);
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
