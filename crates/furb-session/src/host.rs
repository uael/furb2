//! host: one thread serves all agents of a folder. Its loop takes one thing that ended at a time and brings it to whom it is for, so no lock and
//! no queue between threads stands on the way of a step. Each agent is a file and knows no other. What one says to another passes here, as the
//! line of a client.
use crate::{
  Fault, Result,
  client::{CALL, Client, One, receive, refused, text},
  call::Call,
  crash,
  build::Build,
  disk::{self, Held, Room},
  home::Home,
  look,
  paths::{self, Found, Listed},
  people::{People, account},
  pool::Pool,
  session::{setting, BORN, Session, Stand, Want, born_at, first, flows, named},
  work::{self, Done, Task, apart},
};
use compio::{net::{UnixListener, UnixStream}, time::{sleep, timeout}};
use furb_agent::Interpreter;
use furb_config::{Config, Shipped, TRUST, Wish, lists};
use furb_log::{Birth, Event, Log, Memory, Out, kind};
use furb_machine::{files::{Outcome, Places, digest, there}, now};
use furb_protocol::{ARCHIVED, Asked, Begin, Caller, End, Look, MAIN, May, Refused, Stage, Stands, What, Whom, Words};
use futures_util::{FutureExt as _, select_biased};
use rustix::net::sockopt::set_socket_send_buffer_size;
use serde_json::{Value, json, value::RawValue};
use std::{borrow::Cow, collections::{BTreeMap, VecDeque}, fs::{self, File}, future::pending, io, mem, os::unix::fs::{MetadataExt as _, PermissionsExt as _}, panic, path::{Path, PathBuf}, pin::pin, rc::Rc, sync::Arc, thread, time::Duration, vec::Drain};

mod change;
mod counts;
mod finds;
mod over;
mod stands;

pub(crate) use finds::Searches;
use finds::Search;

/// How often the files of the settings are looked at while somebody looks on or work runs, in seconds.
const LOOK: f64 = 0.5;
/// A process with nothing to do stays at least so many seconds.
const SOON: f64 = 5.0;
/// So long the first words of a person wait at most for the model that he knows.
const FIRST: Duration = Duration::from_secs(5);
/// So long at most the daemon of a run that is over still writes to those who are connected.
const LAST: Duration = Duration::from_secs(3);
/// Where the folder of an agent goes at once when it is deleted. No agent has a name with a dot.
const GONE: &str = ".gone";
/// Its name there when it never began: nobody heard it, so its own name is free again.
const UNBORN: &str = ".unborn";
/// Why a call of an agent cannot follow a session.
const ONCE: &str = "only a client that stays reads along or logs in, and a call of an agent gets one answer: read(\"agent://NAME\") gives the past of an agent";
/// The most bytes of a past that a window gets at once, but for one row that is longer.
const PAST: usize = 1 << 20;
/// So many letters of a label stand in the name of an agent, since a name is a folder and a disk takes 255 bytes.
const LABEL: usize = 60;
/// Each key of furb begins with one of these words, and one of an agent with its name.
const WORDS: [&str; 6] = ["ask", "clear", "done", "named", "stop", "wrote"];
/// So many bytes on their way to a client that does not read them now: a whole first page, with its frame.
const ROOM: usize = PAST + (PAST >> 3);
/// So many words that named nobody are remembered until a log holds them.
const WENT: usize = 256;
/// For so many programs of kits a client can wait at once.
const SHOWS: usize = 8;

/// What the loop waits for.
enum Job {
  /// Work for an agent.
  Of(Rc<str>, Task),
  /// Other texts are tried.
  Check(change::Try),
  /// Another furb is made ready, whose program this is.
  Ready(PathBuf),
  /// The log of an agent comes onto the disk up to this row, and then what waited for that goes on.
  Sync { agent: Rc<str>, log: PathBuf, row: i64, wants: Vec<Want> },
  Accept(Rc<UnixListener>),
  Receive { client: u64, stream: Rc<UnixStream>, rest: Vec<u8>, most: Option<Duration> },
  Send { client: u64, stream: Rc<UnixStream>, bytes: Vec<u8>, last: bool },
  Look { client: u64, key: String, places: Arc<Places>, config: Arc<Config>, look: Look },
  /// Asks whether the model of an agent that another one begins answers now. The line of that call waits for it.
  Begin { who: String, line: Value, places: Arc<Places>, config: Arc<Config>, model: String },
  /// Asks which model a person knows, whose first session this is.
  First { places: Arc<Places>, config: Arc<Config> },
  /// Runs the program of a kit that answers a question of a window.
  Show { asked: String, session: PathBuf, places: Arc<Places>, config: Arc<Config>, kit: String, said: Value },
  /// The files of a folder are read, with those that git does not know yet when it is `whole`.
  List { folder: PathBuf, whole: bool },
  /// A client seeks a name in a list, which `why` says is an old one. A call of an agent has none, and reads it.
  Seek { client: u64, search: Search, places: Arc<Places>, listed: Option<Arc<Listed>>, why: String },
  /// What is left of an agent that is gone leaves the disk.
  Clear(PathBuf),
  /// How the session stands at so many rows and open calls goes into this file.
  Stand(PathBuf, (i64, usize), Stands),
}

