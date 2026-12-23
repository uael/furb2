//! draw: a tree of widgets becomes rows of cells, and what changed of them becomes the bytes for a terminal.
//! Only this knows how wide a text is, and `fit` and `feed` alone hide rows. `fit` says how many.
use serde_json::{Value, json};
use std::{collections::HashMap, fmt::Write as _, iter::repeat_n, mem, ops::Range};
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

type Line = Vec<Cell>;

#[derive(Default)]
pub(crate) struct Painter {
  theme: HashMap<String, Style>,
  clusters: Vec<Box<str>>,
  names: Vec<String>,
  laid: Vec<(String, usize)>,
  skip: usize,
  rows: Vec<usize>,
  told: Value,
  old: Vec<Line>,
  /// Where a drag of the mouse began and where it is, each as a row and a column.
  marked: Option<[(usize, usize); 2]>,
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

fn pad(line: &mut Line, wide: usize) {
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
fn breaks(cells: &[Cell], first: usize, rest: usize, (any, keep): (bool, bool)) -> Vec<Range<usize>> {
  let (mut found, mut room) = (Vec::new(), first.max(2));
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
fn light(line: &mut Line, sought: &str, style: Style) {
  let signs: Vec<char> = line.iter().map(|cell| char::from_u32(cell.glyph).and_then(|sign| sign.to_lowercase().next()).unwrap_or(' ')).collect();
  let sought: Vec<char> = sought.chars().collect();
  let places: Vec<usize> = signs.windows(sought.len()).enumerate().filter(|(_, part)| *part == sought).map(|(at, _)| at).collect();
  for at in places {
    for cell in line.iter_mut().skip(at).take(sought.len()) {
      cell.style = cell.style.with(style);
    }
  }
}

fn size(opts: &Value, name: &str) -> usize {
  opts.get(name).and_then(Value::as_u64).and_then(|size| usize::try_from(size).ok()).unwrap_or(0)
}

fn yes(opts: &Value, name: &str) -> bool {
  opts.get(name).and_then(Value::as_bool).unwrap_or(false)
}

fn word<'a>(opts: &'a Value, name: &str) -> &'a str {
  opts.get(name).and_then(Value::as_str).unwrap_or_default()
}

fn list(value: Option<&Value>) -> &[Value] {
  value.and_then(Value::as_array).map_or(&[], Vec::as_slice)
}

fn tag(node: &Value) -> &str {
  node.get(0).and_then(Value::as_str).unwrap_or_default()
}

impl Painter {
  pub(crate) fn dress(&mut self, theme: &Value) {
    let words = theme.as_object().into_iter().flatten();
    self.theme = words.map(|(name, said)| (name.clone(), said.as_str().unwrap_or_default().split(' ').fold(Style::default(), |all, one| all.with(Style::word(one))))).collect();
  }

  /// Forget what stands on the terminal, so the next frame writes each cell.
  pub(crate) fn forget(&mut self) {
    self.old.clear();
  }

  /// The name that a click at this place has.
  pub(crate) fn at(&self, x: usize, y: usize) -> &str {
    let on = self.old.get(y).and_then(|line| line.get(x)).map_or(0, |cell| usize::from(cell.on));
    on.checked_sub(1).and_then(|on| self.names.get(on)).map_or("", String::as_str)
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
    let rows = self.old.iter().enumerate().filter(|(y, _)| !self.marks(*y).is_empty()).map(|(y, line)| {
      let marks = self.marks(y);
      let mut text = String::new();
      for cell in line.iter().take(marks.end).skip(marks.start).filter(|cell| cell.glyph != HALF) {
        self.put(&mut text, cell.glyph);
      }
      text.trim_start_matches(['▎', '│']).trim_end_matches([' ', '│']).to_owned()
    });
    let rows: Vec<String> = rows.collect();
    let inset = rows.iter().filter(|row| !row.trim().is_empty()).map(|row| row.len() - row.trim_start().len()).min().unwrap_or(0);
    rows.iter().map(|row| row.get(inset..).unwrap_or_default()).collect::<Vec<_>>().join("\n")
  }

