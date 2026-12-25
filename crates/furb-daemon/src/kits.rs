//! What a kit does outside of any agent: its functions in `look.py`, its program for a window, and the models that its program knows.

use crate::site::{Info, Site};
use furb_machine::{Fault, Result, now};
use furb_protocol::{Account, Kit, Model};
use rustix::process::{Pid, Signal, kill_process_group};
use serde_json::{Value, json};
use std::{collections::BTreeSet, fs, io::{Read, Write as _}, os::unix::process::CommandExt as _, path::Path, process::{Command, Stdio}, sync::{PoisonError, mpsc::{self, Receiver}}, thread, time::{Duration, Instant}};

/// Calls a function of the `look.py` in a folder. What this prints itself goes before the last line, so it does no harm.
const LOOK: &str = "import json, sys; folder, name, words = json.load(sys.stdin); sys.path.insert(0, folder); import look; print('\\n' + json.dumps(getattr(look, name)(*words)))";

/// All that the providers offer.
#[derive(Clone, Debug, Default)]
pub(crate) struct Offers {
  /// The model of a person who chose none.
  pub(crate) first: String,
  pub(crate) models: Vec<Model>,
  pub(crate) accounts: Vec<Account>,
}

/// Runs a program to its end for what it wrote. Past its time all that it began ends with it.
pub(crate) fn runs(program: &mut Command, stdin: &str, most: Duration) -> Result<String> {
  let mut child = program.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).process_group(0).spawn()?;
  let (gives, out, err) = (child.stdin.take(), child.stdout.take().map(reads), child.stderr.take().map(reads));
  if let Some(mut gives) = gives {
    // One that ends before it read all of it says by its end what is wrong.
    let _whole = gives.write_all(stdin.as_bytes());
  }
  let begun = Instant::now();
  let end = loop {
    match child.try_wait()? {
      Some(end) => break end,
      None if begun.elapsed() > most => {
        let _gone = kill_process_group(Pid::from_child(&child), Signal::KILL);
        child.wait()?;
        return Err(Fault(format!("it had no end after {} seconds, so it was stopped", most.as_secs())));
      }
      None => thread::sleep(Duration::from_millis(3)),
    }
  };
  // A process that it left behind can hold its output open for ever.
  let text = |stream: Option<Receiver<String>>| stream.and_then(|stream| stream.recv_timeout(Duration::from_secs(1)).ok()).unwrap_or_default();
  if end.success() { Ok(text(out)) } else { Err(Fault(reason(&text(err)))) }
}

fn reads(mut stream: impl Read + Send + 'static) -> Receiver<String> {
  let (gives, takes) = mpsc::channel();
  thread::spawn(move || {
    let mut all = Vec::new();
    drop(stream.read_to_end(&mut all));
    drop(gives.send(String::from_utf8_lossy(&all).into_owned()));
  });
  takes
}

/// Why a program of Python failed: the words that it left with, or its error and the line of the kit where it rose.
fn reason(told: &str) -> String {
  let Some((_, trace)) = told.rsplit_once("Traceback (most recent call last):") else { return told.trim().get(told.trim().ceil_char_boundary(told.trim().len().saturating_sub(2000))..).unwrap_or_default().to_owned() };
  let place = trace.lines().rev().find_map(|line| {
    let (path, rest) = line.trim().strip_prefix("File \"")?.split_once("\", line ")?;
    Some(format!(" ({}:{})", Path::new(path).file_name()?.to_str()?, rest.split(',').next()?))
  });
  let why: Vec<&str> = trace.lines().skip(1).filter(|line| !line.starts_with(' ')).collect();
  format!("{}{}", why.join("\n").trim(), place.unwrap_or_default())
}

impl Site {
  /// Calls a function of the `look.py` of a kit, in the folder where the agent of a session works.
  pub(crate) fn look(&self, info: &Info, cwd: &Path, kit: &str, name: &str, words: &[Value]) -> Result<Value> {
    let counts = self.counts(info);
    let (folder, _) = counts.kits.get(kit).ok_or_else(|| Fault(format!("no kit is named {kit}")))?;
    if !folder.join("look.py").exists() {
      return Err(Fault(format!("the kit {kit} has no look.py")));
    }
    let mut program = Command::new("python3");
    program.args(["-B", "-c", LOOK]).envs(self.env(info)).current_dir(if cwd.is_dir() { cwd } else { &self.home.0 });
    let out = runs(&mut program, &json!([folder, name, words]).to_string(), Duration::from_secs(10)).map_err(|why| Fault(if why.0.is_empty() { format!("{name} of the kit {kit} failed with no word") } else { why.0 }))?;
    Ok(serde_json::from_str(out.trim_end().rsplit('\n').next().unwrap_or_default())?)
  }