/// The end of a [`Job`], with all that it took along.
enum Came {
  Of(Rc<str>, Done),
  Checked(change::Tried),
  Ready(Outcome<()>),
  Synced { agent: Rc<str>, row: i64, wants: Vec<Want>, got: Outcome<Outcome<()>> },
  Client { socket: Rc<UnixListener>, stream: Option<UnixStream> },
  Heard { client: u64, lines: Option<(usize, Vec<u8>)> },
  Sent { client: u64, well: bool, bytes: Vec<u8> },
  Looked { client: u64, key: String, got: Outcome<(&'static str, Value)> },
  Shown { asked: String, value: Value },
  First(Outcome<()>),
  Begins { who: String, line: Value, answers: Outcome<String> },
  Listed { folder: PathBuf, whole: bool, got: Outcome<Listed> },
  Sought { client: u64, key: String, got: Outcome<Found> },
  Cleared,
  Stood((i64, usize), Outcome<()>),
}

/// What a client hears once no event of these waits: the agent of each, and its key.
struct Owed {
  client: u64,
  told: String,
  waits: Vec<(Rc<str>, String)>,
}

/// So many sandboxes are open at once, beside those that wait for nobody: more take more memory and bring nobody on sooner. After a start with 315
/// agents at work 32 places held 970 MB and the last one went on after 146 s. 12 held 604 MB and took 67 s, and a word was kept within 0.3 s.
const OPEN: usize = 12;
/// The open sandboxes together hold at most one of so many parts of what one command may hold, which is an eighth of the machine when nobody sets
/// another share. A new agent holds 25 MB and one of a long day 400, so their number alone bounds nothing.
const PARTS: f64 = 4.0;
/// The seconds for which one that is idle keeps its place, since to save it and to open it again costs more than that is worth.
const WARM: f64 = 0.5;
/// So many memories go to the disk at once. Each waits there for a full sync, so one after the other held up every agent that waits for a place.
const SAVES: usize = 4;
/// The seconds for which an idle agent keeps its place while nobody waits for one, since the next event opens it in a tenth of a second.
const STAYS: u64 = 10;

pub(crate) struct Host {
  folder: PathBuf,
  /// Where [`ARCHIVED`] stands while the session is put away.
  archived: PathBuf,
  home: Rc<Home>,
  running: change::Running,
  /// Which furb serves this.
  build: Build,
  agents: BTreeMap<String, Session>,
  clients: BTreeMap<u64, Client>,
  /// What kits are asked to show now, each with the clients that wait for it and their keys.
  shows: BTreeMap<String, Vec<(u64, String)>>,
  /// The lists of the folders in which people seek names.
  folders: BTreeMap<PathBuf, finds::Folder>,
  /// Answers that wait until the disk holds what they tell: of a stop of all that goes on, and of a yes to what a folder brings.
  owed: Vec<Owed>,
  people: People,
  /// Where the last words went that named nobody, each with its key: one that no log holds yet can come again after its person chose another agent.
  went: VecDeque<(String, Rc<str>)>,
  came: u64,
  /// While the model that the person knows is sought, each line that came meanwhile, with its client and who said it: it would go to the default.
  early: Option<Vec<(u64, String, String)>>,
  /// How often the settings were read, and when their files were last looked at.
  read: u64,
  looked: f64,
  /// The last moment at which somebody or something needed this process.
  used: f64,
  jobs: Vec<Job>,
  /// The room of a list of wants, which the next agent that wants something takes over.
  spare: Vec<Want>,
  lock: Held,
  /// Why no event is taken now.
  full: Option<String>,
  /// The day on which people were last told that the disk is nearly full.
  low: String,
  /// Whether an agent waits for the place of another one.
  crowded: bool,
  /// The rows and the open calls of all agents at which the file that says how this session stands was last right, and what it says. None while a write is under way.
  stood: (Option<(i64, usize)>, Stands),
}

async fn run(job: Job) -> Came {
  match job {
    Job::Of(agent, task) => Came::Of(agent, work::run(task).await),
    Job::Check(one) => Came::Checked(change::check(one).await),
    Job::Ready(program) => Came::Ready(look::warm(&program).await),
    Job::Sync { agent, log, row, wants } => {
      let got = apart(move || Log::sync(&log).map(|()| Log::fold(&log).map_err(|why| why.to_string())).map_err(|why| why.to_string())).await;
      Came::Synced { agent, row, wants, got }
    }
    Job::Accept(socket) => {
      let stream = socket.accept().await.ok().map(|(stream, _)| stream);
      Came::Client { socket, stream }
    }
    Job::Receive { client, stream, rest, most } => Came::Heard { client, lines: receive(&stream, rest, most).await },
    Job::Send { client, stream, bytes, last } => {
      let (well, bytes) = furb_protocol::send(&stream, bytes, last).await;
      Came::Sent { client, well: well && !last, bytes }
    }
    Job::Look { client, key, places, config, look } => Came::Looked { client, key, got: look::look(places, config, look).await },
    Job::Begin { who, line, places, config, model } => Came::Begins { who, line, answers: apart(move || look::begins(&places, &config, &model)).await },
    Job::First { places, config } => {
      let got = timeout(FIRST, apart(move || look::first(&places, &config))).await;
      Came::First(got.unwrap_or_else(|_| Err(format!("no program said it in {} s", FIRST.as_secs()))))
    }
    Job::Show { asked, session, places, config, kit, said } => Came::Shown { asked, value: look::show(&session, &places, &config, (&kit, &said)).await },
    Job::List { folder, whole } => {
      let got = Listed::read(folder.clone(), whole).await;
      Came::Listed { folder, whole, got }
    }
    Job::Seek { client, search: Search { key, folder, seek }, places, listed, why } => {
      let got = async {
        let listed = if let Some(listed) = listed { listed } else { Arc::new(Listed::read(folder.clone(), true).await?) };
        apart(move || Ok(paths::find(&seek, &folder, &places.home, &listed).or(why))).await
      };
      Came::Sought { client, key, got: got.await }
    }
    Job::Clear(gone) => {
      if let Err(why) = apart(move || clear(&gone).map_err(|why| format!("{} stays until the next start: {why}", gone.display()))).await {
        disk::note(&why);
      }
      Came::Cleared
    }
    Job::Stand(path, rows, now) => Came::Stood(rows, apart(move || stands::put(&path, now).map_err(|why| format!("{}: {why}", path.display()))).await),
  }
}

/// So many threads open the logs at a start.
const OPENERS: usize = 16;

/// Opens the logs in these folders side by side, and reads what an agent begins with, so it stands in memory for the loop. An open mostly waits
/// for the disk, which serves many at once: one after the other some hundred agents took most of a start.
#[expect(clippy::disallowed_methods, reason = "it runs before the loop, so no future stands still until these threads end")]
fn opened(folders: &[PathBuf]) -> Vec<(&Path, Result<Log>)> {
  let open = |folder: &Path| {
    let log = Log::open(&folder.join("log"))?;
    log.life()?;
    log.works()?;
    if log.open_calls()?.iter().any(|call| kind(&call.said) == "reply") {
      log.sent(None)?;
    }
    Ok(log)
  };
  thread::scope(|all| {
    #[expect(clippy::needless_collect, reason = "all threads begin before the first one is waited for")]
    let threads: Vec<_> = (0..OPENERS).map(|from| all.spawn(move || folders.iter().skip(from).step_by(OPENERS).map(|folder| (folder.as_path(), open(folder))).collect::<Vec<_>>())).collect();
    threads.into_iter().flat_map(|one| one.join().unwrap_or_else(|why| panic::resume_unwind(why))).collect()
  })
}

/// Do this with a log, and once more on its spare when the log proves to be damaged. It gives nothing where none stands, also when a damaged one
/// had no spare: that one is set aside, and [`Log::remains`] says what is left.
fn mended<T>(log: &Path, mut open: impl FnMut() -> Result<T>) -> Result<Option<T>> {
  match Log::stands(log).then(&mut open).transpose() {
    Err(_) if Log::set_aside(log)? => Log::stands(log).then(open).transpose(),
    got => got,
  }
}

/// What people read once of a helper whose log does not open, with the key of that word. It stays as it is: too many open files or a full disk
/// can be why, and a log of a newer furb is whole.
fn shut(folder: &Path, why: &Fault) -> (String, String) {
  let (name, log) = (folder.file_name().unwrap_or_default().to_string_lossy(), folder.join("log"));
  let since = fs::symlink_metadata(&log).map(|one| one.ctime()).ok();
  let text = format!("{name} does not open, and all others go on without it: {why}. Its log stays as it is at {}, and the next start tries again.", log.display());
  (format!("not open {name} {}", digest(format!("{since:?} {why}").as_bytes())), text)
}

/// The same of one whose log is gone with all copies of it, when something of it is left.
fn gone_for_good(folder: &Path) -> Option<(String, String)> {
  let left = Log::remains(&folder.join("log")).map_or_else(|why| vec![why.to_string()], |left| left.iter().map(|one| one.display().to_string()).collect());
  let name = folder.file_name().unwrap_or_default().to_string_lossy();
  let text = format!("The log of {name} is damaged or gone, and no copy of it can be read, so that agent is gone and what it was asked is not done. What is left of it: {}", left.join(", "));
  (!left.is_empty()).then(|| (format!("came back {}", digest(folder.as_os_str().as_encoded_bytes())), text))
}

/// What deletes the rest of an agent that is gone. What a command made can refuse to go, such as a file of another account: that alone stays,
/// and each start tries again.
///
/// An empty file takes its place first, so its name is never given again: the keys of a new agent of that name would be those of the old
/// one, and who heard the old one would take what it says for heard.
fn bury(folder: &Path, gone: PathBuf) -> Result<Job> {
  let name = gone.file_name().unwrap_or_default().to_string_lossy();
  let place = folder.join(&*name);
  if !name.contains(UNBORN) && fs::symlink_metadata(&place).is_err() {
    File::create_new(&place).map_err(Fault::at(&place))?;
  }
  Ok(Job::Clear(gone))
}

/// Delete a folder, also one in which a command took away its own right to write, as a cache of modules does.
fn clear(folder: &Path) -> io::Result<()> {
  fn open(folder: &Path) -> io::Result<()> {
    fs::set_permissions(folder, fs::Permissions::from_mode(0o700))?;
    for one in fs::read_dir(folder)? {
      let one = one?;
      if one.file_type()?.is_dir() {
        open(&one.path())?;
      }
    }
    Ok(())
  }
  fs::remove_dir_all(folder).or_else(|_| open(folder).and_then(|()| fs::remove_dir_all(folder)))
}

impl Host {
  pub(crate) fn new(places: Places, shipped: Shipped, interpreter: Rc<Interpreter>, build: Build) -> Result<Self> {
    let folder = build.place();
    let main = folder.join(MAIN).join("log");
    // A person finds his session again in any case, and its agent reads where the rest of its past stands.
    mended(&main, || Log::open(&main).and_then(|log| log.last().map(drop)))?;
    let config = Arc::new(Config::read(&shipped, &places));
    let running = change::Running::new(&config)?;
    let home = Rc::new(Home { interpreter, shipped, places: Arc::new(places), config, texts: running.texts(), instructions: running.instructions.clone() });
    let people = People::new(folder.join("people.json"), account()?, &home.places.home, now())?;
    let mut host = Self { people, went: VecDeque::new(), running, build, lock: Held::new(folder.join("lock")), full: None, low: String::new(), crowded: false, archived: folder.join(ARCHIVED), folder, home, agents: BTreeMap::new(), clients: BTreeMap::new(), shows: BTreeMap::new(), folders: BTreeMap::new(), owed: Vec::new(), came: 0, early: None, read: 1, looked: now(), used: now(), jobs: Vec::new(), spare: Vec::new(), stood: (Some((-1, 0)), Stands::default()) };
    if !Log::stands(&main) {
      host.first()?;
      if !host.home.shipped.mine.exists() {
        host.early = Some(Vec::new());
        host.jobs.push(Job::First { places: Arc::clone(&host.home.places), config: Arc::clone(&host.home.config) });
      }
    }
    for one in fs::read_dir(host.folder.join(GONE)).into_iter().flatten().flatten() {
      host.jobs.push(bury(&host.folder, one.path())?);
    }
    let (mut all, mut missed) = (Vec::new(), Vec::new());
    for one in fs::read_dir(&host.folder).map_err(Fault::at(&host.folder))? {
      all.extend(Some(one.map_err(Fault::at(&host.folder))?.path()).filter(|folder| !folder.is_symlink()));
    }
    let stand: Vec<PathBuf> = all.iter().filter(|folder| Log::stands(&folder.join("log"))).cloned().collect();
    for (folder, log) in opened(&stand) {
      let (name, path) = (folder.file_name().unwrap_or_default().to_string_lossy().into_owned(), folder.join("log"));
      let agent = |log| Session::new(&name, folder.to_owned(), log, Rc::clone(&host.home));
      let mut read = Some(log);
      let session = match mended(&path, || read.take().unwrap_or_else(|| Log::open(&path)).and_then(agent)) {
        Err(why) if name != MAIN => {
          host.goes_back((&name, "open"), None, &format!("the log of {name} does not open in it: {why}"))?;
          missed.push(shut(folder, &why));
          continue;
        }
        got => got?,
      };
      let session = match session {
        None if name == MAIN => {
          host.first()?;
          Some(agent(Log::open(&path)?)?)
        }
        got => got,
      };
      host.agents.extend(session.map(|session| (name, session)));
    }
    missed.extend(all.iter().filter_map(|folder| gone_for_good(folder)));
    if let Some((key, text)) = crash::told(host.agents.values()) {
      host.tell(MAIN, Some(format!("came back {}", digest(key.as_bytes()))), ["@people", &text])?;
    }
    for (key, text) in missed {
      host.tell(MAIN, Some(key), ["@people", &text])?;
    }
    host.first_look()?;
    Ok(host)
  }

  /// Make the log of the main agent, with no past. What is left of one that is gone gets another name first.
  fn first(&self) -> Result<()> {
    let main = self.folder.join(MAIN).join("log");
    if !Log::remains(&main)?.is_empty() {
      Log::leave(&main)?;
    }
    let first = self.birth((MAIN, &self.home.config.model(), &json!({})), None)?;
    self.create(MAIN, Birth { made: BORN, first: &first, source: "" }, None)
  }

  /// The event with which an agent begins. It names the session and the home of furb when the texts of the agent name the folders of its kits from there: those of a copy do as
  /// those of its source, and those of a new one always.
  fn birth(&self, (name, model, given): (&str, &str, &Value), source: Option<&Session>) -> Result<String> {
    let at = source.map_or_else(|| Ok(Some([self.folder.clone(), self.home.shipped.home.clone()])), |source| born_at(&source.log.life()?.first))?;
    Ok(if let Some(at) = at { json!([BORN, name, model, given, at]) } else { json!([BORN, name, model, given]) }.to_string())
  }

  /// Make the file of an agent, fresh or as a copy of another one up to the step of an event.
  fn create(&self, name: &str, birth: Birth, copy: Option<(&Session, i64)>) -> Result<()> {
    let folder = self.folder.join(name);
    fs::create_dir_all(folder.join("jobs")).map_err(Fault::at(&folder))?;
    let path = folder.join("log");
    if let Some((source, row)) = copy {
      source.log.copy(&path, Birth { source: &source.name, ..birth }, (row > 0).then_some(row))?;
      return Memory::copy(&self.folder.join(&*source.id).join("log"), &path);
    }
    let texts = first(&self.home, birth.first)?;
    Log::begin(&path, birth, &texts.digest(), &texts.said())
  }

  /// See what the disk holds now: room, the settings, each text of furb, and a newer build.
  fn look(&mut self) -> Result<()> {
    self.looked = now();
    self.lock.stands()?;
    self.full = None;
    match disk::room(&self.folder)? {
      Room::Much => {}
      Room::Low(told) => {
        let day = format!("low disk {:.0}", (self.looked / 86_400.0).floor());
        if self.low != day {
          self.tell(MAIN, Some(day.clone()), ["@people", &told])?;
          self.low = day;
        }
      }
      Room::Full(why) => {
        for session in self.agents.values_mut() {
          session.refuse(&why, |client| client != CALL);
        }
        self.full = Some(why);
        return Ok(());
      }
    }
    self.agents.values_mut().try_for_each(Session::tries)?;
    self.texts()?;
    self.newer();
    Ok(())
  }

  /// All that is due now, and what clients have not read yet.
  fn due(&mut self) -> Result<Drain<'_, Job>> {
    let now = now();
    let looks = now >= self.looked + LOOK;
    if looks {
      self.look()?;
    }
    if self.full.is_none() {
      for session in self.agents.values_mut() {
        session.stream(looks)?;
      }
    }
    self.follow(now)?;
    if !self.idle() {
      self.used = now;
    }
    self.yields()?;
    self.presence(now)?;
    self.stands()?;
    self.sends()?;
    Ok(self.jobs.drain(..))
  }

  /// A step of each agent that rests, and what follows from it, until none wants more. So a word of one to another is there before the loop
  /// waits, and never lies in a queue that nothing wakes.
  fn follow(&mut self, now: f64) -> Result<()> {
    self.grant(false)?;
    for session in self.agents.values_mut().filter(|session| session.judged != self.people.changed && session.rests()) {
      session.judged = self.people.changed;
      session.lose(|who| self.people.may(who))?;
    }
    loop {
      let holds = self.holds();
      if !holds {
        self.steps(now)?;
      }
      for session in self.agents.values_mut() {
        self.jobs.extend(session.steps.drain(..).map(|task| Job::Of(Rc::clone(&session.id), task)));
      }
      if !self.release()? {
        break;
      }
    }
    for (name, session) in self.agents.extract_if(.., |_, session| session.stand == Stand::Gone && session.rests() && session.open.is_empty() && !session.saves && session.late.is_none()) {
      // It goes from its place in one step, so a kill leaves no part of it that its spares would bring back.
      let (folder, gone) = (self.folder.join(&name), self.folder.join(GONE));
      fs::create_dir_all(&gone).map_err(Fault::at(&gone))?;
      // The name of one that never lived is given again, and what is left of another one can still stand here.
      let gone = gone.join(if session.born.is_some() { name } else { format!("{name}{UNBORN}{now}") });
      fs::rename(&folder, &gone).map_err(Fault::at(&folder))?;
      self.jobs.push(bury(&self.folder, gone)?);
    }
    Ok(())
  }

  /// A step of each agent that has something to hear. Each open sandbox takes some 25 MB, so past [`OPEN`] one waits for the place of another: who heard
  /// nothing for the longest time comes next, and who is idle the longest goes.
  fn steps(&mut self, now: f64) -> Result<()> {
    for session in self.agents.values_mut().filter(|session| session.comes_first() || !session.waits_for_place(now)) {
      session.due(now)?;
    }
    let longest = |one: &&mut Session, other: &&mut Session| one.at.total_cmp(&other.at);
    let most = furb_machine::share(self.home.config.memory() / PARTS);
    let (mut open, mut held) = self.agents.values().filter(|session| session.wakes()).fold((0, 0), |(open, held), session| (open + 1, held + session.holds()));
    while self.agents.values().any(|session| session.waits_for_place(now)) {
      if open == 0 || open < OPEN && held < most {
        let Some(session) = self.agents.values_mut().filter(|session| session.waits_for_place(now)).min_by(longest) else { break };
        session.due(now)?;
        if !session.wakes() {
          break;
        }
        (open, held) = (open + 1, held + session.holds());
      } else {
        // The one that waits gets the place in this very step, since the next one can be half a second away.
        let Some(session) = self.agents.values_mut().filter(|session| session.idle(now) && now > session.at + WARM && session.saved()).min_by(longest) else { break };
        (open, held) = (open - 1, held - session.holds());
        session.leaves_place();
      }
    }
    self.crowded = self.agents.values().any(|session| session.waits_for_place(now));
    let goes = |session: &Session| session.idle(now) && (self.crowded && now > session.at + WARM || now > leaves(session));
    self.agents.values_mut().filter(|session| goes(session)).for_each(Session::leaves_place);
    while self.agents.values().filter(|session| session.saves).count() < SAVES && let Some(session) = self.agents.values_mut().max_by_key(|session| session.ripe()) && session.ripe().is_some() {
      session.save();
    }
    Ok(())
  }

  /// Let out what each agent wants, and say whether there was something. A loss of power must take nothing that somebody heard or that began,
  /// so the disk holds the rows that give the reason first. Each log comes there by itself, on another thread, and its agent hears
  /// nothing meanwhile: a write into a file that the disk takes waits for the disk, and would hold up the whole loop.
  fn release(&mut self) -> Result<bool> {
    let reads = !self.owed.is_empty() || self.clients.values().any(|one| one.caller.from.is_some());
    let mut some = false;
    while let Some(session) = self.agents.values_mut().find(|session| session.late.is_none() && (!session.wants.is_empty() || reads && session.synced < session.row)) {
      let (agent, wants) = (Rc::clone(&session.id), mem::replace(&mut session.wants, mem::take(&mut self.spare)));
      if let Some(log) = session.log.unsynced() {
        session.late = Some(Vec::new());
        self.jobs.push(Job::Sync { agent, log, row: session.row, wants });
      } else {
        session.synced = session.row;
        self.wanted(&agent, wants)?;
        some = true;
      }
    }
    Ok(some)
  }

  fn wanted(&mut self, agent: &Rc<str>, mut wants: Vec<Want>) -> Result<()> {
    for want in wants.drain(..) {
      self.want(agent, want)?;
    }
    self.spare = wants;
    Ok(())
  }

  fn want(&mut self, agent: &Rc<str>, want: Want) -> Result<()> {
    match want {
      Want::Do(task) => self.jobs.push(Job::Of(Rc::clone(agent), task)),
      Want::Tell(client, line) => self.put(client, &line)?,
      Want::Ends(client, line) => match self.clients.get_mut(&client) {
        Some(one) => one.ends.push((Rc::clone(agent), self.agents.get(&**agent).map_or(0, |session| session.synced), line)),
        None => self.put(client, &line)?,
      },
      Want::Say { who, line, .. } => match self.begins_on(agent, &who, &line) {
        Some(model) => self.jobs.push(Job::Begin { who, line, places: Arc::clone(&self.home.places), config: Arc::clone(&self.home.config), model }),
        None => self.speaks(CALL, &who, &line.to_string())?,
      }
      Want::TakeBack { call, to } => {
        let key = format!("{agent}.{call}");
        let who = self.agents.get(&**agent).map_or_else(|| Ok(agent.to_string()), |session| session.called(&call))?;
        match find(&self.agents, &to).map(|session| Rc::clone(&session.id)).and_then(|id| self.agents.get_mut(&*id)) {
          Some(session) => session.take_back(&who, key)?,
          None => self.put(CALL, &json!({"ended": key, "why": format!("no agent is named {to}")}).to_string())?,
        }
      }
      Want::Known { call, to } => {
        if let (Err(why), Some(session)) = (self.people.known(&to), self.agents.get_mut(&**agent)) {
          session.end(&call, Err(why))?;
        }
      }
      Want::Set(call, one) => {
        // A kit or a file that a command made just now counts already.
        self.look()?;
        if let Some(session) = self.agents.get_mut(&**agent) {
          session.set(call, one)?;
        }
      }
      Want::Reload(call) => self.reload((agent.to_string(), call)),
      Want::Take(call, kit) => self.takes((agent.to_string(), call), kit),
      Want::Unopened(why) => self.unopened(agent, &why)?,
      Want::Doubt(step, why) => self.doubt(agent, step, why)?,
    }
    Ok(())
  }

  /// The model with which an agent begins another one, unless it is its own or that one stands already. What a person begins can wait for his login, but a list
  /// is asked which one answers.
  fn begins_on(&self, agent: &str, who: &str, line: &Value) -> Option<String> {
    let model = line.get("begin")?.get("model")?.as_str().filter(|model| lists(model) || !model.is_empty() && !who.starts_with('@'))?;
    let made = format!("{who} {}", line.get("key")?.as_str()?);
    let name = |model: &str| self.home.config.takes(model).ok().map(|kit| kit.split(model).0.to_owned());
    let own = self.agents.get(agent).and_then(|session| name(&session.model()));
    (name(model).is_none_or(|name| own != Some(name)) && !self.agents.values().any(|session| session.made == made)).then(|| model.to_owned())
  }

  /// An agent begins now, or its call hears why not. A stop came first when the call is no more, or says so.
  fn begins(&mut self, who: &str, mut line: Value, answers: Outcome<String>) -> Result<()> {
    let key = line.get("key").and_then(Value::as_str).unwrap_or_default().to_owned();
    let Some((session, call)) = key.split_once('.').and_then(|(agent, call)| Some((self.agents.get(agent)?, call))) else { return Ok(()) };
    let stopped = !session.open.contains_key(call) || session.log.stopped(call)?;
    match answers.and_then(|model| if stopped { Err("it was stopped".to_owned()) } else { Ok(model) }) {
      Err(why) => self.put(CALL, &refused(&key, &why)),
      Ok(model) => {
        if let Some(named) = line.pointer_mut("/begin/model") {
          *named = json!(model);
        }
        self.speaks(CALL, who, &line.to_string())
      }
    }
  }

  /// Do what a line asks in the name of `who`, for a call or for a client that can be gone by now.
  fn speaks(&mut self, client: u64, who: &str, line: &str) -> Result<()> {
    let mut caller = Caller { stage: Stage::Speaks, ..Caller::new(who) };
    let asked = caller.asked(line, self.people.may(who), self.people.owner());
    self.asks(client, who, asked)
  }

  /// Queue a line for a connection, or give it to the call whose key it names. One who left hears nothing.
  fn put(&mut self, client: u64, line: &str) -> Result<()> {
    if client == CALL {
      let line: Value = serde_json::from_str(line)?;
      let key = ["kept", "seen", "answered", "ended", "refused"].iter().find_map(|word| line.get(word)?.as_str()?.split_once('.'));
      return key.and_then(|(agent, call)| Some((self.agents.get_mut(agent)?, call))).map_or(Ok(()), |(session, call)| session.receipt(call, &line));
    }
    if let Some(one) = self.clients.get_mut(&client) {
      one.said.extend_from_slice(line.as_bytes());
      one.said.push(b'\n');
    }
    Ok(())
  }

  /// Take the looks that waited until a client had read. Those for which it is told too much again wait once more.
  fn resume(&mut self, client: u64) -> Result<()> {
    let held = self.clients.get_mut(&client).filter(|one| !one.full()).map(|one| mem::take(&mut one.held));
    held.unwrap_or_default().split_inclusive('\n').try_for_each(|line| self.hear(client, line))
  }

  /// The whole lines of a client, which end at `end`. The link is always read, however much the client has not read.
  fn heard(&mut self, client: u64, end: usize, mut text: Vec<u8>) -> Result<()> {
    for line in text.get(..end).unwrap_or_default().split_inclusive(|byte| *byte == b'\n') {
      self.hear(client, &String::from_utf8_lossy(line))?;
    }
    text.drain(..end);
    if let Some(one) = self.clients.get_mut(&client) {
      if one.lost() {
        one.end("this link was told so much that it did not read, so it ends");
      }
      self.jobs.push(Job::Receive { client, stream: Rc::clone(&one.stream), rest: text, most: one.patience() });
    }
    Ok(())
  }

  /// What a client asked with one line.
  fn hear(&mut self, client: u64, line: &str) -> Result<()> {
    let Some(one) = self.clients.get_mut(&client).filter(|one| one.caller.stage != Stage::Ends) else { return Ok(()) };
    let reads = one.caller.from.is_some();
    let asked = one.caller.asked(line, self.people.may(&one.caller.who), self.people.owner());
    // He names agents as he knew them, so one can come by two names. From here on its place stands by its first one, at the later row.
    for (was, row) in one.caller.from.as_mut().filter(|_| !reads).map_or_default(mem::take) {
      let session = find(&self.agents, &was);
      if let Some(session) = session.filter(|session| *session.name != *was) {
        one.put(&json!({"named": {"was": was, "is": &*session.name}}));
      }
      one.caller.from.as_mut().map(|from| from.entry(session.map_or(was, |one| one.id.to_string())).and_modify(|at| *at = row.max(*at)).or_insert(row));
    }
    let sees = matches!(&asked, Ok(Asked { what: What::Look(_) | What::Paths { .. } | What::Show(..) | What::Agents | What::People | What::Context(_) | What::Past(..) | What::View { .. }, .. }));
    if sees && one.full() {
      one.held.push_str(line);
      return Ok(());
    }
    if let Some(early) = &mut self.early && let Ok(Asked { what: What::Event(..) | What::Said(_) | What::Begin(_) | What::Stop | What::Choose, .. }) = &asked {
      early.push((client, one.caller.who.clone(), line.to_owned()));
      return Ok(());
    }
    let who = one.caller.who.clone();
    self.asks(client, &who, asked)
  }

  /// Tell a client of each agent.
  fn lists(&mut self, client: u64, key: &str) -> Result<()> {
    let agents = self.agents.values_mut().map(Session::about).collect::<Result<Vec<_>>>()?;
    self.put(client, &json!({"seen": key, "agents": agents}).to_string())
  }

  /// Do what `who` asks as this client.
  fn asks(&mut self, client: u64, who: &str, asked: Result<Asked, Refused>) -> Result<()> {
    let none = |to: &str| format!("no agent is named {to}");
    let Asked { key, to, by, what } = match asked {
      Ok(asked) => asked,
      Err(Refused { key, why }) => return self.put(client, &refused(&key, &why)),
    };
    let who = by.as_deref().unwrap_or(who);
    let own;
    let mut to = match to {
      Some(to) if matches!(what, What::Begin(_)) => to,
      Some(to) => find(&self.agents, &to).map(|session| session.id.to_string()).map_or(to, Cow::Owned),
      None if matches!(what, What::Event(..) | What::Said(_)) => { own = self.unnamed(who, &key)?; Cow::Borrowed(&*own) }
      None => MAIN.into(),
    };
    let (said, command, settles) = match what {
      What::Nothing if client != CALL => return Ok(()),
      What::Login(name) if let Some(one) = self.clients.get_mut(&client) => { one.login(&name, &self.people); return Ok(()); }
      What::View { of, before, most } if let Some(one) = self.clients.get_mut(&client) => return view(one, &self.agents, &of, (before.as_ref(), most)),
      What::Nothing | What::Login(_) | What::View { .. } => return self.put(client, &refused(&key, ONCE)),
      What::Look(look) => {
        if let Some(one) = self.clients.get_mut(&client) { one.looks += 1; }
        self.jobs.push(Job::Look { client, key: key.into_owned(), places: Arc::clone(&self.home.places), config: Arc::clone(&self.home.config), look });
        return Ok(());
      }
      What::Paths { word, folders, outside } => return self.finds((client, key.into_owned()), &to, (word, folders, outside)),
      What::Show(kit, said) => return self.show((client, key.into_owned()), kit, said),
      What::Agents => return self.lists(client, &key),
      What::Context(part) => {
        let line = self.agents.get(&*to).map_or_else(|| Ok(refused(&key, &none(&to))), |session| context(session, &key, part.as_deref()))?;
        return self.put(client, &line);
      }
      What::People => return self.put(client, &json!({"seen": key, "people": self.people.all()}).to_string()),
      What::Past(row, upto) => {
        let past = self.agents.get(&*to).map(|session| session.past(row, upto)).transpose()?.flatten();
        return self.put(client, &past.map_or_else(|| refused(&key, &if row == 0 { none(&to) } else { format!("{to} has no row {row}") }), |past| json!({"seen": key, "past": past}).to_string()));
      }
      // It writes a new log here and now.
      What::Begin(_) if let Some(why) = &self.full => { let line = refused(&key, why); return self.put(client, &line); }
      What::Begin(begin) => return self.begin((format!("{who} {key}"), (client, key.into_owned())), &to, &begin),
      What::End(how) => return self.end((client, &key), &to, how),
      What::Rename(name) => return self.rename((client, key.into_owned()), who, (&to, &name)),
      What::Choose => { let line = self.choose(&key, who, &to); return self.put(client, &line); }
      What::Stop => return self.stop((client, &key), who),
      What::Event(said, command) => (said, command, Vec::new()),
      What::Said(words) => match self.meant(client != CALL, (who, &key, to), &words)? {
        Ok((reader, said)) => { to = reader; (said, None, Vec::new()) }
        Err(why) => return self.put(client, &refused(&key, &why)),
      },
      What::Answer(name, value) => match self.answered(who, &to, (&name, value))? {
        Ok(said) => (said, None, vec![name.into_owned()]),
        Err(why) => return self.put(client, &refused(&key, &why)),
      },
    };
    self.comes((client, key), (who, client != CALL && by.is_none(), &to), (said, command, settles))
  }

  /// Give the agent `to` what somebody says, unless the session does it itself. A person speaks himself, and no agent through him.
  fn comes(&mut self, (client, key): (u64, Cow<str>), (who, person, to): (&str, bool, &str), (said, command, settles): (String, Option<Cow<str>>, Vec<String>)) -> Result<()> {
    if let Some(line) = command.as_deref() && self.itself((client, &key), (who, person), line)? {
      return Ok(());
    }
    // A word of an agent waits in the queue of the other one instead.
    if let Some(why) = self.full.clone().filter(|_| client != CALL) { return self.put(client, &refused(&key, &why)); }
    // The key names who speaks too, so nobody takes the key of another or one of furb.
    let named = [who, " ", &key].concat();
    // A line that comes again says nothing new, so a session that was put away after it stays there.
    if person && self.archived.exists() && self.agents.get(to).is_some_and(|session| matches!(session.log.place(&named, |_, _| ()), Ok(None))) && let Err(why) = fs::remove_file(&self.archived) && why.kind() != io::ErrorKind::NotFound {
      disk::note(&format!("{} stays: {why}", self.archived.display()));
    }
    let event = Event { key: Some(named), said, settles, client: Some((client, key.into_owned())), ..Event::default() };
    match (self.agents.get_mut(to), &event.client) {
      (Some(session), _) => session.hear(event, command.as_deref()),
      (None, Some((_, key))) => self.put(client, &refused(key, &format!("no agent is named {to}"))),
      (None, None) => Ok(()),
    }
  }

  /// Whether the session does this command itself. Then it answers the client too, and else an agent takes it.
  fn itself(&mut self, (client, key): (u64, &str), (who, person): (&str, bool), line: &str) -> Result<bool> {
    if let ["/allow", name, may] = line.split_whitespace().collect::<Vec<_>>().as_slice() {
      let told = self.allow(who, key, (name, may))?;
      self.put(client, &told)?;
      return Ok(true);
    }
    // Only a person says yes to what a folder brings, and an agent that took this command could not tell who gave it.
    let Some((TRUST, value, place)) = setting(line).filter(|(_, value, _)| person && !value.is_empty()) else { return Ok(false) };
    // A line that comes again, since its answer was lost, says no yes to what came meanwhile. The log knows the first one only once the main
    // agent took it, which can be long after the setting changed, so until then the answer is owed and says so.
    let named = format!("trust {who} {key}");
    let waits = vec![(MAIN.into(), named.clone())];
    let told = if let Some(first) = self.owed.iter().find(|one| one.waits == waits) { first.told.clone() } else {
      let main = self.agents.get(MAIN).map(|session| session.log.place(&named, |_, said| serde_json::from_str::<Value>(said).ok()?.get(4).cloned())).transpose()?;
      let told = if let Some(told) = main.flatten().flatten() { told } else {
        let told = match self.home.config.set(&Wish { key: TRUST.to_owned(), value: json!(value), place: place.to_owned() }) {
          Ok(told) => format!("{told}, by {who}"),
          Err(why) => {
            self.put(client, &refused(key, &why))?;
            return Ok(true);
          }
        };
        self.looked = 0.0;
        self.tell(MAIN, Some(named), ["@people", &told])?;
        json!(told)
      };
      json!({"kept": key, "text": told}).to_string()
    };
    self.owed.push(Owed { client, told, waits });
    Ok(true)
  }

  /// The event for the answer of `who` to a question of the agent `to`, or why it is not his to answer.
  fn answered(&self, who: &str, to: &str, (name, value): (&str, Result<&RawValue, Cow<str>>)) -> Result<Outcome<String>> {
    let question = self.agents.get(to).map(|session| session.log.question(name)).transpose()?.flatten();
    Ok(match question.map(|said| Call::of(&said)) {
      Some(Ok(Call::Ask(asked))) if asked.to == "@people" || asked.to == who => Ok(value.map_or_else(|why| text(&("done", name, (), why)), |value| text(&("answered", who, name, value, asked.answer_type)))),
      Some(Ok(Call::Ask(asked))) => Err(format!("{} must answer this, and not {who}", asked.to)),
      _ => Err(format!("{to} asked nobody by the name {name}")),
    })
  }

  /// The agent that hears what `who` says to nobody by name. Who has this key already hears it again, so a line that comes twice is never in two
  /// logs, whatever he chose between.
  fn unnamed(&mut self, who: &str, key: &str) -> Result<Rc<str>> {
    let key = [who, " ", key].concat();
    if let Some((_, agent)) = self.went.iter().find(|(went, agent)| *went == key && self.agents.contains_key(&**agent)) {
      return Ok(Rc::clone(agent));
    }
    // Only the first agent and those that he chose at some time can hold it, so no other log is read.
    let chose = self.people.chose(who);
    if !chose.is_empty() {
      for session in chose.iter().map(String::as_str).chain([MAIN]).filter_map(|agent| self.agents.get(agent)) {
        if session.log.place(&key, |_, _| ())?.is_some() {
          return Ok(Rc::clone(&session.id));
        }
      }
    }
    let chosen = chose.first().and_then(|agent| self.agents.get(agent)).filter(|session| !session.ended());
    let agent = chosen.or_else(|| self.agents.get(MAIN)).map_or_else(|| MAIN.into(), |session| Rc::clone(&session.id));
    self.went.truncate(WENT - 1);
    self.went.push_front((key, Rc::clone(&agent)));
    Ok(agent)
  }

  /// Keep that `who` speaks to this agent from now on, and give the line for him.
  fn choose(&mut self, key: &str, who: &str, to: &str) -> String {
    let Some(session) = self.agents.get(to).filter(|session| !session.ended()) else { return refused(key, &format!("no agent that lives is named {to}")) };
    self.people.choose(who, &session.id, format!("{who} {key}")).map_or_else(|why| refused(key, &why), |()| json!({"kept": key, "agent": &*session.name}).to_string())
  }

  /// The agent that gets what `who` says, and the event for it: the one that the name in front means, or `to`, that of his line. An agent names
  /// its reader itself, so only the words of a person are looked at.
  fn meant<'a>(&self, person: bool, (who, key, to): (&str, &str, Cow<'a, str>), words: &Words) -> Result<Outcome<(Cow<'a, str>, String)>> {
    let Some((name, next)) = words.names().filter(|_| person) else { return Ok(Ok((to, words.event(who, Whom::Nobody)))) };
    // Who has the key heard these words already, whoever began or ended since. So this stands before any look at the names.
    let key = format!("{who} {key}");
    for (agent, session) in &self.agents {
      let held = session.log.place(&key, |row, said| [Whom::Agent, Whom::Person].into_iter().find(|whom| said == named(&words.event(who, *whom), row)).unwrap_or(Whom::Nobody))?;
      if let Some(whom) = held {
        return Ok(Ok((agent.clone().into(), words.event(who, whom))));
      }
    }
    let means = |name: &str| {
      let person = format!("@{name}");
      if find(&self.agents, name).is_some() {
        Whom::Agent
      } else if !words.asks() && person != who && self.people.known(&person).is_ok() {
        Whom::Person
      } else {
        Whom::Nobody
      }
    };
    let whom = means(name);
    if let Some(next) = next.filter(|next| whom != Whom::Nobody && *next != name && means(next) != Whom::Nobody) {
      return Ok(Err(format!("this names two readers, {name} and {next}, and a message has one: say it to each of them")));
    }
    let reader = match whom {
      Whom::Agent => find(&self.agents, name).map_or(name, |session| &session.id).to_owned().into(),
      Whom::Person => MAIN.into(),
      Whom::Nobody => to,
    };
    Ok(Ok((reader, words.event(who, whom))))
  }

  /// Ask a kit to show something. Who asks for the same while its program runs waits for that one. A client that waits for many is answered at
  /// once, and is still heard, so a program that hangs holds up no message of a person.
  fn show(&mut self, who: (u64, String), kit: String, said: Value) -> Result<()> {
    if self.shows.values().flatten().filter(|(client, _)| *client == who.0).count() >= SHOWS {
      return self.put(who.0, &json!({"seen": who.1, "kit": {"why": format!("{SHOWS} programs of kits run for this window already")}}).to_string());
    }
    let asked = json!([kit, said]).to_string();
    let waits = self.shows.entry(asked.clone()).or_default();
    if waits.is_empty() {
      self.jobs.push(Job::Show { asked, session: self.folder.clone(), places: Arc::clone(&self.home.places), config: Arc::clone(&self.home.config), kit, said });
    }
    waits.push(who);
    Ok(())
  }

  /// Give each client that waits for it what a kit shows.
  fn shown(&mut self, asked: &str, value: &Value) -> Result<()> {
    for (client, key) in self.shows.remove(asked).unwrap_or_default() {
      self.put(client, &json!({"seen": key, "kit": value}).to_string())?;
    }
    Ok(())
  }

  /// Change what somebody may do. The session does it itself, so it counts also while an agent computes or cannot go on. What he has no right
  /// to any more ends: his windows, what his commands and his asks still do, and each question that waits for him.
  /// The main agent reads of a change with its next turn, and no model is asked for that.
  fn allow(&mut self, by: &str, key: &str, right: (&str, &str)) -> Result<String> {
    let (who, [was, may]) = match self.people.allow(by, right, format!("{by} {key}")) {
      Ok(right) => right,
      Err(why) => return Ok(refused(key, &why)),
    };
    if may == May::Nothing {
      for one in self.clients.values_mut().filter(|one| one.caller.who == who) {
        one.end("your invitation to this session ended");
      }
    }
    let now = format!("{who} may {} now", may.word());
    if may != was {
      let told = if may == May::Nothing { format!("the invitation of {who} ended, by {by}") } else { format!("{now}, by {by}") };
      self.tell(MAIN, Some(format!("right {by} {key}")), ["@people", &told])?;
    }
    Ok(json!({"kept": key, "text": now}).to_string())
  }

  /// End all that goes on in every agent, and name it. A kill can come before an agent kept its stop, so [`Self::pays`] tells it later.
  fn stop(&mut self, (client, key): (u64, &str), who: &str) -> Result<()> {
    let (mut names, mut waits) = (Vec::new(), Vec::new());
    for session in self.agents.values_mut() {
      for (name, own) in session.stops(&format!("{who} {key}"))? {
        names.push(if name == "room" { format!("what {} does in the room", session.name) } else { format!("{name} of {}", session.name) });
        waits.push((Rc::clone(&session.id), own));
      }
    }
    let text = if names.is_empty() { "nothing goes on here".to_owned() } else { format!("stopped {}", names.join(", ")) };
    self.owed.push(Owed { client, told: json!({"kept": key, "text": text}).to_string(), waits });
    Ok(())
  }

  /// Give each answer that is owed and whose events the disk holds now.
  fn pays(&mut self) -> Result<()> {
    for mut one in mem::take(&mut self.owed) {
      let mut left = Vec::new();
      for (agent, key) in one.waits {
        if let Some(session) = self.agents.get(&*agent) && !session.kept(&key)? {
          left.push((agent, key));
        }
      }
      one.waits = left;
      if one.waits.is_empty() { self.put(one.client, &one.told)? } else { self.owed.push(one) }
    }
    Ok(())
  }

  /// Keep who came and who is gone, and tell each client who takes part when that changed.
  fn presence(&mut self, now: f64) -> Result<()> {
    if self.full.is_none() {
      let clients = &self.clients;
      self.people.look(|who| clients.values().filter(|one| one.caller.stage == Stage::Window && one.caller.who == who).count(), now)?;
    }
    for one in self.clients.values_mut() {
      one.news(&self.people);
    }
    Ok(())
  }

  /// Begin an agent, once for each key. Who asks hears its name when its creation stands in its log.
  fn begin(&mut self, (made, client): (String, (u64, String)), label: &str, begin: &Begin) -> Result<()> {
    let known = self.agents.values().find(|session| session.made == made).map(|session| session.id.to_string());
    let name = if let Some(name) = known { name } else {
      let source = (!begin.source.is_empty()).then(|| find(&self.agents, &begin.source).filter(|source| !source.ended()).ok_or(&begin.source)).transpose();
      let source = match source {
        Ok(source) => source,
        Err(name) => {
          let line = refused(&client.1, &format!("no agent is named {name}"));
          return self.put(client.0, &line);
        }
      };
      let row = match source.filter(|_| begin.before > 0).map(|source| source.log.moment(begin.before)).transpose()? {
        Some(None) => {
          let line = refused(&client.1, &format!("row {} is no moment of {} that a copy can begin before", begin.before, begin.source));
          return self.put(client.0, &line);
        }
        Some(Some(event)) => event - 1,
        None => begin.row,
      };
      let plain = plain(label);
      let (mut name, mut n) = (plain.clone(), 1);
      while self.reserved(&name) {
        n += 1;
        name = format!("{plain}{n}");
      }
      let model = if begin.model.is_empty() && source.is_none() { self.home.config.model() } else if lists(&begin.model) { self.home.config.real(&begin.model, |_, _| Value::Null) } else { begin.model.clone() };
      let first = self.birth((&name, &model, &begin.given), source)?;
      let log = self.folder.join(&name).join("log");
      let session = self.create(&name, Birth { made: &made, first: &first, source: "" }, source.map(|source| (source, row)))
        .and_then(|()| Session::new(&name, self.folder.join(&name), Log::open(&log)?, Rc::clone(&self.home)));
      let session = match session {
        Ok(session) => session,
        Err(why) if harmed(&why) => return Err(why),
        // As with too many open files: the others go on, and the next start finds no agent of which nobody heard.
        Err(why) => {
          there(fs::remove_file(&log)).map_err(Fault::at(&log))?;
          let line = refused(&client.1, &format!("no agent could begin: {why}"));
          return self.put(client.0, &line);
        }
      };
      self.agents.insert(name.clone(), session);
      name
    };
    let Some(session) = self.agents.get_mut(&name) else { return Ok(()) };
    let first = session.log.life()?.first;
    session.hear(Event { key: Some(made), said: first, client: Some(client), ..Event::default() }, None)
  }

  /// Whether an agent can have this name no more. The session keeps files of its own beside the agents, such as its socket. The disk is asked too: it can hold the folder of `main` as that of `Main`, and a log
  /// there is never written over.
  fn reserved(&self, name: &str) -> bool {
    WORDS.contains(&name) || find(&self.agents, name).is_some() || Log::stands(&self.folder.join(name).join("log")) || Log::remains(&self.folder.join(name).join("log")).map_or(true, |left| !left.is_empty()) || fs::symlink_metadata(self.folder.join(name)).is_ok_and(|one| !one.is_dir())
  }

  /// Give an agent another name. All that has its first one keeps that, and no other agent gets either of the two.
  fn rename(&mut self, (client, key): (u64, String), who: &str, (to, name): (&str, &str)) -> Result<()> {
    let own = format!("{who} {key}");
    let Some(session) = self.agents.get(to) else { return self.put(client, &refused(&key, &format!("no agent is named {to}"))) };
    // A line that comes again changes nothing, since the agent can have another name since.
    let (was, heard) = (Rc::clone(&session.name), session.kept(&own)?);
    let why = if heard {
      None
    } else if name.is_empty() || plain(name) != name || WORDS.contains(&name) {
      Some(format!("{name:?} is no name for an agent: take up to {LABEL} letters, numbers and dashes"))
    } else if self.agents.values().any(|session| *session.id != *to && session.is(name)) {
      Some(format!("another agent has the name {name}, or had it: take another one"))
    } else {
      self.full.clone()
    };
    if let Some(why) = why {
      return self.put(client, &refused(&key, &why));
    }
    if let Some(session) = self.agents.get_mut(to) {
      session.hear(Event { key: Some(own), said: text(&("named", name, who)), client: Some((client, key)), ..Event::default() }, None)?;
      if !heard && !session.ended() && session.halted.is_none() {
        session.takes_name(name);
        for one in self.clients.values_mut().filter(|one| *was != *name && one.caller.from.is_some()) {
          one.put(&json!({"named": {"was": &*was, "is": name}}));
        }
      }
    }
    Ok(())
  }

  /// End an agent, or let it rest. One that is gone has ended.
  fn end(&mut self, (client, key): (u64, &str), to: &str, how: End) -> Result<()> {
    if to == MAIN {
      let name = self.agents.get(MAIN).map_or(MAIN, |first| &*first.name).to_owned();
      return self.put(client, &refused(key, &format!("{name} is where people come in, so it stays")));
    }
    let row = match self.agents.get_mut(to) {
      None if how == End::Rest => return self.put(client, &refused(key, &format!("no agent is named {to}"))),
      Some(session) if how == End::Rest => match session.lay(now())? {
        Ok(row) => row,
        Err(why) => return self.put(client, &refused(key, &why)),
      },
      Some(session) => {
        session.finish()?;
        if how == End::Delete {
          session.stand = Stand::Gone;
        }
        session.row
      }
      None => 0,
    };
    let told = |agent: &str| json!({"kept": key, "agent": agent, "row": row}).to_string();
    match self.agents.get_mut(to) {
      Some(session) => session.wants.push(Want::Tell(client, told(&session.name))),
      None => self.put(client, &told(to))?,
    }
    Ok(())
  }

  /// The disk holds the log of an agent up to a row. What waited for that goes first, then what came for the agent meanwhile.
  fn synced(&mut self, agent: &Rc<str>, row: i64, wants: Vec<Want>) -> Result<()> {
    let Some(session) = self.agents.get_mut(&**agent) else { return Ok(()) };
    session.synced = row;
    let late = session.late.take().unwrap_or_default();
    self.wanted(agent, wants)?;
    for done in late {
      self.came(Came::Of(Rc::clone(agent), done))?;
    }
    Ok(())
  }

  fn took(&mut self, agent: &str, done: Done) -> Result<()> {
    let set = matches!(&done, Done::Ended { call, .. } if self.agents.get(agent).and_then(|session| session.open.get(call)).is_some_and(|said| kind(said) == "config"));
    if set {
      self.look()?;
    }
    if let Some(session) = self.agents.get_mut(agent) {
      session.took(done)?;
    }
    Ok(())
  }

  fn came(&mut self, came: Came) -> Result<()> {
    match came {
      Came::Checked(tried) => self.checked(tried)?,
      Came::Ready(got) => self.build.ready(got)?,
      Came::Synced { agent, row, wants, got } => {
        if let Err(why) = got.map_err(Fault)? {
          disk::note(&format!("the last commits of {agent} stay beside its log: {why}"));
        }
        self.synced(&agent, row, wants)?;
      }
      Came::Of(agent, done) => self.took(&agent, done)?,
      Came::Client { socket, stream } => {
        self.jobs.push(Job::Accept(socket));
        if let Some(stream) = stream.map(Rc::new) {
          // macOS gives 8 KB, and each part more waits for a round of this loop. When it is refused, only that is so.
          let _wide = set_socket_send_buffer_size(&*stream, ROOM);
          self.came += 1;
          self.clients.insert(self.came, Client::new(Rc::clone(&stream), Caller::new(self.people.owner())));
          self.jobs.push(Job::Receive { client: self.came, stream, rest: Vec::new(), most: None });
        }
      }
      Came::Heard { client, lines: Some((end, text)) } => self.heard(client, end, text)?,
      Came::Heard { client, lines: None } | Came::Sent { client, well: false, .. } => drop(self.clients.remove(&client)),
      Came::Sent { client, well: true, bytes } => {
        if let Some(one) = self.clients.get_mut(&client) {
          one.sent(bytes);
        }
        self.resume(client)?;
      }
      Came::Begins { who, line, answers } => self.begins(&who, line, answers)?,
      Came::Looked { client, key, got } => {
        if let Some(one) = self.clients.get_mut(&client) {
          one.looks -= 1;
        }
        self.put(client, &match got {
          Ok((name, value)) => json!({"seen": key, name: value}).to_string(),
          Err(why) => refused(&key, &why),
        })?;
        self.resume(client)?;
      }
      Came::First(got) => {
        got.unwrap_or_else(|why| disk::note(&format!("the first model stays the default: {why}")));
        self.look()?;
        for (client, who, line) in self.early.take().into_iter().flatten() {
          self.speaks(client, &who, &line)?;
        }
      }
      Came::Listed { folder, whole, got } => self.listed(folder, whole, got),
      Came::Sought { client, key, got } => self.sought(client, &key, got)?,
      Came::Shown { asked, value } => self.shown(&asked, &value)?,
      Came::Cleared => {}
      Came::Stood(rows, got) => {
        self.stood.0 = Some(rows);
        got.unwrap_or_else(|why| disk::note(&why));
      }
    }
    Ok(())
  }

  /// Set aside the log that is damaged, when that is why the loop ended. To look at one reads all of it, and people wait meanwhile, so it is the one
  /// that the fault names, and each one only when it names none.
  fn mend(&self, why: &Fault) {
    let logs = self.agents.keys().map(|name| (name, self.folder.join(name).join("log")));
    let (named, others): (Vec<_>, Vec<_>) = logs.partition(|(_, log)| why.0.contains(&*log.to_string_lossy()));
    let looks = if named.is_empty() && harmed(why) { others } else { named };
    for (name, log) in looks {
      match Log::mend(&log) {
        Ok(true) => disk::note(&format!("the log of {name} is damaged, so the next start goes on from its spare")),
        Ok(false) => {}
        Err(why) => disk::note(&format!("the log of {name} cannot be looked at: {why}")),
      }
    }
  }

  /// Whether nobody looks on, and no agent needs this process.
  fn idle(&self) -> bool { self.clients.is_empty() && self.agents.values().all(Session::needs_nothing) }

  /// When this process ends as long as nothing comes. A kill at any moment loses nothing, so neither does this, and whoever wants the session
  /// next starts one.
  fn closes(&self) -> f64 {
    let after = self.home.config.close();
    // The client that started it needs a moment until it is here.
    if after < 0.0 { f64::INFINITY } else { self.used + (after * 60.0).max(SOON) }
  }

  /// How long nothing can be due but what the loop waits for.
  fn rest(&self) -> Duration {
    if self.looked <= 0.0 {
      return Duration::ZERO;
    }
    if self.full.is_some() {
      return Duration::from_secs_f64(LOOK);
    }
    // An agent that must not step now is late for nothing. With its time counted, this loop would never let what it waits for run.
    let holds = self.holds();
    let due = self.agents.values().filter(|session| !holds && (!self.crowded || session.wakes())).filter_map(Session::clock).fold(self.people.due().min(self.closes()), f64::min);
    let goes = self.agents.values().filter(|session| session.idle(now()) && session.saved()).map(leaves);
    let due = goes.fold(due, f64::min);
    let (watched, works) = (self.clients.values().any(|one| one.caller.from.is_some()), self.agents.values().any(|session| session.open.values().any(|said| flows(said))));
    let writes = self.agents.values().any(|session| session.open.values().any(|said| kind(said) == "reply"));
    // What a question to the people waits for can come by a file, with nobody who looks on.
    let asks = self.agents.values().any(|session| session.open.values().any(|said| kind(said) == "ask"));
    Duration::from_secs_f64((due - now()).clamp(0.0, if writes || watched && works { 0.1 } else if watched || works || self.crowded || self.running.untold() { LOOK } else if asks { 5.0 } else { 60.0 }))
  }

  /// What each client has not read yet. The logs are the only queue, so a slow client costs no memory.
  fn sends(&mut self) -> Result<()> {
    self.pays()?;
    let halted = self.agents.values().filter_map(|session| self.full.as_ref().or(session.halted.as_ref()).map(|why| (session.name.to_string(), why.clone()))).collect();
    let stands = (halted, self.agents.values().filter_map(|session| Some((session.name.to_string(), session.plays()?))).collect());
    for (id, client) in &mut self.clients {
      if client.sending {
        continue;
      }
      let mut bytes = mem::take(&mut client.said);
      if let Some(mut from) = client.caller.from.take() {
        if let Some(last) = client.caller.last.take() {
          bytes.extend_from_slice(br#"{"open":["#);
          for session in self.agents.values().filter(|session| session.born.is_some()) {
            let works = *session.id == *MAIN || !session.open.is_empty() || session.waits.now != "{}";
            from.entry(session.id.to_string()).or_insert(if works { session.synced.saturating_sub(last) } else { session.synced });
            let before = bytes.len();
            session.log.open_entries(Out { also: &session.also, to: &mut bytes })?;
            if bytes.len() > before {
              bytes.push(b',');
            }
          }
          if bytes.ends_with(b",") {
            bytes.pop();
          }
          bytes.extend_from_slice(format!("],\"rows\":{}}}\n", json!(from)).as_bytes());
        }
        for session in self.agents.values() {
          // A copy holds the rows of its source, which are read there.
          let Some(born) = session.born else { continue };
          let place = if let Some(place) = from.get_mut(&*session.id) { place } else { from.entry(session.id.to_string()).or_default() };
          *place = (*place).max(born - 1);
          if *place < session.synced {
            *place = session.log.entries((*place, session.synced), 500, Out { also: &session.also, to: &mut bytes })?;
          }
        }
        client.caller.from = Some(from);
        client.said = bytes;
        changes(client, &self.agents, &self.home.config, self.read)?;
        if client.stands != stands {
          client.put(&json!({"halted": stands.0, "plays": stands.1}));
          client.stands.clone_from(&stands);
        }
        if let Some((of, most)) = client.caller.view.take() {
          view(client, &self.agents, &of, (None, most))?;
        }
        bytes = mem::take(&mut client.said);
      }
      ends(client, &self.agents, &mut bytes);
      let last = client.caller.stage == Stage::Ends;
      if bytes.is_empty() && !last {
        client.said = bytes;
        continue;
      }
      client.sending = true;
      self.jobs.push(Job::Send { client: *id, stream: Rc::clone(&client.stream), bytes, last });
    }
    Ok(())
  }
}

