//! What a session has running outside: commands, replies and files. Each has a thread that waits for it and says what comes of it.

use crate::{core::Happened, site::{Info, Site}, work::Came};
use compio::runtime::Runtime;
use furb_log::{Entry, Log, Result};
use furb_machine::{Fault, files::{self, Basis, Places, digest}, job::{self, End, How, Output, Spec, Supervisor, Tail}};
use furb_protocol::Stuck;
use futures_util::{FutureExt as _, pin_mut, select};
use serde_json::{Value, json};
use std::{env, fs, path::PathBuf, sync::{Arc, mpsc::Sender}, thread, time::Duration};

/// One call at work.
pub(crate) struct Job {
  pub(crate) site: Arc<Site>,
  pub(crate) info: Info,
  pub(crate) row: i64,
  pub(crate) says: Sender<Happened>,
}

pub(crate) fn place(site: &Site, id: &str, name: &str) -> PathBuf { site.folder(id).join("jobs").join(name) }

impl Job {
  /// Does it on a thread of its own.
  pub(crate) fn start(self) -> std::io::Result<()> { thread::Builder::new().name("job".to_owned()).stack_size(1 << 20).spawn(move || self.run()).map(drop) }

  fn say(&self, came: Value) { self.tell(Happened::Came { id: self.info.id.clone(), came: Came::new(came) }); }

  #[expect(clippy::let_underscore_must_use, reason = "with no daemon left, nobody hears it, and the next one asks again")]
  fn tell(&self, happened: Happened) { let _ = self.says.send(happened); }

  fn run(&self) {
    let entry = Log::reads(&self.site.folder(&self.info.id).join("log")).and_then(|log| Ok((log.entry(self.row)?.ok_or_else(|| Fault(format!("no row {}", self.row)))?, log)));
    let (name, got) = match entry {
      Err(why) => (String::new(), Err(why)),
      Ok((entry, log)) => (entry.name(), match entry.kind() {
        "bash" => self.bash(&entry),
        "read" => self.read(&entry),
        "write" => self.write(&entry),
        "reply" => self.reply(&entry, &log),
        kind => Err(Fault(format!("nothing here knows the call {kind}"))),
      }),
    };
    self.say(match got {
      Ok(value) => json!(["done", name, value, null]),
      Err(why) => json!(["done", name, null, why.0]),
    });
  }

  fn places(&self) -> Places {
    Places { folder: self.info.folder.clone(), home: env::home_dir().unwrap_or_default(), furb: self.site.root.clone(), kept: self.site.home.0.clone(), own: Some(self.site.folder(&self.info.id).join("tmp")) }
  }

  fn env(&self) -> Vec<(String, String)> {
    let folder = self.site.folder(&self.info.id);
    [("FURB_HOME", self.site.home.0.clone()), ("FURB_SESSION", self.info.id.clone().into()), ("FURB_PROJECT", self.site.private(&self.info.project)), ("FURB", self.site.program.clone()), ("TMPDIR", folder.join("tmp"))]
      .into_iter().map(|(name, value)| (name.to_owned(), value.display().to_string())).collect()
  }

  fn bash(&self, call: &Entry) -> Result<Value> {
    let folder = place(&self.site, &self.info.id, &call.name());
    let program = ["bash", "-o", "pipefail", "-c", call.text(1)].map(str::to_owned).to_vec();
    let spec = Spec { program, cwd: self.places().real(".", call.text(4)), env: self.env(), timeout: call.said.get(3).and_then(Value::as_f64), memory: Some(0.5), apart: false };
    job::make(&folder, &spec, &[("stdin", call.text(2).as_bytes())]).map_err(Fault::at(&folder))?;
    let mut tail = None;
    let mut from = 0;
    let end = self.watch(&folder, Duration::from_millis(200), || {
      let path = folder.join("out");
      tail = tail.take().or_else(|| Tail::open(&path));
      let Some(tail) = tail.as_mut() else { return true };
      tail.look();
      while let Some((text, next)) = tail.more(from) {
        self.tell(Happened::Grows { id: self.info.id.clone(), name: call.name(), thinks: false, from, text });
        from = next;
      }
      true
    })?;
    judged(call, end.ok_or_else(|| Fault("nobody waited for it".to_owned()))?, &folder)
  }