  /// Each kit as a face needs it, for a person and for the sessions that somebody uses. One that is on in any of them has its window.
  pub(crate) fn kits(&self, infos: &[Info]) -> Vec<Kit> {
    let mut all = Vec::<Kit>::new();
    let mut seen = BTreeSet::new();
    for info in [&Info::default()].into_iter().chain(infos.iter().filter(|info| seen.insert(&info.project))) {
      let counts = self.counts(info);
      for (name, (folder, kit)) in &counts.kits {
        let text = |key: &str| kit.get(key).and_then(Value::as_str).unwrap_or_default().to_owned();
        let on = counts.on(name, &BTreeSet::new());
        let old = all.iter().position(|one| one.name == *name);
        if let Some(one) = old.and_then(|at| all.get_mut(at)).filter(|one| on && !one.on) {
          (one.on, one.settings) = (true, counts.joined.kit(name, kit));
        } else if old.is_none() {
          let window = fs::read_to_string(folder.join("window.py")).unwrap_or_default();
          all.push(Kit { name: name.clone(), title: text("title"), about: text("about"), on, window, settings: counts.joined.kit(name, kit), folder: folder.clone() });
        }
      }
    }
    all
  }

  /// What the programs that ask models offered last. Who asks before they answered for the settings of now waits for them.
  pub(crate) fn offers(&self) -> Offers {
    let kept = self.offers.lock().unwrap_or_else(PoisonError::into_inner).clone();
    kept.filter(|(_, version, _)| *version == self.version()).map_or_else(|| self.renewed(0.0), |(.., offers)| offers)
  }

  /// Asks them again, unless they answered within so many seconds. Those who come at one moment wait for one answer.
  pub(crate) fn renewed(&self, within: f64) -> Offers {
    let come = now() - within;
    let _one = self.asking.lock().unwrap_or_else(PoisonError::into_inner);
    if let Some((_, _, offers)) = self.offers.lock().unwrap_or_else(PoisonError::into_inner).clone().filter(|(at, version, _)| *at >= come && *version == self.version()) {
      return offers;
    }
    let (at, version, counts) = (now(), self.version(), self.counts(&Info::default()));
    let told: Vec<_> = thread::scope(|all| {
      #[expect(clippy::needless_collect, reason = "all of them run before the first one is waited for")]
      let asked: Vec<_> = counts.kits.iter().filter(|(name, _)| counts.on(name, &BTreeSet::new())).filter_map(|(name, (folder, kit))| {
        let program = folder.join(kit.get("provider")?.get("program")?.as_str()?);
        let given = json!({"settings": counts.joined.kit(name, kit)}).to_string();
        Some((name, kit, all.spawn(move || {
          let mut ask = Command::new("python3");
          ask.arg("-B").arg(program).arg("models").envs(self.env(&Info::default())).current_dir(&self.home.0);
          runs(&mut ask, &given, Duration::from_secs(20)).and_then(|out| Ok(serde_json::from_str::<Value>(&out)?))
        })))
      }).collect();
      asked.into_iter().map(|(name, kit, told)| (name, kit, told.join().unwrap_or_else(|_| Err(Fault("furb itself failed at it".to_owned()))))).collect()
    });
    let mut all = Offers::default();
    for (name, kit, told) in told {
      match told {
        Ok(told) => offered(&mut all, name, kit, &told),
        Err(why) => all.accounts.push(Account { name: name.clone(), kit: name.clone(), why: why.0, ..Account::default() }),
      }
    }
    *self.offers.lock().unwrap_or_else(PoisonError::into_inner) = Some((at, version, all.clone()));
    all
  }
}

/// Takes in what one program offers, as `kits/PROVIDER.md` says it.
fn offered(all: &mut Offers, name: &str, kit: &Value, told: &Value) {
  let text = |of: &Value, key: &str| of.get(key).and_then(Value::as_str).unwrap_or_default().to_owned();
  let rest = kit.get("provider").and_then(|one| one.get("models")).and_then(Value::as_array).is_some_and(|all| all.iter().any(|one| one == "*"));
  if rest || all.first.is_empty() {
    all.first = text(told, "first");
  }
  for (model, one) in told.get("models").and_then(Value::as_object).into_iter().flatten() {
    let efforts = one.get("efforts").and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str).map(str::to_owned).collect();
    all.models.push(Model { name: model.clone(), kit: name.to_owned(), efforts, window: one.get("reads").and_then(Value::as_u64).unwrap_or(0), version: text(one, "model"), by: text(one, "by"), why: text(one, "why") });
  }
  for one in told.get("accounts").and_then(Value::as_array).into_iter().flatten() {
    let limits = one.get("limits").and_then(Value::as_object).into_iter().flatten().map(|(limit, both)| (limit.clone(), both.get(0).and_then(Value::as_f64).unwrap_or(0.0), both.get(1).and_then(Value::as_f64))).collect();
    all.accounts.push(Account { name: text(one, "name"), of: text(one, "of"), who: text(one, "who"), until: one.get("until").and_then(Value::as_f64), kit: name.to_owned(), limits, why: text(one, "why") });
  }
}
