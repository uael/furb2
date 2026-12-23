//! shipped: what furb is made of beside this program: the texts that an agent runs on, of furb and of the kits that run.
use crate::{Config, Fault, KERNEL, Result, Shipped, Source, Stamp, Texts, stamp};
use furb_machine::files;
use serde_json::{Value, json};
use std::{fs, path::{Path, PathBuf}};

/// From here on the engine, or a kit, holds what teaches a model nothing. It runs, and nobody pays to read it.
const REST: &str = "\n# What follows is in no text";

/// The first line of a text that brings another kernel. A log keeps such texts, so it never changes.
const RENEWED: &str = "# furb: another kernel\n";
const RENEW: &str = include_str!("../../../interpreter/renew.py");

/// The text that gives an open sandbox another kernel. It comes as one of the engine does, which a kernel of any age takes.
fn renewal(kernel: &str) -> String {
  format!("{RENEW}_renew({})\n", json!(kernel))
}

pub(crate) fn event(kit: &str, text: &str, given: &Value) -> Value {
  match kit {
    "" => json!(["furb", text]),
    KERNEL => json!(["furb", renewal(text)]),
    kit => json!(["kit", kit, text, given]),
  }
}

pub(crate) fn brought(said: &str) -> Result<Option<(String, Option<String>, Value)>> {
  let words: Vec<Value> = serde_json::from_str(said)?;
  Ok(match words.as_slice() {
    [Value::String(kind), Value::String(text)] if kind == "furb" => Some(match text.strip_prefix(RENEWED).and_then(|text| text.rsplit_once("\n_renew(")) {
      Some((_, kernel)) => (KERNEL.to_owned(), Some(serde_json::from_str(kernel.trim_end().trim_end_matches(')'))?), Value::Null),
      None => (String::new(), Some(text.clone()), Value::Null),
    }),
    [Value::String(kind), Value::String(name), code, given @ ..] if kind == "kit" => Some((name.clone(), code.as_str().map(str::to_owned), given.first().cloned().unwrap_or_default())),
    _ => None,
  })
}

fn text(path: &Path) -> Result<String> {
  fs::read_to_string(path).map_err(Fault::at(path))
}

/// As the interpreter takes them, which is also what names the snapshot that they give.
pub(crate) fn said(texts: &Texts) -> String {
  json!([texts.kernel, texts.engine, texts.kits]).to_string()
}

pub(crate) fn digest(texts: &Texts) -> String {
  files::digest(said(texts).as_bytes())
}

pub(crate) fn of(said: &str) -> Result<Texts> {
  let (kernel, engine, kits): (String, String, Vec<Vec<Value>>) = serde_json::from_str(said)?;
  let word = |kit: &[Value], at: usize| kit.get(at).and_then(Value::as_str).unwrap_or_default().to_owned();
  Ok(Texts { kernel, engine, kits: kits.iter().map(|kit| (word(kit, 0), word(kit, 1), kit.get(2).cloned().unwrap_or_default())).collect() })
}

/// The same texts after an event of an agent that changed one of them.
pub(crate) fn after(texts: &mut Texts, said: &str) -> Result<()> {
  match brought(said)? {
    Some((kit, Some(text), given)) => put(texts, &kit, &text, given),
    Some((kit, None, _)) => texts.kits.retain(|(known, ..)| *known != kit),
    None => {}
  }
  Ok(())
}

fn put(texts: &mut Texts, kit: &str, text: &str, given: Value) {
  if kit.is_empty() {
    text.clone_into(&mut texts.engine);
  } else if kit == KERNEL {
    text.clone_into(&mut texts.kernel);
  } else if let Some((_, old, was)) = texts.kits.iter_mut().find(|(known, ..)| known == kit) {
    (*old, *was) = (text.to_owned(), given);
  } else {
    texts.kits.push((kit.to_owned(), text.to_owned(), given));
  }
}

pub(crate) fn of_kit<'a>(texts: &'a Texts, kit: &str) -> Option<&'a String> {
  match kit {
    "" => Some(&texts.engine),
    KERNEL => Some(&texts.kernel),
    kit => texts.kits.iter().find(|(known, ..)| known == kit).map(|(_, text, _)| text),
  }
}

/// It gives all of them or none, since a file can be away for a moment, as while git changes a tree. The marks are those of each file from
/// before it was read, also of one that a kit does not have yet.
pub(crate) fn sources(shipped: &Shipped, config: &Config) -> Result<(String, Vec<Source>, Vec<Stamp>)> {
  let own = [(String::new(), "text/engine.py"), (KERNEL.to_owned(), "interpreter/kernel.py")].map(|(kit, file)| (kit, shipped.root.join(file)));
  let all: Vec<(String, PathBuf)> = own.into_iter().chain(config.0.kits.iter().map(|kit| (kit.name.clone(), kit.folder.join("agent.py")))).collect();
  let read = shipped.root.join("text/instructions.md");
  let marks: Vec<Stamp> = all.iter().map(|(_, path)| path).chain([&read]).map(|path| (path.clone(), stamp(path))).collect();
  let there = all.into_iter().enumerate().filter(|(at, (_, path))| *at < 2 || path.exists());
  let sources = there.map(|(_, (kit, path))| Ok(Source { kit, text: text(&path)?, path })).collect::<Result<_>>()?;
  Ok((text(&read)?, sources, marks))
}

/// The parts that each kit brings to a window.
pub(crate) fn windows(config: &Config) -> Result<Vec<(String, String)>> {
  let kits = config.running().map(|kit| (kit.name.clone(), kit.folder.join("window.py"))).filter(|(_, path)| path.exists());
  kits.map(|(name, path)| Ok((name, text(&path)?))).collect()
}

pub(crate) fn system(instructions: &str, texts: &Texts) -> String {
  let kits = texts.kits.iter().map(|(name, code, _)| (name.as_str(), code.as_str()));
  let codes = [("furb", texts.engine.as_str())].into_iter().chain(kits);
  let read = |code: &str| code.split_once(REST).map_or(code, |(read, _)| read).to_owned();
  [instructions.to_owned()].into_iter().chain(codes.map(|(name, code)| format!("\n# {name}\n\n{}\n", read(code)))).collect()
}
