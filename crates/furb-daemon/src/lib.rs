//! The daemon: it owns each session of a person on a machine.
//!
//! One loop takes what happened, one thing after the other, and [`core`] says what follows. All that takes time has a thread of its own: the Python of a session
//! with its log in [`work`], commands and replies in [`jobs`], what a face wants to read in [`looks`], and the faces themselves. So nobody waits for anybody else.
//!
//! What must outlive a kill stands in the log of its session before anything follows from it. A start opens each session that was at work, and begins its open
//! calls again: a command or a reply that still runs is found by its folder, and none runs twice.

use crate::{core::{Act, Core, Happened, Whom}, faces::Mouth, site::Site, work::Stepped};
use furb_machine::{Fault, Result, end_holder, files::there, held, job, now, opens_many, sign, zone};
use furb_protocol::{Hello, Place, Told, What};
use rustix::process::setsid;
use std::{collections::BTreeMap, env, fs, os::unix::{fs::{MetadataExt as _, PermissionsExt as _}, net::UnixListener}, panic::{AssertUnwindSafe, catch_unwind}, sync::{Arc, Mutex, PoisonError, mpsc::{self, RecvTimeoutError, Sender}}, thread, time::Duration};

mod before;
mod core;
mod faces;
mod jobs;
mod kits;
mod login;
mod looks;
mod paths;
mod settings;
mod site;
mod solo;
mod stand;
mod tidy;
mod view;
mod work;

pub use solo::Solo;

/// A furb that served for so long is good enough to come back to.
const GOOD: Duration = Duration::from_secs(10);
/// So many seconds the loop sleeps at most before it looks whether its home still stands.
const LOOKS: f64 = 20.0;

type Work = Box<dyn FnOnce() + Send>;

/// Threads that share one line of work.
fn pool(name: &str, many: usize) -> Result<Sender<Work>> {
  let (gives, takes) = mpsc::channel::<Work>();
  let takes = Arc::new(Mutex::new(takes));
  for _ in 0..many {
    let takes = Arc::clone(&takes);
    thread::Builder::new().name(name.to_owned()).spawn(move || loop {
      let work = takes.lock().unwrap_or_else(PoisonError::into_inner).recv();
      let Ok(work) = work else { break };
      work();
    })?;
  }
  Ok(gives)
}

/// Serves until [`furb_protocol::What::Restart`] or a kill. It gives nothing back when another daemon serves this home already.
pub fn serve(place: Place) -> Result<()> {
  let Place { home, root, program, interpreter, cache } = place;
  fs::create_dir_all(&home.0).map_err(Fault::at(&home.0))?;
  fs::set_permissions(&home.0, fs::Permissions::from_mode(0o700)).map_err(Fault::at(&home.0))?;
  let Some(lock) = held(&home.lock()).map_err(Fault::at(home.lock()))? else { return Ok(()) };
  sign(&lock)?;
  let (own, at) = (lock.metadata()?, home.lock());
  // The terminal in which somebody began it can close, and the shell of `Site::path` has to have none.
  let _own = setsid();
  opens_many()?;
  job::reap()?;
  let owner = format!("@{}", env::var("USER").unwrap_or_else(|_| "owner".to_owned()));
  let hello = Hello { you: owner.clone(), owner: true, build: env!("CARGO_PKG_VERSION").to_owned(), root: root.clone(), home: env::home_dir().unwrap_or_default(), now: now(), zone: zone(now()) };
  let (socket, own_program, was) = (home.socket(), program.clone(), before::stamp(&program));
  let site = Arc::new(Site::new(home, root, program, (&interpreter, cache))?);
  site.sweep()?;
  if let Some(why) = env::var("FURB_WHY").ok().filter(|why| !why.is_empty()) {
    site.tells(format!("The furb of now does not start: {why}. So the one of before serves, until `furb restart` tries the other one again"));
  }
  let (sessions, projects, people) = {
    let index = site.index()?;
    (index.all()?, index.projects()?, index.people()?)
  };
  let seen = site.watch(&[], &projects, false);
  let mut core = Core::new(hello, sessions, projects, people, seen);
  // The old socket goes once this one can serve, and nobody else can: the lock says so.
  if socket.exists() {
    fs::remove_file(&socket).map_err(Fault::at(&socket))?;
  }
  let listener = UnixListener::bind(&socket).map_err(Fault::at(&socket))?;
  let (says, hears) = mpsc::channel::<Happened>();
  let (joins, joined) = mpsc::channel();
  thread::Builder::new().name("door".to_owned()).spawn({
    let says = says.clone();
    move || faces::listen(&listener, &owner, &says, &joins)
  })?;
  // The shell of the person can take a second to say its folders, so it is asked before the first command waits for that.
  thread::Builder::new().name("path".to_owned()).spawn({
    let site = Arc::clone(&site);
    move || site.path().len()
  })?;
  thread::Builder::new().name("before".to_owned()).spawn({
    let site = Arc::clone(&site);
    move || {
      thread::sleep(GOOD);
      if let Err(why) = before::keeps(&site.home.0, &site.own, &site.program, &interpreter) {
        site.tells(format!("No furb of before could be kept: {why}"));
      }
      if let Err(why) = tidy::cache(&site.cache) {
        note(&format!("what is old in the cache could not be taken away: {why}"));
      }
    }
  })?;
  let cores = thread::available_parallelism().map_or(4, usize::from);
  let shell = Shell { site, says, steps: pool("step", cores.saturating_sub(2).max(2))?, reads: pool("look", 4)?, asks: pool("ask", 8)?, spares: pool("spare", 1)?, logins: Arc::default() };
  let (mut mouths, mut newer) = (BTreeMap::<u64, Mouth>::new(), None);
  loop {
    for act in core.acts() {
      match act {
        Act::Tell { face, told } => {
          mouths.extend(joined.try_iter());
          if let Some(mouth) = mouths.get(&face) {
            mouth.say(&told);
          }
        }
        Act::Notes { face, who } => {
          let notes = shell.site.index()?.notes(&who)?;
          mouths.extend(joined.try_iter());
          if let Some(mouth) = mouths.get(&face) {
            mouth.say(&Told::Notes(notes));
          }
        }
        Act::End => return Ok(()),
        act => shell.does(act)?,
      }
    }
    // Nobody can reach a daemon whose home was deleted. The supervisor of each command ends it by the same sign.
    if !fs::metadata(&at).is_ok_and(|now| (now.dev(), now.ino()) == (own.dev(), own.ino())) {
      return Ok(());
    }
    // A build that is being written changes again within a second.
    let is = before::stamp(&own_program).filter(|is| Some(*is) != was && is.1.elapsed().is_ok_and(|since| since.as_secs() > 1));
    if is.is_some() && is != newer {
      newer = is;
      core.happens(Happened::Newer(is.map_or_default(|is| format!("{:?}", is.1))), now());
      continue;
    }
    let wait = core.next(now()).map_or(LOOKS, |at| (at - now()).clamp(0.0, LOOKS));
    let happened = match hears.recv_timeout(Duration::from_secs_f64(wait)) {
      Ok(happened) => happened,
      Err(RecvTimeoutError::Timeout) => Happened::Tick,
      Err(RecvTimeoutError::Disconnected) => return Ok(()),
    };
    if let Happened::Left { face } = &happened {
      mouths.remove(face);
      shell.logins.leaves(*face);
    }
    core.happens(happened, now());
  }
}