  fn put(&self, to: &mut String, glyph: u32) {
    match glyph.checked_sub(CLUSTERS) {
      Some(at) => to.push_str(usize::try_from(at).ok().and_then(|at| self.clusters.get(at)).map_or(" ", |sign| sign)),
      None => to.push(char::from_u32(glyph).unwrap_or(' ')),
    }
  }

  /// How tall each item of the feed is, how many of its rows are hidden below, and where each row of the input begins, when it changed.
  pub(crate) fn news(&mut self) -> Option<Value> {
    let rows: serde_json::Map<String, Value> = self.laid.drain(..).map(|(key, tall)| (key, json!(tall))).collect();
    let now = json!(["laid", rows, self.skip, self.rows]);
    (now != self.told).then(|| {
      self.told = now.clone();
      now
    })
  }

  fn look(&self, words: &str) -> Style {
    words.split(' ').fold(Style::default(), |all, one| all.with(self.theme.get(one).copied().unwrap_or_else(|| Style::word(one))))
  }

  fn push(&mut self, line: &mut Line, sign: &str, style: Style) {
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
    let at = self.clusters.iter().position(|one| **one == *sign).unwrap_or_else(|| {
      self.clusters.push(sign.into());
      self.clusters.len() - 1
    });
    CLUSTERS + u32::try_from(at).unwrap_or(0)
  }

  fn cells(&mut self, pieces: Option<&Value>) -> Line {
    let mut line = Line::new();
    for piece in list(pieces) {
      let style = self.look(piece.get(1).and_then(Value::as_str).unwrap_or_default());
      for sign in piece.get(0).and_then(Value::as_str).unwrap_or_default().graphemes(true) {
        self.push(&mut line, sign, style);
      }
    }
    line
  }

  fn said(&mut self, text: &str, look: &str) -> Line {
    self.cells(Some(&json!([[text, look]])))
  }

  /// The rows of a widget. A widget that takes the rest gives exactly `high` rows when that is known.
  fn block(&mut self, node: &Value, wide: usize, high: Option<usize>) -> Vec<Line> {
    let nothing = Value::Null;
    let opts = node.get(1).unwrap_or(&nothing);
    let left = size(opts, "left").min(wide / 2);
    let inner = wide - left;
    let mut lines = match tag(node) {
      "t" => self.text(node, opts, inner),
      "c" => self.column(list(node.get(2)), inner, high),
      "r" => self.row(list(node.get(2)), inner),
      "b" => self.framed(node, opts, inner),
      "m" => self.middle(node, inner, high),
      "f" => self.feed(node, inner, high),
      "e" => self.edit(node, opts, inner),
      "g" => self.grid(node, opts, inner),
      other => vec![self.said(&format!("no widget has the kind {other:?}"), "bad")],
    };
    let most = size(opts, "most");
    if most > 0 && tag(node) != "e" {
      lines = self.fit(lines, most, yes(opts, "tail"));
    }
    let (fill, name) = (self.look(word(opts, "fill")), word(opts, "on"));
    if !name.is_empty() {
      self.names.push(name.to_owned());
    }
    for line in &mut lines {
      if left > 0 {
        line.splice(0..0, repeat_n(blank(Style::default()), left));
      }
      if fill != Style::default() {
        pad(line, wide);
        for cell in &mut *line {
          cell.style = fill.with(cell.style);
        }
      }
      if !name.is_empty() {
        let on = u16::try_from(self.names.len()).unwrap_or(0);
        line.iter_mut().filter(|cell| cell.on == 0).for_each(|cell| cell.on = on);
      }
    }
    lines
  }

