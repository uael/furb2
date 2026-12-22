//! shipped: what furb is made of beside this program: the texts that a mind runs on, and the kits of furb, of the person and of the project.
use crate::{fault::{Fault, Result}, log::digest};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{collections::BTreeMap, env, fs, path::{Path, PathBuf}};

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

/// Why a setting has no value, as when the variable that its secret comes from is not set.
fn lacks(one: &Setting, home: &Path) -> Option<String> {
  let Some(value) = &one.default else { return Some("it has no value".to_owned()) };
  let word = |name| value.get(name).and_then(toml::Value::as_str);
  if let Some(name) = word("env") && env::var_os(name).is_none_or(|value| value.is_empty()) {
    return Some(format!("the variable {name} is not set"));
  }
  let path = word("file")?;
  let real = path.strip_prefix("~/").map_or_else(|| PathBuf::from(path), |rest| home.join(rest));
  (!real.exists()).then(|| format!("no file stands at {path}"))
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
      [kind, engine] if kind == "furb" => engine.clone_into(&mut self.engine),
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

  /// Each model that a kit answers for, with its kit, and why it cannot be used when a setting has no value.
  pub(crate) fn models(&self, folder: &Path, home: &Path) -> Result<Vec<(String, String, Option<String>)>> {
    let mut models = Vec::new();
    for kit in self.kits(folder)? {
      let why = kit.manifest.settings.iter().find_map(|(key, one)| lacks(one, home).map(|why| format!("{key} of {}: {why}", kit.name)));
      let names = kit.manifest.provider.into_iter().flat_map(|provider| provider.models);
      models.extend(names.map(|name| (name, kit.name.clone(), why.clone())));
    }
    Ok(models)
  }

  /// The parts that each kit brings to a window.
  pub(crate) fn windows(&self, folder: &Path) -> Result<Vec<(String, String)>> {
    let kits = self.kits(folder)?.into_iter().map(|kit| (kit.folder.join("window.py"), kit)).filter(|(path, kit)| kit.manifest.default && path.exists());
    kits.map(|(path, kit)| Ok((kit.name, text(&path)?))).collect()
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
