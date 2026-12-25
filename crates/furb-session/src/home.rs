//! home: what all agents of a folder run on: the interpreter, the settings, and one text of the kernel, of the engine and of each kit. A change of
//! any of them makes a new one, and [`Home::lacks`] says what brings an agent there.
use crate::{Fault, Result, host, work::apart};
use furb_agent::{Interpreter, Start};
use furb_config::{Config, KERNEL, Kit, Run, Shipped, Texts, event};
use furb_machine::files::{Outcome, Places, digest};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::PathBuf, rc::Rc, sync::Arc};

#[derive(Clone)]
pub(crate) struct Home {
  pub(crate) interpreter: Rc<Interpreter>,
  pub(crate) shipped: Shipped,
  pub(crate) places: Arc<Places>,
  pub(crate) config: Arc<Config>,
  /// Each text that runs, by its name.
  pub(crate) texts: BTreeMap<String, String>,
  /// How to work here, which a model reads first.
  pub(crate) instructions: String,
}

/// Make what the first start of this furb in `session` waits for, and say whether its texts run here. What stands outside of its folder is no part
/// of it, so that never speaks against it.
pub(crate) async fn warm(places: Places, shipped: Shipped, interpreter: Rc<Interpreter>, session: PathBuf) -> Result<()> {
  let config = Arc::new(Config::read(&shipped, &places));
  let (instructions, sources, _) = config.sources()?;
  let texts = sources.into_iter().filter(|one| one.path.starts_with(&shipped.root)).map(|one| (one.kit, one.text)).collect();
  let home = Home { interpreter, shipped, places: Arc::new(places), config, texts, instructions };
  home.boots(&home.all()).await.map_err(Fault)?;
  apart(move || host::reads(&session).map_err(|why| why.to_string())).await.map_err(Fault)
}

impl Home {
  /// The file of a first memory. One that an older furb made stands in the home of the person and is taken as it is: the order of a set hangs on
  /// where its objects lie, so the past of that agent plays on no memory that is made anew.
  pub(crate) fn base(&self, texts: &str) -> PathBuf {
    let name = format!("{texts}.{}", self.interpreter.name());
    let [old, own] = [self.shipped.home.join("snapshots"), self.shipped.snapshots()].map(|at| at.join(&name));
    if old.exists() { old } else { own }
  }

  /// A kit as an agent runs it, unless it has no text that runs.
  pub(crate) fn run(&self, kit: &Kit) -> Option<Run> {
    Some((kit.name.clone(), self.texts.get(&kit.name)?.clone(), self.config.given(kit)))
  }

  /// What a new agent runs.
  pub(crate) fn all(&self) -> Texts {
    let [kernel, engine] = [KERNEL, ""].map(|name| self.texts.get(name).cloned().unwrap_or_default());
    Texts { kernel, engine, kits: self.config.running().filter_map(|kit| self.run(kit)).collect() }
  }

  /// Whether an agent that lived nothing runs these texts, or why not. Most of a boot is the start of Python and of its library, so that comes from a
  /// snapshot which other texts gave over the same kernel.
  pub(crate) async fn boots(&self, texts: &Texts) -> Outcome<()> {
    let mut sandbox = self.interpreter.open(&Start { memory: None, snapshot: &self.base(&digest(texts.kernel.as_bytes())), texts: &texts.said(), chance: 1 }).await.map_err(|why| why.to_string())?;
    for (row, said) in [json!(["begin", texts.engine, texts.kits]), json!(["created", "new", "model"])].iter().enumerate() {
      sandbox.step(0.0, i64::try_from(row).unwrap_or_default(), said.to_string().as_bytes()).await.map_err(|why| why.to_string())?;
    }
    Ok(())
  }

  /// The events that bring an agent from the texts that it has to those of now, each with the name of its text. A kit that it took
  /// by itself stays, unless a person turned that one off or took it away.
  pub(crate) fn lacks(&self, has: &Texts) -> Vec<(String, Value)> {
    let kernel = self.texts.get(KERNEL).filter(|now| **now != has.kernel);
    // The engine comes again after another kernel, which it takes its verbs from.
    let engine = self.texts.get("").filter(|now| kernel.is_some() || **now != has.engine);
    let mut events: Vec<(String, Value)> = [(KERNEL, kernel), ("", engine)].into_iter().filter_map(|(name, now)| Some((name.to_owned(), event(name, now?, &Value::Null)))).collect();
    let gives = |(name, code, given): Run| (name.clone(), event(&name, &code, &given));
    for old in &has.kits {
      match self.config.wanted(&old.0).ok().and_then(|kit| self.run(kit)) {
        Some(run) if run == *old => {}
        Some(run) => events.push(gives(run)),
        None => events.push((old.0.clone(), json!(["kit", old.0, null]))),
      }
    }
    events.extend(self.config.running().filter(|kit| has.of_kit(&kit.name).is_none()).filter_map(|kit| self.run(kit)).map(gives));
    events
  }
}