/// The agent that is called so, or was.
fn find<'a>(agents: &'a BTreeMap<String, Session>, name: &str) -> Option<&'a Session> {
  agents.get(name).filter(|session| !session.ended()).or_else(|| agents.values().filter(|session| session.is(name)).max_by_key(|session| !session.ended()))
}

/// What a label can give as the name of an agent.
fn plain(label: &str) -> String {
  label.chars().take(LABEL).map(|c| if c.is_alphanumeric() { c } else { '-' }).collect()
}

/// Give the last line of each question whose rows the client has. One who reads no rows gets it at once, and so does who asked an agent that is gone.
fn ends(client: &mut Client, agents: &BTreeMap<String, Session>, to: &mut Vec<u8>) {
  let from = client.caller.from.as_ref();
  let has = |agent: &str, row| from.filter(|_| agents.contains_key(agent)).and_then(|from| from.get(agent)).is_none_or(|place| *place >= row);
  for (.., line) in client.ends.extract_if(.., |(agent, row, _)| has(agent, *row)) {
    to.extend_from_slice(line.as_bytes());
    to.push(b'\n');
  }
}

/// What changed for a client that reads along, of what no row holds.
fn changes(client: &mut Client, agents: &BTreeMap<String, Session>, config: &Config, read: u64) -> Result<()> {
  let live = |session: &Session| !session.ended() && session.born.is_some();
  for session in agents.values().filter(|session| live(session)) {
    let agent = &*session.name;
    let heard = client.heard.get(&*session.id).copied().unwrap_or(0);
    if session.news > heard {
      if session.waits.n > heard {
        client.put(&One("waits", One(agent, serde_json::from_str::<&RawValue>(&session.waits.now)?)));
      }
      if session.commands > heard && let orders = session.orders()? && !orders.is_null() {
        client.put(&One("commands", One(agent, orders)));
      }
      if session.works.n > heard {
        client.put(&One("agents", One(agent, serde_json::from_str::<&RawValue>(&session.works.now)?)));
      }
      client.heard.insert(session.id.to_string(), session.news);
    }
    for (call, _) in session.open.iter().filter(|(_, said)| flows(said)) {
      let from = client.flows.entry((session.id.to_string(), call.clone())).or_default();
      if let Some((text, upto)) = session.flow(call, *from) {
        *from = upto;
        client.put(&One("flow", (agent, call, text)));
      }
    }
  }
  client.flows.retain(|(agent, call), _| agents.get(agent).is_some_and(|session| session.open.contains_key(call)));
  let gone: Vec<String> = client.heard.keys().filter(|agent| !agents.get(*agent).is_some_and(live)).cloned().collect();
  for agent in gone {
    client.put(&json!({"agents": {agents.get(&agent).map_or(&*agent, |session| &*session.name): null}}));
    client.heard.remove(&agent);
  }
  if client.config != read {
    client.put(&json!({"config": config.said()}));
    client.config = read;
  }
  Ok(())
}