  /// At most so many rows, of which one says how many are hidden.
  fn fit(&mut self, mut lines: Vec<Line>, most: usize, tail: bool) -> Vec<Line> {
    let hidden = lines.len().saturating_sub(most.max(1)) + 1;
    if hidden == 1 {
      return lines;
    }
    let beside = if tail { lines.last() } else { lines.first() };
    let inset = beside.map_or(0, |line| line.iter().take_while(|cell| cell.glyph == SPACE).count());
    let told = self.said(&format!("{}… {hidden} more rows", " ".repeat(inset)), "faint");
    if tail {
      lines.drain(..hidden);
      lines.insert(0, told);
    } else {
      lines.truncate(lines.len() - hidden);
      lines.push(told);
    }
    lines
  }

  fn text(&mut self, node: &Value, opts: &Value, wide: usize) -> Vec<Line> {
    let (lead, right, body) = (self.cells(opts.get("lead")), self.cells(opts.get("right")), self.cells(node.get(2)));
    let inner = wide.saturating_sub(span(&lead)).max(2);
    let right = clip(&right, wide / 2);
    let first = if right.is_empty() { inner } else { inner.saturating_sub(span(right) + 1).max(2) };
    let mut rows: Vec<Line> = if yes(opts, "cut") {
      let line: Line = body.iter().copied().take_while(|cell| cell.glyph != NEWLINE).collect();
      if span(&line) > first {
        let mut short = clip(&line, first - 1).to_vec();
        let style = short.last().map_or_else(Style::default, |cell| cell.style);
        self.push(&mut short, "…", style);
        vec![short]
      } else {
        vec![line]
      }
    } else {
      breaks(&body, first, inner, (yes(opts, "char"), false)).into_iter().map(|part| body.get(part).unwrap_or_default().to_vec()).collect()
    };
    for (at, row) in rows.iter_mut().enumerate() {
      if at == 0 {
        row.splice(0..0, lead.iter().copied());
        if !right.is_empty() {
          pad(row, wide.saturating_sub(span(right)));
          row.extend_from_slice(right);
        }
      } else {
        row.splice(0..0, repeat_n(blank(Style::default()), span(&lead)));
      }
    }
    rows
  }

  /// One widget under the other. When all do not fit, the tallest one gives rows first, and never the one with the caret.
  fn column(&mut self, nodes: &[Value], wide: usize, high: Option<usize>) -> Vec<Line> {
    let grows = |node: &Value| high.is_some() && matches!(tag(node), "f" | "m");
    let mut made: Vec<Vec<Line>> = nodes.iter().map(|node| if grows(node) { Vec::new() } else { self.block(node, wide, None) }).collect();
    let Some(high) = high else { return made.into_iter().flatten().collect() };
    let least = if nodes.iter().any(grows) { LEAST } else { 0 };
    let total = |made: &[Vec<Line>]| made.iter().map(Vec::len).sum::<usize>();
    while total(&made) + least > high {
      let over = total(&made) + least - high;
      let free = made.iter_mut().filter(|lines| lines.len() > 1 && !lines.iter().flatten().any(|cell| cell.style.marks & CARET != 0));
      let Some(tallest) = free.max_by_key(|lines| lines.len()) else { break };
      let lines = mem::take(tallest);
      let most = lines.len().saturating_sub(over).max(1);
      *tallest = self.fit(lines, most, false);
    }
    let mut rest = high.saturating_sub(total(&made));
    for (node, lines) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *lines = self.block(node, wide, Some(mem::take(&mut rest)));
    }
    made.into_iter().flatten().collect()
  }

