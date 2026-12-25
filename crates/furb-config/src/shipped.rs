//! shipped: what furb is made of beside this program: the texts that an agent runs on, of furb and of the kits that run.
use crate::{Config, Fault, KERNEL, Result, Shipped, Source, Stamp, Texts, stamp};
use furb_machine::files;
use rustix::fs::{Access, access};
use serde_json::{Value, json};
use std::{fs, path::{Path, PathBuf}};

/// From here on the engine, or a kit, holds what teaches a model nothing. It runs, and nobody pays to read it.
const REST: &str = "\n# What follows is in no text";

/// The first line of a text that brings another kernel. A log keeps such texts, so it never changes.
const RENEWED: &str = "# furb: another kernel\n";
const RENEW: &str = include_str!("../../../crates/furb-agent/interpreter/renew.py");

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

/// The folder of the furb when it has one and may write there. A package that belongs to the system, or a wall around the process, leaves the home.
pub(crate) fn snapshots(furb: &Shipped) -> PathBuf {
  Some(furb.root.join("snapshots")).filter(|own| access(own, Access::WRITE_OK).is_ok()).unwrap_or_else(|| furb.home.join("snapshots"))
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

/// Below the home the kits of the person stand in `kits`, and below a session each folder with kits begins with a dot.
pub(crate) fn apart(texts: Texts, [session, home]: &[PathBuf; 2]) -> Texts {
  moved(texts, |folder| folder.strip_prefix(session).or_else(|_| folder.strip_prefix(home)).ok().filter(|rest| rest.starts_with("kits") || folder.starts_with(session)).map(Path::to_owned))
}

pub(crate) fn placed(texts: Texts, [session, home]: &[PathBuf; 2]) -> Texts {
  moved(texts, |folder| Some(if folder.starts_with("kits") { home } else { session }.join(folder)))
}

fn moved(mut texts: Texts, to: impl Fn(&Path) -> Option<PathBuf>) -> Texts {
  for (.., given) in &mut texts.kits {
    if let Some(folder) = given.get_mut("folder") && let Some(new) = folder.as_str().and_then(|old| to(Path::new(old))) {
      *folder = json!(new);
    }
  }
  texts
}

pub(crate) fn of(said: &str) -> Result<Texts> {
  let (kernel, engine, kits) = serde_json::from_str(said)?;
  Ok(Texts { kernel, engine, kits })
}

pub(crate) fn after(texts: &mut Texts, said: &str) -> Result<()> {
  match brought(said)? {
    Some((kit, Some(text), _)) if kit.is_empty() => texts.engine = text,
    Some((kit, Some(text), _)) if kit == KERNEL => texts.kernel = text,
    Some((kit, text, given)) => match (text, texts.kits.iter_mut().find(|(known, ..)| *known == kit)) {
      (Some(text), Some((_, old, was))) => (*old, *was) = (text, given),
      (Some(text), None) => texts.kits.push((kit, text, given)),
      (None, _) => texts.kits.retain(|(known, ..)| *known != kit),
    },
    None => {}
  }
  Ok(())
}

pub(crate) fn of_kit<'a>(texts: &'a Texts, kit: &str) -> Option<&'a String> {
  match kit {
    "" => Some(&texts.engine),
    KERNEL => Some(&texts.kernel),
    kit => texts.kits.iter().find(|(known, ..)| known == kit).map(|(_, text, _)| text),
  }
}

/// It gives all of them or none, but for the code of a kit that is gone or cannot be read. The marks are those of each file from
/// before it was read, also of one that a kit does not have yet.
pub(crate) fn sources(config: &Config) -> Result<(String, Vec<Source>, Vec<Stamp>)> {
  let root = &config.0.shipped.root;
  let own = [("", "crates/furb-agent/text/engine.py"), (KERNEL, "crates/furb-agent/interpreter/kernel.py")].map(|(kit, file)| (kit.to_owned(), root.join(file)));
  let kits: Vec<(String, PathBuf)> = config.0.kits.iter().map(|kit| (kit.name.clone(), kit.folder.join("agent.py"))).collect();
  let read = root.join("crates/furb-agent/text/instructions.md");
  let marks: Vec<Stamp> = own.iter().chain(&kits).map(|(_, path)| path).chain([&read]).map(|path| (path.clone(), stamp(path))).collect();
  let source = |(kit, path): (String, PathBuf)| text(&path).map(|text| Source { kit, path, text });
  let own = own.into_iter().map(source);
  // A kit can bring no code, and `find` names code that cannot be read. When its folder is gone too, a build goes away, and what runs stays.
  let kits = kits.into_iter().filter_map(|(kit, path)| { let stands = path.parent().is_some_and(Path::exists); Some(source((kit, path))).filter(|read| read.is_ok() || !stands) });
  let sources = own.chain(kits).collect::<Result<_>>()?;
  Ok((text(&read)?, sources, marks))
}

pub(crate) fn parts(config: &Config, instructions: &str, texts: &Texts) -> Vec<(String, String)> {
  let kits = texts.kits.iter().filter(|(name, ..)| config.runs(name)).map(|(name, code, _)| (name.as_str(), code.as_str()));
  let codes = [("furb", texts.engine.as_str())].into_iter().chain(kits);
  let read = |code: &str| code.split_once(REST).map_or(code, |(read, _)| read).to_owned();
  [("instructions".to_owned(), instructions.to_owned())].into_iter().chain(codes.map(|(name, code)| (name.to_owned(), format!("{}{}\n", head(name), read(code))))).collect()
}

/// What stands before the code of the engine or of a kit.
fn head(name: &str) -> String { format!("\n# {name}\n\n") }

pub(crate) fn cut<'a>(config: &Config, system: &'a str) -> Vec<(String, &'a str)> {
  let find = |name: &str, from: usize| Some((from + system.get(from..)?.find(&head(name))?, name.to_owned()));
  let mut heads = vec![(0, "instructions".to_owned())];
  if let Some(engine) = find("furb", 0) {
    let kits = config.0.kits.iter().filter_map(|kit| find(&kit.name, engine.0));
    heads.extend(kits);
    heads.push(engine);
    heads.sort_by_key(|(at, _)| *at);
  }
  let ends: Vec<usize> = heads.iter().skip(1).map(|(at, _)| *at).chain([system.len()]).collect();
  heads.into_iter().zip(ends).map(|((at, name), end)| (name, system.get(at..end).unwrap_or_default())).collect()
}