/// Repairs what can keep furb from starting, and gives a line for each thing that it did. It ends the daemon, and what that began goes on.
pub fn repair(place: Place) -> Result<Vec<String>> {
  let Place { home, root, program, interpreter, cache } = place;
  let mut told = Vec::new();
  let lock = loop {
    if let Some(lock) = held(&home.lock()).map_err(Fault::at(home.lock()))? {
      break lock;
    }
    if end_holder(&home.lock()).map_err(Fault::at(home.lock()))? {
      told.push("The daemon that ran was ended. Commands and replies go on".to_owned());
    }
    thread::sleep(Duration::from_millis(50));
  };
  // What furb compiled once it can compile again.
  there(fs::remove_dir_all(&cache)).map_err(Fault::at(&cache))?;
  let site = Site::new(home, root, program, (&interpreter, cache))?;
  let folders = site.home.0.join("sessions");
  for one in fs::read_dir(&folders).map_err(Fault::at(&folders))? {
    let path = one?.path();
    let Some(id) = path.file_name().and_then(|name| name.to_str()).filter(|name| !name.contains(' ')) else { continue };
    if let Some(why) = path.join("log").exists().then(|| work::damage(&path.join("log"))).flatten() {
      work::lost(&site, id, 0, &why)?;
      told.push(format!("The log of {id} was damaged: {why}. {}", if path.join("log").exists() { "Its second copy stands in its place" } else { "It had no second copy, so it begins anew" }));
    }
    there(fs::remove_file(path.join("heap"))).map_err(Fault::at(&path))?;
  }
  let again = site.index()?.forgives()?;
  if again > 0 {
    told.push(format!("{again} that stood aside may open again"));
  }
  told.extend(site.faults());
  drop(lock);
  Ok(told)
}

/// What does the acts.
struct Shell {
  site: Arc<Site>,
  says: Sender<Happened>,
  steps: Sender<Work>,
  /// What waits for the disk alone.
  reads: Sender<Work>,
  /// What waits for a program of a kit.
  asks: Sender<Work>,
  /// Second copies, one after the other.
  spares: Sender<Work>,
  logins: Arc<login::Logins>,
}

