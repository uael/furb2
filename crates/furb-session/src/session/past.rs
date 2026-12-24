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
        // The answer to an ask can be of any type, and its agent was told that all of it stands here.
        (Some(Value::String(name)), Some(value)) if kind(&said) == "done" && name.starts_with("ask") && !value.is_null() => text(value),
        // The name of the call is no part of what it gave, also when it wrote nothing.
        (_, Some(value)) if kind(&said) == "done" && !value.is_null() => longest(value),
        _ => longest(&words),
      }));
    }
    let mut parts = Vec::new();
    for turn in self.log.sent(upto.map(|row| row.saturating_add(1)))? {
      if let Ok((part, said)) = serde_json::from_str::<(String, String)>(turn.get()) {
        parts.push(format!("#{part}\n{said}\n\n"));
      }
    }
    if upto.is_none() {
      for (row, said) in self.log.since()? {
        parts.push(plain(row, &said));
      }
    }
    Ok(Some(parts.concat()))
  }
}

/// The words of a row. An older furb kept some that nobody can read, such as a number without bound, and a person reads those as they stand.
fn read(said: &str) -> Value {
  serde_json::from_str(said).unwrap_or_else(|_| json!([kind(said), said]))
}

/// One row of the log as a person reads it: its name, then each word of it that says something.
fn plain(row: i64, said: &str) -> String {
  let words = read(said);
  let words = words.as_array().map_or(&[][..], Vec::as_slice);
  let part = match (kind(said), words.get(1).and_then(Value::as_str), words.get(2).and_then(|got| got.get(0))) {
    ("done", Some(name), Some(Value::String(reply))) if name.starts_with("reply") => format!("#{name}\n{reply}"),
    ("done", Some(name), _) => format!("#{name} ended\n{}", words.iter().skip(2).filter(|word| !word.is_null()).map(text).collect::<Vec<_>>().join("\n")),
    (kind, ..) => format!("#{kind}{row}\n{}", words.iter().skip(1).filter(|word| !word.is_null() && *word != "").map(text).collect::<Vec<_>>().join("\n")),
  };
  part + "\n\n"
}

fn text(word: &Value) -> String { word.as_str().map_or_else(|| word.to_string(), str::to_owned) }

/// The longest text in the words of a row: what a person said, or what a command wrote.
fn longest(said: &Value) -> String {
  match said {
    Value::String(text) => text.clone(),
    Value::Array(words) => words.iter().map(longest).max_by_key(String::len).unwrap_or_default(),
    Value::Null | Value::Bool(_) | Value::Number(_) | Value::Object(_) => String::new(),
  }
}