  fn row(&mut self, nodes: &[Value], wide: usize) -> Vec<Line> {
    let opts = |node: &Value, name| node.get(1).map_or(0, |opts| size(opts, name));
    let grows = |node: &Value| node.get(1).is_some_and(|opts| yes(opts, "grow"));
    let mut rest = wide;
    let mut made: Vec<(usize, Vec<Line>)> = Vec::new();
    for node in nodes {
      if grows(node) {
        made.push((0, Vec::new()));
        continue;
      }
      let fixed = opts(node, "w");
      let lines = self.block(node, if fixed > 0 { fixed.min(rest) } else { rest }.max(1), None);
      let used = if fixed > 0 { fixed } else { lines.iter().map(|line| span(line)).max().unwrap_or(0) }.min(rest);
      rest -= used;
      made.push((used, lines));
    }
    let many = nodes.iter().filter(|node| grows(node)).count().max(1);
    for (node, part) in nodes.iter().zip(&mut made).filter(|(node, _)| grows(node)) {
      *part = (rest / many, self.block(node, (rest / many).max(1), None));
    }
    let high = made.iter().map(|(_, lines)| lines.len()).max().unwrap_or(0);
    (0..high).map(|at| {
      let mut line = Line::new();
      for (used, lines) in &made {
        let mut part = lines.get(at).map_or_else(Line::new, |part| clip(part, *used).to_vec());
        pad(&mut part, *used);
        line.append(&mut part);
      }
      line
    }).collect()
  }

  fn framed(&mut self, node: &Value, opts: &Value, wide: usize) -> Vec<Line> {
    let (edge, look) = (word(opts, "edge"), word(opts, "style"));
    let (before, after) = match edge {
      "bar" => (self.said("▎ ", look), Line::new()),
      "none" => (vec![blank(Style::default()); size(opts, "pad")], vec![blank(Style::default()); size(opts, "pad")]),
      _ => (self.said("│ ", look), self.said(" │", look)),
    };
    let inner = wide.saturating_sub(span(&before) + span(&after)).max(2);
    let mut lines = self.block(node.get(2).unwrap_or(&Value::Null), inner, None);
    for line in &mut lines {
      if !after.is_empty() {
        pad(line, inner);
      }
      line.splice(0..0, before.iter().copied());
      line.extend_from_slice(&after);
    }
    if !matches!(edge, "bar" | "none") {
      let (top, end) = (self.rule(opts, "title", wide), self.rule(opts, "foot", wide));
      lines.insert(0, top);
      lines.push(end);
    }
    lines
  }

  fn rule(&mut self, opts: &Value, name: &str, wide: usize) -> Line {
    let (look, [start, end]) = (word(opts, "style"), if name == "title" { ["╭─", "╮"] } else { ["╰─", "╯"] });
    let mut line = self.said(start, look);
    let said = self.cells(opts.get(name));
    line.extend_from_slice(clip(&said, wide.saturating_sub(4)));
    let more = wide.saturating_sub(span(&line) + 1);
    line.extend(self.said(&"─".repeat(more), look));
    line.extend(self.said(end, look));
    line
  }

  fn middle(&mut self, node: &Value, wide: usize, high: Option<usize>) -> Vec<Line> {
    let mut lines = self.block(node.get(2).unwrap_or(&Value::Null), wide, None);
    for line in &mut lines {
      let left = wide.saturating_sub(span(line)) / 2;
      line.splice(0..0, repeat_n(blank(Style::default()), left));
    }
    if let Some(high) = high {
      lines.truncate(high);
      let top = (high - lines.len()) / 2;
      lines.splice(0..0, repeat_n(Line::new(), top));
      lines.resize(high, Line::new());
    }
    lines
  }