  /// Runs a job to its end, and looks again and again at what it writes, until `look` says that this is enough.
  fn watch(&self, folder: &std::path::Path, every: Duration, mut look: impl FnMut() -> bool) -> Result<Option<End>> {
    let supervisor = Supervisor(self.site.program.clone());
    Runtime::new()?.block_on(async {
      let run = job::run(folder, &supervisor).fuse();
      pin_mut!(run);
      loop {
        let wait = compio::time::sleep(every).fuse();
        pin_mut!(wait);
        select! {
          end = run => {
            look();
            return end.map(Some).map_err(Fault);
          }
          () = wait => if !look() {
            return Ok(None);
          },
        }
      }
    })
  }

  fn read(&self, call: &Entry) -> Result<Value> {
    if let Some(code) = call.said.get(3).and_then(Value::as_str) {
      return Ok(json!([call.text(1), code]));
    }
    let got = files::read(&self.places(), call.text(1), call.text(2)).map_err(Fault)?;
    Ok(json!([call.text(1), got.value]))
  }

  fn write(&self, call: &Entry) -> Result<Value> {
    let (path, text, before) = (call.text(1), call.text(2), call.text(4));
    let real = self.places().real(call.text(3), path);
    let mark = format!("{}.{}", self.info.id.get(..8).unwrap_or(&self.info.id), call.name());
    let (old, new) = (digest(before.as_bytes()), digest(text.as_bytes()));
    if !files::stands(&real, Some(&old), &new, &mark).unwrap_or(false) {
      if let Some(folder) = real.parent() {
        fs::create_dir_all(folder).map_err(Fault::at(folder))?;
      }
      let basis = if real.exists() { Basis::Made(old) } else { Basis::Seen(None) };
      files::plan(real, path, text.to_owned(), &basis).and_then(|change| change.make(&mark, || false)).map_err(Fault)?;
    }
    Ok(json!([path, text]))
  }

  /// Asks a model by the program of a kit, which writes one JSON object to a line. `kits/PROVIDER.md` says what they hold.
  fn reply(&self, call: &Entry, log: &Log) -> Result<Value> {
    let (name, model) = (call.name(), call.text(1));
    let folder = place(&self.site, &self.info.id, &name);
    if !folder.exists() {
      let (kit, program, settings) = self.site.provider(&self.info, model)?;
      let born = log.born(call.row)?.ok_or_else(|| Fault("its log has no begin".to_owned()))?;
      let ask = json!({"agent": self.info.id, "model": model, "system": log.text(born.text(2))?, "history": log.sent(call.row)?, "settings": settings, "images": self.site.home.0.join("images")});
      let program = ["python3", "-B", &kit.join(program).display().to_string()].map(str::to_owned).to_vec();
      let spec = Spec { program, cwd: folder.clone(), env: self.env(), timeout: None, memory: Some(0.5), apart: true };
      job::make(&folder, &spec, &[("ask.json", &serde_json::to_vec(&ask)?)]).map_err(Fault::at(&folder))?;
    }
    // After a start of the daemon the program may have written more than its agent heard.
    let mut heard = log.wrote(&name)?.len();
    let (mut at, mut used, mut done, mut tail, mut rest) = (0, Value::Null, None, None, String::new());
    let end = self.watch(&folder, Duration::from_millis(30), || {
      let path = folder.join("out");
      tail = tail.take().or_else(|| Tail::open(&path));
      let Some(tail) = tail.as_mut() else { return true };
      tail.look();
      let (mut text, mut thinks) = (String::new(), String::new());
      while let Some((more, next)) = tail.more(at) {
        at = next;
        rest.push_str(&more);
      }
      while let Some((line, _)) = rest.split_once('\n') {
        let said: Value = serde_json::from_str(line).unwrap_or(Value::Null);
        rest.drain(..=line.len());
        if let Some(more) = said.get("text").and_then(Value::as_str) {
          let skip = heard.min(more.len());
          heard -= skip;
          text.push_str(more.get(skip..).unwrap_or_default());
        }
        thinks.extend(said.get("thinks").and_then(Value::as_str));
        if let Some(why) = said.get("waits").and_then(Value::as_str) {
          let stuck = (!why.is_empty()).then(|| Stuck { why: why.to_owned(), until: said.get("until").and_then(Value::as_f64), tries: 0 });
          self.tell(Happened::Stuck { id: self.info.id.clone(), name: name.clone(), stuck });
        }
        used = said.get("used").cloned().unwrap_or(used.take());
        done = said.get("done").and_then(Value::as_str).map(str::to_owned).or(done.take());
      }
      if !thinks.is_empty() {
        self.tell(Happened::Grows { id: self.info.id.clone(), name: name.clone(), thinks: true, from: 0, text: thinks });
      }
      if !text.is_empty() {
        self.say(json!(["wrote", name, text]));
      }
      done.is_none()
    })?;
    match (done, end) {
      (Some(why), _) if why.is_empty() => Ok(used),
      (Some(why), _) => Err(Fault(why)),
      (None, end) => {
        let told = fs::read_to_string(folder.join("err")).unwrap_or_default();
        let why = if end.is_some_and(|end| end.how == How::Stopped) { "it was stopped".to_owned() } else { format!("cut: the program that asks the model ended with no word. {}", told.trim()) };
        Err(Fault(why))
      }
    }
  }
}