impl Shell {
  fn does(&self, act: Act) -> Result<()> {
    let (site, says) = (Arc::clone(&self.site), self.says.clone());
    let gone = |_| Fault("a thread of the daemon is gone".to_owned());
    // With no loop left nobody hears it, and the next daemon asks the log.
    let say = move |happened| drop(says.send(happened));
    if looks::reads(&act) {
      let pool = if matches!(&act, Act::Offers) || matches!(&act, Act::Look { line, .. } if matches!(line.what, What::Models | What::Look { .. })) { &self.asks } else { &self.reads };
      return pool.send(Box::new(move || match act {
        Act::Open { face, info, after, most, row, commands } => {
          let (page, commands) = looks::opened(&site, &info, after, most, row, commands);
          say(Happened::Opened { face, id: info.id, page, commands });
        }
        Act::Look { whom, line, of } => {
          let looks = matches!((&whom, &line.what), (Whom::Face(_), What::Models));
          say(Happened::Answered { whom, told: looks::look(&site, &line, &of) });
          if looks {
            // A view of them that stays open asks again and again, and has the accounts of that moment too.
            say(Happened::Accounts(site.renewed(9.0).accounts));
          }
          if matches!(line.what, What::Set { .. }) {
            say(Happened::Due);
          }
        }
        Act::Watch { all, projects, anew } => {
          if let Some(seen) = site.watch(&all, &projects, anew) {
            say(Happened::Watched(Box::new(seen)));
          }
        }
        Act::Settings(info) => say(Happened::Settings { id: info.id.clone(), settings: looks::settings(&site, &info) }),
        Act::Offers => say(Happened::Accounts(site.renewed(0.0).accounts)),
        _ => {}
      })).map_err(gone);
    }
    match act {
      Act::Step { info, stand, body, came } => self.steps.send(Box::new(move || {
        let id = info.id.clone();
        let before = stand.clone();
        // One session whose step breaks furb itself is set aside, and all others go on.
        let done = catch_unwind(AssertUnwindSafe(|| work::step(&site, &info, body.map(|body| *body), stand, came, now())));
        let (body, stepped) = done.unwrap_or_else(|_| (None, Stepped { stand: before, halted: Some("furb itself failed at it".to_owned()), ..Stepped::default() }));
        say(Happened::Stepped { id, body: body.map(Box::new), stepped: Box::new(stepped) });
      })).map_err(gone),
      Act::Rest { info, stand, body } => self.steps.send(Box::new(move || {
        if let Err(why) = work::rest(&site, &info, *body, &stand) {
          note(&format!("{} could not be laid to rest: {why}", info.id));
        }
        say(Happened::Rested { id: info.id });
      })).map_err(gone),
      Act::Start { info, row, model } => Ok(jobs::Job { site, info, row, model, says: self.says.clone() }.start()?),
      Act::Stop { id, name, anew } => Ok(jobs::stop(&site, &id, &name, anew.as_deref())?),
      Act::Remove { info, whom, key } => Ok(thread::Builder::new().name("remove".to_owned()).spawn(move || {
        say(Happened::Answered { whom, told: match site.remove(&info) {
          Ok(()) => Told::Kept { key, row: 0 },
          Err(why) => Told::Refused { key, why: why.0 },
        } });
      }).map(drop)?),
      Act::Hold { id, name, on } => self.steps.send(Box::new(move || {
        if let Err(why) = job::hold(&jobs::place(&site, &id, &name), on) {
          note(&format!("{name} of {id} could not be held: {why}"));
        }
      })).map_err(gone),
      Act::Begin { whom, key, mut info, copy } => self.steps.send(Box::new(move || {
        let (of, made) = (copy.is_some(), site.begin(&mut info, copy));
        say(match made {
          Ok(project) => Happened::Begun { whom, key, info, project, copy: of },
          Err(why) => Happened::Answered { whom, told: Told::Refused { key, why: why.0 } },
        });
      })).map_err(gone),
      Act::Login { face, key, service, name } => {
        let logins = Arc::clone(&self.logins);
        Ok(thread::Builder::new().name("login".to_owned()).spawn(move || logins.runs(&site, &(face, key), (&service, &name), &say)).map(drop)?)
      }
      Act::Types { face, key, of, text } => {
        say(self.logins.types((face, key), &of, &text));
        Ok(())
      }
      Act::Spare(id) => self.spares.send(Box::new(move || {
        if let Err(why) = site.spares(&id) {
          site.tells(format!("{id} has no new second copy: {why}"));
        }
      })).map_err(gone),
      Act::Tidy { info, stand, over } => self.spares.send(Box::new(move || {
        match tidy::session(&site, &info, &stand, over) {
          Ok(new) if new.is_empty() => {}
          Ok(new) => {
            let text = format!("Nobody used these in your $TMPDIR for 7 days, so they go tomorrow: {}. `touch` what you still need", new.join(", "));
            say(Happened::Came { id: info.id.clone(), came: work::Came::tells(&text) });
          }
          Err(why) => note(&format!("what {} left could not be taken away: {why}", info.id)),
        }
        if over {
          say(Happened::Rested { id: info.id });
        }
      })).map_err(gone),
      Act::Put(info) => site.index()?.put(&info),
      Act::Note { who, name, value } => site.index()?.note(&who, &name, &value),
      Act::Allow { who, project, may } => site.index()?.allow(&who, &project, may),
      Act::Tell { .. } | Act::End | Act::Look { .. } | Act::Open { .. } | Act::Watch { .. } | Act::Notes { .. } | Act::Settings(_) | Act::Offers => Ok(()),
    }
  }
}

/// Writes a line for who repairs furb.
#[expect(clippy::print_stderr, reason = "stderr of the daemon is its file of faults")]
fn note(text: &str) { eprintln!("{:.0} {text}", now()) }