  /// The end of a list of named widgets, without the rows that `skip` hides. One more screen above is laid out too, so the next scroll knows it.
  fn feed(&mut self, node: &Value, wide: usize, high: Option<usize>) -> Vec<Line> {
    let opts = node.get(1).unwrap_or(&Value::Null);
    let (skip, high) = (size(opts, "skip"), high.unwrap_or(usize::MAX / 4));
    let (mut parts, mut tall) = (Vec::new(), 0);
    for item in list(node.get(2)).iter().rev() {
      let lines = self.block(item.get(1).unwrap_or(&Value::Null), wide, None);
      self.laid.push((item.get(0).and_then(Value::as_str).unwrap_or_default().to_owned(), lines.len()));
      if tall < high + skip {
        tall += lines.len();
        parts.push(lines);
      } else {
        tall += lines.len();
        if tall > 2 * high + skip {
          break;
        }
      }
    }
    let mut lines: Vec<Line> = parts.into_iter().rev().flatten().collect();
    self.skip = skip.min(lines.len().saturating_sub(high));
    lines.truncate(lines.len() - self.skip);
    if high < usize::MAX / 4 {
      lines.drain(..lines.len().saturating_sub(high));
      let above = high - lines.len();
      lines.splice(0..0, repeat_n(Line::new(), above));
    }
    let (sought, found) = (word(opts, "seek").to_lowercase(), self.look("found"));
    if !sought.is_empty() {
      for line in &mut lines {
        light(line, &sought, found);
      }
    }
    lines
  }

  fn edit(&mut self, node: &Value, opts: &Value, wide: usize) -> Vec<Line> {
    let (value, caret) = (node.get(2).and_then(Value::as_str).unwrap_or_default(), node.get(3).and_then(Value::as_u64).unwrap_or(0));
    let lead = self.cells(opts.get("lead"));
    let inner = wide.saturating_sub(span(&lead)).max(2);
    let caret = usize::try_from(caret).unwrap_or(0);
    let (mut cells, mut places, mut at) = (Line::new(), Vec::new(), 0);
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
      let hint = self.said(word(opts, "hint"), "faint");
      cells.extend(hint);
    }
    let rows = breaks(&cells, inner, inner, (false, true));
    self.rows = rows.iter().map(|row| places.get(row.start).copied().unwrap_or(at)).collect();
    let most = size(opts, "most").max(1);
    let stands = rows.iter().position(|row| cells.get(row.clone()).is_some_and(|row| row.iter().any(|cell| cell.style.marks & CARET != 0))).unwrap_or(0);
    let top = (stands + 1).saturating_sub(most);
    let mut lines: Vec<Line> = rows.iter().enumerate().skip(top).take(most).map(|(at, row)| {
      let mut line = if at == 0 { lead.clone() } else { vec![blank(Style::default()); span(&lead)] };
      line.extend(cells.get(row.clone()).unwrap_or_default().iter().filter(|cell| cell.glyph != NEWLINE));
      line
    }).collect();
    let below = rows.len().saturating_sub(top + most);
    for (hidden, sign, line) in [(top, "↑", 0), (below, "↓", lines.len().saturating_sub(1))] {
      if hidden > 0 && let Some(line) = lines.get_mut(line) {
        let told = self.said(&format!(" {sign} {hidden}"), "dim");
        let mut cut = clip(line, wide.saturating_sub(span(&told))).to_vec();
        pad(&mut cut, wide.saturating_sub(span(&told)));
        cut.extend(told);
        *line = cut;
      }
    }
    lines
  }

  fn grid(&mut self, node: &Value, opts: &Value, wide: usize) -> Vec<Line> {
    let rows: Vec<Vec<Line>> = list(node.get(2)).iter().map(|row| list(Some(row)).iter().map(|cell| self.cells(Some(cell))).collect()).collect();
    let many = rows.iter().map(Vec::len).max().unwrap_or(0);
    let mut widths: Vec<usize> = (0..many).map(|at| rows.iter().filter_map(|row| row.get(at)).map(|cell| span(cell)).max().unwrap_or(0).max(1)).collect();
    while widths.iter().sum::<usize>() + 2 * many > wide.max(4 * many) {
      let Some(widest) = widths.iter_mut().max() else { break };
      *widest -= 1;
    }
    let head = self.look(word(opts, "head"));
    let mut lines = Vec::new();
    for (at, row) in rows.iter().enumerate() {
      let cells: Vec<Vec<Range<usize>>> = row.iter().zip(&widths).map(|(cell, wide)| breaks(cell, *wide, *wide, (false, false))).collect();
      for part in 0..cells.iter().map(Vec::len).max().unwrap_or(0) {
        let mut line = Line::new();
        for ((cell, parts), wide) in row.iter().zip(&cells).zip(&widths) {
          let mut said = parts.get(part).and_then(|part| cell.get(part.clone())).unwrap_or_default().to_vec();
          pad(&mut said, *wide + 2);
          line.append(&mut said);
        }
        if at == 0 {
          for cell in &mut line {
            cell.style = head.with(cell.style);
          }
        }
        lines.push(line);
      }
      if at == 0 {
        lines.push(self.said(&"─".repeat(widths.iter().sum::<usize>() + 2 * many.saturating_sub(1)), "line"));
      }
    }
    lines
  }

  /// The bytes that bring the terminal from the last frame to this one.
  pub(crate) fn frame(&mut self, tree: &Value, wide: usize, high: usize) -> Vec<u8> {
    self.names.clear();
    self.laid.clear();
    let mut lines = self.block(tree, wide, Some(high));
    lines.resize(high, Line::new());
    let mark = self.look("mark");
    let new: Vec<Line> = lines.iter().enumerate().map(|(y, line)| {
      let mut row: Line = Vec::with_capacity(wide);
      for cell in clip(line, wide) {
        row.push(*cell);
        if cell.wide > 1 {
          row.push(Cell { glyph: HALF, ..*cell });
        }
      }
      row.resize(wide, blank(Style::default()));
      let marks = self.marks(y);
      for cell in row.iter_mut().take(marks.end).skip(marks.start) {
        cell.style = cell.style.with(mark);
      }
      row
    }).collect();
    let to = self.changes(&new, wide);
    self.old = new;
    to.into_bytes()
  }

  fn changes(&self, new: &[Line], wide: usize) -> String {
    let mut to = String::from("\x1b[?2026h\x1b[?25l");
    let (mut pen, mut caret) = (None, None);
    for (y, row) in new.iter().enumerate() {
      let old = self.old.get(y).filter(|old| old.len() == wide);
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
          cell.style.codes(&mut to);
          pen = Some(cell.style);
        }
        next = x + usize::from(cell.wide);
        if cell.glyph >= CLUSTERS {
          next = usize::MAX; // terminals differ on how far such a sign goes
        }
        self.put(&mut to, cell.glyph);
      }
    }
    to.push_str("\x1b[0m");
    if let Some((x, y)) = caret {
      let _all = write!(to, "\x1b[{};{}H\x1b[?25h", y + 1, x + 1);
    }
    to.push_str("\x1b[?2026l");
    to
  }
}