/// How much of what the model of an agent reads is what, or the text of one part before its turns.
fn context(session: &Session, key: &str, part: Option<&str>) -> Result<String> {
  Ok(match part {
    None => json!({"seen": key, "context": session.context()?}).to_string(),
    Some(name) => session.part(name)?.map_or_else(|why| refused(key, &why), |text| json!({"seen": key, "part": text}).to_string()),
  })
}

/// Give a client the end of the past of a view, before the rows that he has. Each agent gives the last of its rows, so one number for each says
/// where the next part goes on. A copy shows what it took over in its own view alone: beside its source each row would stand twice.
fn view(client: &mut Client, agents: &BTreeMap<String, Session>, of: &str, (before, most): (Option<&BTreeMap<String, i64>>, usize)) -> Result<()> {
  let mut sides = Vec::new();
  let all = agents.get(MAIN).is_some_and(|first| first.is(of));
  for session in agents.values().filter(|session| all || session.is(of)) {
    let upto = before.map_or(Some(session.synced + 1), |before| before.iter().find(|(name, _)| session.is(name)).map(|(_, row)| *row));
    let Some((born, upto)) = session.born.zip(upto) else { continue };
    let rows = session.log.shows((if session.is(of) { 0 } else { born }, upto), !session.is(of), most + 1)?;
    sides.push((session, upto, rows.into_iter().peekable()));
  }
  // Newest first, so what is too much is what is oldest.
  let (mut past, mut size) = (Vec::new(), 0);
  while past.len() < most {
    let newest = sides.iter_mut().filter_map(|(session, upto, rows)| rows.peek().copied().map(|(row, at)| (at, row, session, upto, rows)));
    let Some((_, row, session, upto, rows)) = newest.max_by(|one, other| one.0.total_cmp(&other.0)) else { break };
    let mut entry = Vec::new();
    session.log.entry(row, Out { also: &session.also, to: &mut entry })?;
    size += entry.len();
    if size > PAST && !past.is_empty() {
      break;
    }
    rows.next();
    *upto = row;
    past.push(entry);
  }
  past.reverse();
  let left: BTreeMap<&str, i64> = sides.iter_mut().filter_map(|(session, upto, rows)| rows.peek().map(|_| (&*session.name, *upto))).collect();
  client.said.extend_from_slice(br#"{"past":["#);
  client.said.extend_from_slice(&past.join(&b","[..]));
  let rows: Option<BTreeMap<&str, i64>> = client.caller.from.as_ref().map(|from| from.iter().map(|(agent, row)| (agents.get(agent).map_or(&**agent, |session| &*session.name), *row)).collect());
  client.said.extend_from_slice(format!("],\"view\":{},\"before\":{},\"rows\":{}}}\n", json!(of), json!(Some(left).filter(|left| !left.is_empty())), json!(rows)).as_bytes());
  Ok(())
}

/// Ready once the process that started this daemon is gone, which the end of stdin says. A daemon that serves more than one run never is.
async fn alone(once: bool) -> Result<()> {
  if !once {
    return pending().await;
  }
  apart(|| io::copy(&mut io::stdin().lock(), &mut io::sink()).map_err(|why| format!("stdin: {why}"))).await.map(drop).map_err(Fault)
}

/// Live until a log fails, or, for the daemon of one run, until the process that started it is gone. A kill at any moment ends it as well as
/// anything else does.
pub(crate) async fn live(mut host: Host, socket: UnixListener, once: bool) -> Result<()> {
  let ended = serve(&mut host, socket, once).await;
  if let Err(why) = &ended {
    host.mend(why);
  }
  ended
}

/// When an idle agent leaves its place though nobody waits for one. People come in at the main one and wait while it opens, which takes longer for a
/// large memory, so that one stays as many times longer as its memory holds 32 MB.
fn leaves(session: &Session) -> f64 {
  let times = if *session.id == *MAIN { (session.holds() >> 25).max(1) } else { 1 };
  session.at + Duration::from_secs(STAYS * times).as_secs_f64()
}

/// Whether a fault can come from a damaged log, by the words of SQLite.
fn harmed(why: &Fault) -> bool { ["malformed", "not a database", "disk I/O error"].iter().any(|word| why.0.contains(word)) }

async fn serve(host: &mut Host, socket: UnixListener, once: bool) -> Result<()> {
  let mut work = Pool::new();
  work.push(run(Job::Accept(Rc::new(socket))));
  let (mut gone, mut last) = (pin!(alone(once).fuse()), None::<f64>);
  loop {
    // Who began the run is gone once it was stopped, and the one who stopped it still waits for the word that it did.
    if last.is_some_and(|last| host.clients.is_empty() || now() > last + LAST.as_secs_f64()) { return Ok(()); }
    for job in host.due()? {
      work.push(run(job));
    }
    if now() >= host.closes() {
      return Ok(());
    }
    let came = select_biased! {
      end = gone => { end?; last = Some(now()); None }
      came = work.next().fuse() => Some(came),
      () = sleep(host.rest().min(if last.is_some() { LAST } else { Duration::MAX })).fuse() => None,
    };
    if let Some(came) = came {
      host.came(came)?;
    }
  }
}
