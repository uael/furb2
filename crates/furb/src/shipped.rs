//! shipped: what furb is made of beside this program: the texts that a mind runs on, of furb and of the kits that run.
use crate::{config::{Config, Kit}, fault::{Fault, Result}};
use furb_machine::files::digest;
use serde_json::{Value, json};
use std::{fs, path::{Path, PathBuf}};

/// From here on the engine, or a kit, holds what teaches a model nothing. It runs, and nobody pays to read it.
const REST: &str = "\n# What follows is in no text";

/// The first line of a text that brings another kernel. A log keeps such texts, so it never changes.
const KERNEL: &str = "# furb: another kernel\n";
const RENEW: &str = include_str!("../../../guest/renew.py");

/// The text that gives an open heap another kernel. It comes as one of the engine does, which a kernel of any age takes.
pub(crate) fn renewal(kernel: &str) -> String {
  format!("{RENEW}_renew({})\n", json!(kernel))
}

#[derive(Clone, Debug)]
pub(crate) struct Shipped {
  /// The folder with `text`, `guest` and `kits`.
  pub(crate) root: PathBuf,
  /// The folder of the person, where sessions, images and his own kits stand.
  pub(crate) home: PathBuf,
  /// The file with the settings of the person.
  pub(crate) mine: PathBuf,
  /// The file with the settings of this session alone, in its folder.
  pub(crate) own: PathBuf,
  /// The model that the command line gives for one run, over each file but that of the session.
  pub(crate) model: Option<String>,
}

/// A kit as a mind runs it: its name, its code and its settings.
pub(crate) type Run = (String, String, Value);

/// What a mind runs on when it is born, or after a change.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Texts {
  pub(crate) kernel: String,
  pub(crate) engine: String,
  pub(crate) kits: Vec<Run>,
}

fn text(path: &Path) -> Result<String> {
  fs::read_to_string(path).map_err(Fault::at(path))
}

impl Texts {
  /// As the guest takes them, which is also what names the image that they give.
  pub(crate) fn said(&self) -> String {
    json!([self.kernel, self.engine, self.kits]).to_string()
  }

  pub(crate) fn digest(&self) -> String {
    digest(self.said().as_bytes())
  }

  pub(crate) fn of(said: &str) -> Result<Self> {
    let (kernel, engine, kits): (String, String, Vec<Vec<Value>>) = serde_json::from_str(said)?;
    let word = |kit: &[Value], at: usize| kit.get(at).and_then(Value::as_str).unwrap_or_default().to_owned();
    Ok(Self { kernel, engine, kits: kits.iter().map(|kit| (word(kit, 0), word(kit, 1), kit.get(2).cloned().unwrap_or_default())).collect() })
  }

  /// The same texts after an event of a mind that changed one of them.
  pub(crate) fn after(&mut self, said: &str) -> Result<()> {
    let words: Vec<Value> = serde_json::from_str(said)?;
    match words.as_slice() {
      [Value::String(kind), Value::String(text)] if kind == "furb" => match text.strip_prefix(KERNEL).and_then(|text| text.rsplit_once("\n_renew(")) {
        Some((_, kernel)) => self.kernel = serde_json::from_str(kernel.trim_end().trim_end_matches(')'))?,
        None => text.clone_into(&mut self.engine),
      },
      [Value::String(kind), Value::String(name), code, given @ ..] if kind == "kit" => {
        let at = self.kits.iter().position(|(known, ..)| known == name);
        match (at, code) {
          (at, Value::String(code)) => {
            let new = (name.clone(), code.clone(), given.first().cloned().unwrap_or_default());
            match at.and_then(|at| self.kits.get_mut(at)) {
              Some(old) => *old = new,
              None => self.kits.push(new),
            }
          }
          (Some(at), _) => { self.kits.remove(at); }
          (None, _) => {}
        }
      }
      _ => {}
    }
    Ok(())
  }
}

/// What a kit brings to a mind on a model, when it brings something.
pub(crate) fn run(config: &Config, kit: &Kit, model: &str) -> Result<Option<Run>> {
  let path = kit.folder.join("mind.py");
  if path.exists() { Ok(Some((kit.name.clone(), text(&path)?, config.given(kit, model)))) } else { Ok(None) }
}

impl Shipped {
  pub(crate) fn texts(&self, config: &Config, model: &str) -> Result<Texts> {
    let kits = config.running().filter_map(|kit| run(config, kit, model).transpose()).collect::<Result<_>>()?;
    Ok(Texts { kernel: text(&self.root.join("guest/kernel.py"))?, engine: text(&self.root.join("text/engine.py"))?, kits })
  }

  /// The parts that each kit brings to a window.
  pub(crate) fn windows(config: &Config) -> Result<Vec<(String, String)>> {
    let kits = config.running().map(|kit| (kit.name.clone(), kit.folder.join("window.py"))).filter(|(_, path)| path.exists());
    kits.map(|(name, path)| Ok((name, text(&path)?))).collect()
  }

  /// What each model reads before its turns: how to work here, and the code that runs under it. A kit that a mind took by itself
  /// stands in its turns, so taking one leaves the start of each request as it was.
  pub(crate) fn system(&self, config: &Config, texts: &Texts) -> Result<String> {
    let doctrine = text(&self.root.join("text/doctrine.md"))?;
    let kits = texts.kits.iter().filter(|(name, ..)| config.runs(name)).map(|(name, code, _)| (name.as_str(), code.as_str()));
    let codes = [("furb", texts.engine.as_str())].into_iter().chain(kits);
    let read = |code: &str| code.split_once(REST).map_or(code, |(read, _)| read).to_owned();
    Ok([doctrine].into_iter().chain(codes.map(|(name, code)| format!("\n# {name}\n\n{}\n", read(code)))).collect())
  }
}
