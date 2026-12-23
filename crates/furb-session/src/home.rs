//! home: what all agents of a folder run on: the interpreter, the settings, and one text of the kernel, of the engine and of each kit. A change of
//! any of them makes a new one, and [`Home::lacks`] says what brings an agent there.
use furb_agent::Interpreter;
use furb_config::{Config, KERNEL, Kit, Run, Shipped, Texts, event};
use furb_machine::files::Places;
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

impl Home {
  pub(crate) fn snapshots(&self) -> PathBuf {
    self.shipped.home.join("snapshots")
  }

  /// A kit as an agent on this model runs it, unless it has no text that runs.
  pub(crate) fn run(&self, kit: &Kit, model: &str) -> Option<Run> {
    Some((kit.name.clone(), self.texts.get(&kit.name)?.clone(), self.config.given(kit, model)))
  }

  /// What a new agent on this model runs.
  pub(crate) fn all(&self, model: &str) -> Texts {
    let [kernel, engine] = [KERNEL, ""].map(|name| self.texts.get(name).cloned().unwrap_or_default());
    Texts { kernel, engine, kits: self.config.running().filter_map(|kit| self.run(kit, model)).collect() }
  }

  /// The events that bring an agent on this model from the texts that it has to those of now, each with the name of its text. A kit that it took
  /// by itself stays, unless a person turned that one off or took it away.
  pub(crate) fn lacks(&self, model: &str, has: &Texts) -> Vec<(String, Value)> {
    let kernel = self.texts.get(KERNEL).filter(|now| **now != has.kernel);
    // The engine comes again after another kernel, which it takes its verbs from.
    let engine = self.texts.get("").filter(|now| kernel.is_some() || **now != has.engine);
    let mut events: Vec<(String, Value)> = [(KERNEL, kernel), ("", engine)].into_iter().filter_map(|(name, now)| Some((name.to_owned(), event(name, now?, &Value::Null)))).collect();
    let gives = |(name, code, given): Run| (name.clone(), event(&name, &code, &given));
    for old in &has.kits {
      match self.config.wanted(&old.0).ok().and_then(|kit| self.run(kit, model)) {
        Some(run) if run == *old => {}
        Some(run) => events.push(gives(run)),
        None => events.push((old.0.clone(), json!(["kit", old.0, null]))),
      }
    }
    events.extend(self.config.running().filter(|kit| has.of_kit(&kit.name).is_none()).filter_map(|kit| self.run(kit, model)).map(gives));
    events
  }
}
