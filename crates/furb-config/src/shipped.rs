//! shipped: what furb is made of beside this program: the texts that an agent runs on, of furb and of the kits that run.
use crate::{Config, Fault, Kit, Result, Run, Shipped, Texts};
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
  let (kernel, engine, kits): (String, String, Vec<Vec<Value>>) = serde_json::from_str(said)?;
  let word = |kit: &[Value], at: usize| kit.get(at).and_then(Value::as_str).unwrap_or_default().to_owned();
  Ok(Texts { kernel, engine, kits: kits.iter().map(|kit| (word(kit, 0), word(kit, 1), kit.get(2).cloned().unwrap_or_default())).collect() })
}

/// The same texts after an event of an agent that changed one of them.
pub(crate) fn after(texts: &mut Texts, said: &str) -> Result<()> {
  let words: Vec<Value> = serde_json::from_str(said)?;
  match words.as_slice() {
    [Value::String(kind), Value::String(text)] if kind == "furb" => match text.strip_prefix(KERNEL).and_then(|text| text.rsplit_once("\n_renew(")) {
      Some((_, kernel)) => texts.kernel = serde_json::from_str(kernel.trim_end().trim_end_matches(')'))?,
      None => text.clone_into(&mut texts.engine),
    },
    [Value::String(kind), Value::String(name), code, given @ ..] if kind == "kit" => {
      let at = texts.kits.iter().position(|(known, ..)| known == name);
      match (at, code) {
        (at, Value::String(code)) => {
          let new = (name.clone(), code.clone(), given.first().cloned().unwrap_or_default());
          match at.and_then(|at| texts.kits.get_mut(at)) {
            Some(old) => *old = new,
            None => texts.kits.push(new),
          }
        }
        (Some(at), _) => { texts.kits.remove(at); }
        (None, _) => {}
      }
    }
    _ => {}
  }
  Ok(())
}

/// What a kit brings to an agent on a model, when it brings something.
pub(crate) fn run(config: &Config, kit: &Kit, model: &str) -> Result<Option<Run>> {
  let path = kit.folder.join("agent.py");
  if path.exists() { Ok(Some((kit.name.clone(), text(&path)?, config.given(kit, model)))) } else { Ok(None) }
}

pub(crate) fn texts(shipped: &Shipped, config: &Config, model: &str) -> Result<Texts> {
  let kits = config.running().filter_map(|kit| run(config, kit, model).transpose()).collect::<Result<_>>()?;
  Ok(Texts { kernel: text(&shipped.root.join("interpreter/kernel.py"))?, engine: text(&shipped.root.join("text/engine.py"))?, kits })
}

/// The parts that each kit brings to a window.
pub(crate) fn windows(config: &Config) -> Result<Vec<(String, String)>> {
  let kits = config.running().map(|kit| (kit.name.clone(), kit.folder.join("window.py"))).filter(|(_, path)| path.exists());
  kits.map(|(name, path)| Ok((name, text(&path)?))).collect()
}

/// What each model reads before its turns: how to work here, and the code that runs under it. A kit that an agent took by itself
/// stands in its turns, so taking one leaves the start of each request as it was.
pub(crate) fn system(shipped: &Shipped, config: &Config, texts: &Texts) -> Result<String> {
  let instructions = text(&shipped.root.join("text/instructions.md"))?;
  let kits = texts.kits.iter().filter(|(name, ..)| config.runs(name)).map(|(name, code, _)| (name.as_str(), code.as_str()));
  let codes = [("furb", texts.engine.as_str())].into_iter().chain(kits);
  let read = |code: &str| code.split_once(REST).map_or(code, |(read, _)| read).to_owned();
  Ok([instructions].into_iter().chain(codes.map(|(name, code)| format!("\n# {name}\n\n{}\n", read(code)))).collect())
}
