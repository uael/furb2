//! shipped: what furb is made of beside this program: the texts that a mind runs on, and the kits of furb, of the person and of the project.
use crate::{fault::{Fault, Result}, log::digest};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, path::{Path, PathBuf}};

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
}

#[derive(Debug, Deserialize)]
struct Manifest {
  #[serde(default)]
  default: bool,
  provider: Option<Provider>,
  #[serde(default)]
  settings: BTreeMap<String, Setting>,
}

#[derive(Debug, Deserialize)]
struct Provider {
  models: Vec<String>,
  program: String,
}

#[derive(Debug, Deserialize)]
struct Setting {
  default: Option<toml::Value>,
}

#[derive(Debug)]
struct Kit {
  name: String,
  folder: PathBuf,
  manifest: Manifest,
}

/// What a mind runs on when it is born, or after a change.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Texts {
  pub(crate) kernel: String,
  pub(crate) engine: String,
  pub(crate) kits: Vec<(String, String)>,
}

/// The program that answers for a model, with the settings of its kit.
#[derive(Debug)]
pub(crate) struct Answers {
  pub(crate) program: PathBuf,
  pub(crate) settings: Value,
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
    let (kernel, engine, kits) = serde_json::from_str(said)?;
    Ok(Self { kernel, engine, kits })
  }

  /// The same texts after an event of a mind that changed one of them.
  pub(crate) fn after(&mut self, said: &str) -> Result<()> {
    let words: Vec<String> = serde_json::from_str(said)?;
    match words.as_slice() {
      [kind, text] if kind == "furb" => match text.strip_prefix(KERNEL).and_then(|text| text.rsplit_once("\n_renew(")) {
        Some((_, kernel)) => self.kernel = serde_json::from_str(kernel.trim_end().trim_end_matches(')'))?,
        None => text.clone_into(&mut self.engine),
      },
      [kind, name, code] if kind == "kit" => {
        if let Some((_, old)) = self.kits.iter_mut().find(|(known, _)| known == name) {
          code.clone_into(old);
        } else {
          self.kits.push((name.clone(), code.clone()));
        }
      }
      _ => {}
    }
    Ok(())
  }
}

impl Shipped {
  /// Each kit once: that of the project before that of the person, and both before that of furb.
  fn kits(&self, folder: &Path) -> Result<Vec<Kit>> {
    let mut kits: BTreeMap<String, Kit> = BTreeMap::new();
    for place in [folder.join(".furb/kits"), self.home.join("kits"), self.root.join("kits")] {
      for one in fs::read_dir(&place).into_iter().flatten().flatten() {
        let (folder, Ok(name)) = (one.path(), one.file_name().into_string()) else { continue };
        let path = folder.join("kit.toml");
        if kits.contains_key(&name) || !path.exists() {
          continue;
        }
        let manifest = toml::from_str(&text(&path)?).map_err(|why| Fault::Refused(format!("{}: {why}", path.display())))?;
        kits.insert(name.clone(), Kit { name, folder, manifest });
      }
    }
    Ok(kits.into_values().collect())
  }

  pub(crate) fn texts(&self, folder: &Path) -> Result<Texts> {
    let mut kits = Vec::new();
    for kit in self.kits(folder)? {
      let path = kit.folder.join("mind.py");
      if kit.manifest.default && path.exists() {
        kits.push((kit.name, text(&path)?));
      }
    }
    Ok(Texts { kernel: text(&self.root.join("guest/kernel.py"))?, engine: text(&self.root.join("text/engine.py"))?, kits })
  }

  /// What each model reads before its turns: how to work here, and the code that runs under it.
  pub(crate) fn system(&self, texts: &Texts) -> Result<String> {
    let doctrine = text(&self.root.join("text/doctrine.md"))?;
    let codes = [("furb", &texts.engine)].into_iter().chain(texts.kits.iter().map(|(name, code)| (name.as_str(), code)));
    Ok([doctrine].into_iter().chain(codes.map(|(name, code)| format!("\n# {name}\n\n{code}\n"))).collect())
  }

  pub(crate) fn provider(&self, folder: &Path, model: &str) -> Result<Option<Answers>> {
    let name = model.split('/').next().unwrap_or(model);
    for kit in self.kits(folder)? {
      let Some(provider) = &kit.manifest.provider else { continue };
      if provider.models.iter().any(|one| one.strip_suffix('*').map_or(one == name || one == model, |head| model.starts_with(head))) {
        let settings = kit.manifest.settings.iter().map(|(key, one)| (key.clone(), json!(one.default))).collect();
        return Ok(Some(Answers { program: kit.folder.join(&provider.program), settings: Value::Object(settings) }));
      }
    }
    Ok(None)
  }
}