/// A search that finds nothing ends with 1, and that is no failure.
fn unfound(command: &str, code: i32, out: &str) -> bool {
  let last = command.rsplit(['|', ';', '&', '\n']).next().unwrap_or_default().trim();
  code == 1 && out.trim().is_empty() && ["grep", "egrep", "rg", "git grep", "pgrep"].iter().any(|one| last.split_once(' ').is_some_and(|_| last.starts_with(&format!("{one} "))))
}

/// What the end of a command gives its program, or why it raises there.
fn judged(call: &Entry, end: End, folder: &std::path::Path) -> Result<Value> {
  let command = call.text(1);
  // Its own program set this limit, so it may go on, with the code by which the command `timeout` says the same.
  let code = if end.how == How::Late { 124 } else { end.code.get() };
  let place = folder.join("out");
  let Output { text: mut out, cut } = job::output(&place);
  if cut {
    out.push_str(&format!("\n[This holds both ends. All of it stands in {}]", place.display()));
  }
  if end.left {
    out.push_str("\n[A part of it still runs after its end]");
  }
  let why = match end.how {
    How::Ended | How::Failed | How::Late => {
      let fine = call.said.get(5).is_none_or(|ok| ok.as_array().is_none_or(|ok| ok.iter().any(|one| one.as_i64() == Some(i64::from(code)))));
      if fine || code == 141 || unfound(command, code, &out) {
        let head: String = command.chars().take(80).collect();
        return Ok(json!([if code == 0 { format!("$ {head}") } else { format!("$ {head}, exit {code}") }, out, code]));
      }
      let half = 4000;
      let short = if out.len() <= 2 * half { out } else { format!("{}\n[..]\n{}", out.get(..out.floor_char_boundary(half)).unwrap_or_default(), out.get(out.ceil_char_boundary(out.len() - half)..).unwrap_or_default()) };
      return Err(Fault(format!("exit {code}: {}\n{short}", command.chars().take(200).collect::<String>())));
    }
    How::Full => "it was ended, since it wrote more than 1 GB or left the disk with no room. Let it write less",
    How::Memory => "it was ended for the memory that it held, as its last line says. Let it do less at once",
    How::Lost => "the process that kept it was killed from outside, so nobody has its exit code. It runs no more. Look what of it was done before you run it again",
    How::Stopped => "it was stopped",
  };
  Err(Fault(format!("{why}. It wrote:\n{out}")))
}
