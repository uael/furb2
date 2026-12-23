//! shipped: what furb is made of beside this program: the texts that an agent runs on, of furb and of the kits that run.
use crate::{Config, Fault, Kit, Result, Run, Texts};
use furb_machine::files;
use serde_json::{Value, json};
use std::{fs, path::Path};

/// From here on the engine, or a kit, holds what teaches a model nothing. It runs, and nobody pays to read it.
const REST: &str = "\n# What follows is in no text";

/// The first line of a text that brings another kernel. A log keeps such texts, so it never changes.
const KERNEL: &str = "# furb: another kernel\n";
const RENEW: &str = include_str!("../../../interpreter/renew.py");

/// The text that gives an open sandbox another kernel. It comes as one of the engine does, which a kernel of any age takes.
pub(crate) fn renewal(kernel: &str) -> String {
  format!("{RENEW}_renew({})\n", json!(kernel))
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
  let (kernel, engine, kits) = serde_json::from_str(said)?;
  Ok(Texts { kernel, engine, kits })
}

pub(crate) fn after(texts: &mut Texts, said: &str) -> Result<()> {
  let words: Vec<Value> = serde_json::from_str(said)?;
  match words.as_slice() {
    [Value::String(kind), Value::String(text)] if kind == "furb" => match text.strip_prefix(KERNEL).and_then(|text| text.rsplit_once("\n_renew(")) {
      Some((_, kernel)) => texts.kernel = serde_json::from_str(kernel.trim_end().trim_end_matches(')'))?,
      None => text.clone_into(&mut texts.engine),
    },
    [Value::String(kind), Value::String(name), code, given @ ..] if kind == "kit" => {
      let new = code.as_str().map(|code| (name.clone(), code.to_owned(), given.first().cloned().unwrap_or_default()));
      let at = texts.kits.iter().position(|(known, ..)| known == name);
      let (from, to) = at.map_or((texts.kits.len(), texts.kits.len()), |at| (at, at + 1));
      texts.kits.splice(from..to, new);
    }
    _ => {}
  }
  Ok(())
}

pub(crate) fn run(config: &Config, kit: &Kit, model: &str) -> Result<Option<Run>> {
  let path = kit.folder.join("agent.py");
  if path.exists() { Ok(Some((kit.name.clone(), text(&path)?, config.given(kit, model)))) } else { Ok(None) }
}

pub(crate) fn texts(config: &Config, model: &str) -> Result<Texts> {
  let root = &config.0.shipped.root;
  let kits = config.running().filter_map(|kit| run(config, kit, model).transpose()).collect::<Result<_>>()?;
  Ok(Texts { kernel: text(&root.join("interpreter/kernel.py"))?, engine: text(&root.join("text/engine.py"))?, kits })
}

pub(crate) fn windows(config: &Config) -> Result<Vec<(String, String)>> {
  let kits = config.running().map(|kit| (kit.name.clone(), kit.folder.join("window.py"))).filter(|(_, path)| path.exists());
  kits.map(|(name, path)| Ok((name, text(&path)?))).collect()
}

pub(crate) fn system(config: &Config, texts: &Texts) -> Result<String> {
  let instructions = text(&config.0.shipped.root.join("text/instructions.md"))?;
  let kits = texts.kits.iter().filter(|(name, ..)| config.runs(name)).map(|(name, code, _)| (name.as_str(), code.as_str()));
  let codes = [("furb", texts.engine.as_str())].into_iter().chain(kits);
  let read = |code: &str| code.split_once(REST).map_or(code, |(read, _)| read).to_owned();
  Ok([instructions].into_iter().chain(codes.map(|(name, code)| format!("\n# {name}\n\n{}\n", read(code)))).collect())
}