#[cfg(test)]
mod tests {
  use super::*;

  fn drawn(tree: &Value, wide: usize, high: usize) -> (Painter, Vec<String>) {
    let mut painter = Painter::default();
    painter.frame(tree, wide, high);
    let rows = painter.old.iter().map(|row| {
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
    assert_eq!(painter.news().unwrap()[1]["i46"], 2);
    assert!(painter.news().unwrap()[1].get("i10").is_none());
  }

  #[test]
  fn no_text_can_send_a_command_to_the_terminal() {
    let mut painter = Painter::default();
    let bytes = painter.frame(&json!(["t", {}, [["a\u{1b}]52;c;aGk=\u{7}\u{9b}2Jb", ""]]]), 30, 1);
    assert!(String::from_utf8(bytes).unwrap().contains("a]52;c;aGk=2Jb"));
  }

  #[test]
  fn the_second_frame_writes_only_what_changed() {
    let mut painter = Painter::default();
    painter.frame(&json!(["t", {}, [["one two", ""]]]), 30, 2);
    let bytes = String::from_utf8(painter.frame(&json!(["t", {}, [["one six", ""]]]), 30, 2)).unwrap();
    assert_eq!(bytes, "\x1b[?2026h\x1b[?25l\x1b[1;5H\x1b[0msix\x1b[0m\x1b[?2026l");
  }
}
