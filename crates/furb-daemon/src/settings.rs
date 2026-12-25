//! The settings: four files that join key by key, the later one before the one above it.

use serde_json::{Map, Value};
use std::{collections::BTreeMap, fs, path::{Path, PathBuf}};
use toml_edit::{Document, Item, TableLike};

/// All files as one.
#[derive(Debug, Default)]
pub(crate) struct Joined {
  /// Each key with its value and the place that gives it.
  pub(crate) keys: BTreeMap<String, (Value, PathBuf, usize)>,
  /// Each line that counts as not there, and why.
  pub(crate) wrong: Vec<(PathBuf, usize, String)>,
}

/// Joins the files that stand there. One that is no TOML counts as not there, and says so.
pub(crate) fn joined(files: &[PathBuf]) -> Joined {
  let mut all = Joined::default();
  for path in files {
    let Ok(text) = fs::read_to_string(path) else { continue };
    match Document::parse(text.as_str()) {
      Ok(file) => flat(file.as_table(), "", path, &text, &mut all),
      Err(why) => all.wrong.push((path.clone(), why.span().map_or(1, |at| line(&text, at.start)), why.message().to_owned())),
    }
  }
  all
}

fn line(text: &str, at: usize) -> usize { text.bytes().take(at).filter(|byte| *byte == b'\n').count() + 1 }

fn flat(table: &dyn TableLike, before: &str, path: &Path, text: &str, all: &mut Joined) {
  for (key, item) in table.iter() {
    let key = format!("{before}{key}");
    match item.as_table_like() {
      Some(inside) => flat(inside, &format!("{key}."), path, text, all),
      None => drop(all.keys.insert(key, (plain(item), path.to_owned(), line(text, item.span().map_or(0, |at| at.start))))),
    }
  }
}

/// A part of a TOML file as a plain value.
fn plain(item: &Item) -> Value {
  if let Some(table) = item.as_table_like() {
    return Value::Object(table.iter().map(|(key, one)| (key.to_owned(), plain(one))).collect());
  }
  if let Some(all) = item.as_array_of_tables() {
    return all.iter().map(|table| Value::Object(table.iter().map(|(key, one)| (key.to_owned(), plain(one))).collect())).collect();
  }
  match item.as_value() {
    Some(toml_edit::Value::String(text)) => Value::String(text.value().clone()),
    Some(toml_edit::Value::Integer(n)) => Value::from(*n.value()),
    Some(toml_edit::Value::Float(n)) => Value::from(*n.value()),
    Some(toml_edit::Value::Boolean(yes)) => Value::Bool(*yes.value()),
    Some(toml_edit::Value::Array(all)) => all.iter().map(|one| plain(&Item::Value(one.clone()))).collect(),
    Some(other) => Value::String(other.to_string().trim().to_owned()),
    None => Value::Null,
  }
}

/// A whole TOML file as a plain value, or an empty one.
pub(crate) fn table(path: &Path) -> Value {
  let text = fs::read_to_string(path).unwrap_or_default();
  Document::parse(text.as_str()).map_or_else(|_| Value::Object(Map::new()), |file| plain(file.as_item()))
}

impl Joined {
  pub(crate) fn get(&self, key: &str) -> Option<Value> { self.keys.get(key).map(|(value, ..)| value.clone()) }

  /// What a kit reads: its own table, over the defaults that its `kit.toml` names.
  pub(crate) fn kit(&self, name: &str, kit: &Value) -> Value {
    let mut given = Map::new();
    for (key, one) in kit.get("settings").and_then(Value::as_object).into_iter().flatten() {
      given.insert(key.clone(), one.get("default").cloned().unwrap_or(Value::Null));
    }
    let head = format!("kits.{name}.");
    for (key, (value, ..)) in &self.keys {
      if let Some(key) = key.strip_prefix(&head) {
        put(&mut given, key, value.clone());
      }
    }
    Value::Object(given)
  }
}

/// Puts a value at a path such as `limits.week`.
fn put(into: &mut Map<String, Value>, path: &str, value: Value) {
  let Some((part, rest)) = path.split_once('.') else {
    into.insert(path.to_owned(), value);
    return;
  };
  let inside = into.entry(part.to_owned()).or_insert(Value::Null);
  if !inside.is_object() {
    *inside = Value::Object(Map::new());
  }
  if let Some(next) = inside.as_object_mut() {
    put(next, rest, value);
  }
}

/// A plain value as Python writes it.
pub(crate) fn python(value: &Value) -> String {
  match value {
    Value::Null => "None".to_owned(),
    Value::Bool(yes) => if *yes { "True" } else { "False" }.to_owned(),
    Value::Array(all) => format!("[{}]", all.iter().map(python).collect::<Vec<_>>().join(", ")),
    Value::Object(all) => format!("{{{}}}", all.iter().map(|(key, one)| format!("{}: {}", Value::String(key.clone()), python(one))).collect::<Vec<_>>().join(", ")),
    _ => value.to_string(),
  }
}
