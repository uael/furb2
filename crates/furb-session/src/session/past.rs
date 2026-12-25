//! past: what an agent has read and done, as a text.
use super::Session;
use crate::Result;
use furb_log::kind;
use serde_json::{Value, json};

impl Session {
  /// What its model has read and written, one part after the other, also when it has ended. With a row it is the answer that came there, or else
  /// its longest text, and the row of a call that has ended stands for what the call gave. `upto` names the row up to which its past counts, so what it let go of since then stands there too.
  pub(crate) fn past(&self, row: i64, upto: Option<i64>) -> Result<Option<String>> {
    if row > 0 {
      let Some(said) = self.log.said(row)? else { return Ok(None) };
      let end = self.log.place(&format!("done {}{row}", kind(&said)), |_, end| (kind(end) == "done").then(|| end.to_owned()))?;
      let said = end.flatten().unwrap_or(said);
      let words = read(&said);
      return Ok(Some(match (words.get(1), words.get(2)) {
        // A command and a reply gave numbers beside their text. What any other call gave stands here whole, as its agent was told. The name of the call is no part of it.
        (Some(Value::String(name)), Some(value)) if kind(&said) == "done" && !value.is_null() => if ["bash", "reply", "first"].iter().any(|one| name.starts_with(one)) { longest(value) } else { text(value) },
        _ => longest(&words),
      }));
    }
    let mut parts = Vec::new();
    for turn in self.log.sent(upto.map(|row| row.saturating_add(1)))? {
      if let Ok((part, said)) = serde_json::from_str::<(String, String)>(turn.get()) {
        parts.push(format!("#{part}\n{said}\n\n"));
      }
    }
    let since = if upto.is_none() { self.log.since(None)?.1 } else { Vec::new() };
    parts.extend(since.iter().map(|(row, said)| plain(&self.name, *row, said)));
    Ok(Some(parts.concat()))
  }
}

/// The words of a row. An older furb kept some that nobody can read, such as a number without bound, and a person reads those as they stand.
fn read(said: &str) -> Value {
  serde_json::from_str(said).unwrap_or_else(|_| json!([kind(said), said]))
}

/// One row of the log as a person reads it: its name, then each word of it that says something.
fn plain(agent: &str, row: i64, said: &str) -> String {
  let words = read(said);
  let words = words.as_array().map_or(&[][..], Vec::as_slice);
  let part = match (kind(said), words.get(1).and_then(Value::as_str), words.get(2).and_then(|got| got.get(0))) {
    ("done", Some(name), Some(Value::String(reply))) if name.starts_with("reply") => format!("#{name}\n{}", ends(reply, "")),
    ("done", Some(name), _) => format!("#{name} ended\n{}", words.iter().skip(2).filter(|word| !word.is_null()).map(|word| ends(&text(word), &format!(": agent://{agent}/{}", name.trim_start_matches(|sign: char| !sign.is_ascii_digit())))).collect::<Vec<_>>().join("\n")),
    (kind, ..) => format!("#{kind}{row}\n{}", words.iter().skip(1).filter(|word| !word.is_null() && *word != "").map(|word| ends(&text(word), "")).collect::<Vec<_>>().join("\n")),
  };
  part + "\n\n"
}

/// A text, and of one over 8 kB its two ends with the place of the whole: 244 lists that a kit had asked for made a past of 28 MB, more than the sandbox of its reader bears.
fn ends(said: &str, whole: &str) -> String {
  let (head, rest) = said.split_at(said.floor_char_boundary(4000));
  let (hidden, tail) = rest.split_at(rest.ceil_char_boundary(rest.len().saturating_sub(4000)));
  if hidden.is_empty() { said.to_owned() } else { format!("{head}\n[{} more characters hidden{whole}]\n{tail}", hidden.chars().count()) }
}

fn text(word: &Value) -> String { word.as_str().map_or_else(|| word.to_string(), str::to_owned) }

/// The longest text in the words of a row: what a person said, or what a command wrote.
fn longest(said: &Value) -> String {
  said.as_array().map_or_else(|| said.as_str().unwrap_or_default().to_owned(), |words| words.iter().map(longest).max_by_key(String::len).unwrap_or_default())
}
