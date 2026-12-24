//! furb: sessions that you share with models and with whom you invite. Each reply of a model is a program that runs at once.
mod far;
mod sessions;
mod talk;

use crate::far::Far;
use clap::{Args, CommandFactory as _, builder::NonEmptyStringValueParser, Parser, Subcommand, error::ErrorKind};
use compio::{driver::ProactorBuilder, net::UnixListener, runtime::Runtime, time::{sleep, timeout}};
use furb_agent::Interpreter;
use furb_config::{Config, Shipped, Wish, near};
use furb_machine::{Fault, Result, files::{Places, digest}, job};
use furb_protocol::{Daemon, Site};
use furb_session::{Build, Session};
use serde_json::{Value, json};
use std::{env, fs::{self, Permissions}, io::{self, IsTerminal as _, Write as _}, os::unix::{fs::{FileTypeExt as _, PermissionsExt as _}, net::SocketAddr, process::CommandExt as _}, path::{self, Path, PathBuf}, process::{self, ExitCode}, rc::Rc, time::Duration};

/// So many things at once can wait for the machine. A thread begins with the first that needs it, and goes when it had nothing to do.
const THREADS: usize = 4096;
/// So long at most a daemon waits for the lock of the one before it.
const HELD: Duration = Duration::from_secs(10);

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  site: Site,
}

/// The folder of this furb: the nearest one above its program that holds `crates/furb-agent/text/engine.py`. That is the repository for a build in it,
/// and the folder of the program for a folder that was copied anywhere.
fn own() -> Result<PathBuf> {
  // A link to furb, such as one in a folder of the PATH, stands for the furb that it names.
  let program = furb_protocol::program().and_then(|called| fs::canonicalize(called).map_err(Fault::at("furb")))?;
  let folder = program.ancestors().find(|folder| folder.join("crates/furb-agent/text/engine.py").is_file()).map(Path::to_path_buf);
  folder.ok_or_else(|| Fault(format!("no folder above {} holds crates/furb-agent/text/engine.py: keep furb in its folder, or name that folder in FURB_ROOT", program.display())))
}

/// Which furb this is: its version, with the commit that the folder of a landing or of a release bears, or the folder of any other build.
fn version() -> Result<String> {
  let root = env::var_os("FURB_ROOT").map_or_else(own, |root| Ok(root.into()))?;
  let root = fs::canonicalize(&root).map_err(Fault::at(&root))?;
  let name = root.file_name().unwrap_or_default().to_string_lossy();
  let commit = name.rsplit('-').next().filter(|sign| sign.len() == 9 && sign.bytes().all(|one| one.is_ascii_hexdigit()));
  Ok(format!("furb {} ({})", env!("CARGO_PKG_VERSION"), commit.map_or_else(|| root.display().to_string(), str::to_owned)))
}

/// Makes the folder of a session. What people and models say to each other is for this person alone.
fn private(session: &Path) -> Result<()> {
  let all = session.parent().unwrap_or(session);
  fs::create_dir_all(session).map_err(Fault::at(session))?;
  fs::set_permissions(all, Permissions::from_mode(0o700)).map_err(Fault::at(all))
}

/// The name of a session, which is made from what it stands for.
fn named(whole: &[u8]) -> String {
  digest(whole).chars().take(12).collect()
}

impl Here {
  /// The place of a session, with its folder.
  fn new(folder: &Path, beside: Option<&str>) -> Result<Self> {
    Self::find(folder, beside)?.made()
  }

  /// The same, once its folder stands.
  fn made(self) -> Result<Self> {
    // The system takes the path of a socket up to about 100 bytes, so a longer one is refused before a daemon ends of it with nobody to hear.
    let socket = self.site.socket();
    SocketAddr::from_pathname(&socket).map_err(|why| Fault(format!("{} has {} bytes, which is too long for a socket ({why}): let FURB_HOME name a folder with a shorter path", socket.display(), socket.as_os_str().len())))?;
    private(&self.site.session)?;
    sessions::follow(&self)?;
    Ok(self)
  }

  /// The place of a session, whether one stands there or not. It makes nothing.
  fn find(folder: &Path, beside: Option<&str>) -> Result<Self> {
    Self::on(folder, beside, env::var_os("FURB_ROOT").map_or_else(own, |root| Ok(root.into()))?)
  }

  /// The same on the texts in `root`.
  fn on(folder: &Path, beside: Option<&str>, root: PathBuf) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault("HOME names no folder".to_owned()))?);
    let moved = env::var_os("FURB_HOME").map(PathBuf::from);
    // FURB_HOME moves all that furb keeps, so a check never meets the settings of the person.
    let mine = moved.as_ref().map_or_else(|| home.join(".config/furb/furb.toml"), |place| place.join("furb.toml"));
    let place = moved.unwrap_or_else(|| home.join(".furb"));
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = sessions::of(&place.join("sessions"), &folder, named(folder.as_os_str().as_encoded_bytes()));
    if let Some(beside) = beside {
      name = format!("{name}-{beside}");
    }
    let session = place.join("sessions").join(name);
    let site = Site { stays: sessions::stays(&session, beside), session, folder, beside: beside.map(str::to_owned) };
    Ok(Self { shipped: Shipped { root, home: place, mine, own: site.session.join("furb.toml") }, home, site })
  }

  /// The daemon for a word to this session. That of a run ends with who started it, so none is started there.
  fn daemon(&self) -> Daemon<'_> {
    Daemon::new(&self.site, self.site.stays)
  }

  fn places(&self) -> Places {
    Places { folder: self.site.folder.clone(), home: self.home.clone(), furb: self.shipped.root.clone(), kept: self.shipped.home.clone(), own: None }
  }

  /// The settings of now, as one that looks at the files alone sees them.
  fn config(&self) -> Config {
    Config::read(&self.shipped, &self.places())
  }

  /// Change a setting in the file that `place` names, and say what changed.
  fn set(&self, place: &str, key: &str, value: &str) -> Result<String> {
    let wish = Wish { key: key.to_owned(), value: Value::String(value.to_owned()), place: place.to_owned() };
    self.config().set(&wish).map_err(Fault)
  }

  /// The folder of the interpreter: the one that a person names, else that of a furb that was copied, else the one that `build.sh` fills.
  fn interpreter(&self) -> Result<PathBuf> {
    let own = self.shipped.root.join("crates/furb-agent/interpreter");
    let folders = env::var_os("FURB_INTERPRETER").map_or_else(|| vec![own.clone(), self.cache().join("interpreter")], |named| vec![named.into()]);
    let (mut lacks, build) = (Vec::new(), own.join("build.sh"));
    for folder in &folders {
      let Some(gone) = ["interpreter.wasm", "library.json"].map(|name| folder.join(name)).into_iter().find(|file| !file.is_file()) else { return Ok(folder.clone()) };
      lacks.push(gone.display().to_string());
    }
    let way = if build.is_file() { format!("Make it with {} {}", build.display(), folders.last().unwrap_or(&own).display()) } else { "Copy the folder of furb here again, whole".to_owned() };
    Err(Fault(format!("the Python that furb runs its agents in is missing: there is no {}. {way}, or name in FURB_INTERPRETER a folder that holds interpreter.wasm and library.json", lacks.join(" and no "))))
  }

  /// The folder that keeps the compiled interpreter.
  fn cache(&self) -> PathBuf {
    self.home.join(".cache/furb-v2")
  }

  /// The words that open one more window on this session, or on a far one, from any folder and with any environment.
  fn words(&self, program: &Path, far: Option<&str>) -> Result<Vec<String>> {
    let mut words = vec!["/usr/bin/env".to_owned()];
    for name in ["HOME", "FURB_HOME", "FURB_ROOT", "FURB_INTERPRETER"] {
      if let Some(place) = env::var_os(name) {
        words.push(format!("{name}={}", path::absolute(&place).map_err(Fault::at(Path::new(&place)))?.display()));
      }
    }
    words.push(program.display().to_string());
    match far {
      Some(far) => words.push(far.to_owned()),
      None => words.extend(["--in".to_owned(), self.site.session.file_name().unwrap_or_default().to_string_lossy().into_owned()]),
    }
    Ok(words)
  }

  /// Open the window on this session, or on one of another machine. Its folder here then holds what the window keeps, and no log.
  #[expect(clippy::disallowed_methods, reason = "the window starts the program and waits for it, or this process becomes the furb of before")]
  fn open(mut self, far: Option<&Far>, agent: Option<&str>) -> Result<()> {
    furb_machine::goes_first();
    let name = far.map(Far::name);
    let trial = env::var_os(furb_window::TRIAL).map(PathBuf::from);
    // A person went back from this furb, and its window can be what is broken.
    if name.is_none() && trial.is_none() && let Some(root) = Build::rolled(&self.shipped.home, &self.site.session).filter(|root| *root != self.shipped.root) {
      let (furb, session) = (root.join("furb"), self.site.session.file_name().unwrap_or_default());
      let agent = agent.map(|agent| ["--agent", agent]).into_iter().flatten();
      return Err(Fault::at(&furb)(process::Command::new(&furb).env_remove("FURB_ROOT").arg("--in").arg(session).args(agent).exec()));
    }
    let program = furb_protocol::program()?;
    let words = self.words(&program, name.as_deref())?;
    let open = far.map_or_else(|| json!({"open": self.site.folder, "session": self.site.beside}), |far| json!({"open": far.folder}));
    if let Some(name) = &name {
      self.site.session = self.shipped.home.join("far").join(named(name.as_bytes()));
      private(&self.site.session)?;
    }
    if let Some(folder) = &trial {
      self.site.session.clone_from(folder);
    }
    let link = |asks| far.map_or_else(|| {
      let mut near = process::Command::new(&program);
      near.arg("socket").env_remove(furb_window::TRIAL); // the daemon that it can start is no trial, nor what that starts
      near
    }, |far| far.ssh(asks));
    let (places, interpreter, cache) = (self.places(), self.interpreter()?, self.cache());
    furb_window::open(&furb_window::Here { site: &self.site, shipped: &self.shipped, places: &places, interpreter: &interpreter, cache: &cache, link: &link, open: &open.to_string(), far: name.as_deref(), agent, words: &words, trial: trial.is_some() })
  }
}

/// How a build comes to a session: to serve it, to play a trial in a folder, as a newer one that opens a copy in a folder, or as the one
/// before, with the program that a newer one stands in.
#[derive(Clone, Copy)]
enum Comes<'a> {
  Itself,
  Trial(&'a Path),
  Take(&'a Path),
  Back(&'a Path),
}

#[expect(clippy::exit, reason = "a fault ends with 1, and nothing is open here that an end could cut")]
fn fits(here: &Here) -> Result<()> {
  let all = furb_session::fits(&here.site.session, &here.places(), &here.shipped, || Interpreter::new(&here.interpreter()?, &here.cache()))?;
  if all { Ok(()) } else { process::exit(3) }
}

fn serve(here: &Here, comes: Comes) -> Result<()> {
  let site = &here.site;
  // Nobody waits for a trial.
  if matches!(comes, Comes::Itself | Comes::Back(_)) {
    furb_machine::goes_first();
  }
  // A daemon that became this one left it the supervisors of what runs.
  job::reap().map_err(Fault::at(&site.session))?;
  // Each command, reply and write that is under way waits in a thread of this pool. At its usual bound of 256 the daemon heard nobody any more.
  let pool = ProactorBuilder::new().thread_pool_limit(THREADS).to_owned();
  let runtime = Runtime::builder().with_proactor(pool).build().map_err(Fault::at(&site.session))?;
  let interpreter = || -> Result<Rc<Interpreter>> { Ok(Rc::new(Interpreter::new(&here.interpreter()?, &here.cache())?)) };
  let from = match comes {
    Comes::Itself => None,
    Comes::Back(program) => Some(program),
    Comes::Trial(folder) => return runtime.block_on(furb_session::test_on_past(folder, interpreter()?)),
    Comes::Take(folder) => {
      furb_session::copy(&site.session, folder)?;
      let session = Session::new(folder.to_owned(), here.places(), here.shipped.clone(), interpreter()?)?;
      return print(&json!(runtime.block_on(session.take())?).to_string());
    }
  };
  // The lock stays taken for some milliseconds after a daemon became this one: 10 of 35 starts met it so.
  let free = async {
    loop {
      if let Some(lock) = site.lock().transpose() {
        return lock;
      }
      sleep(Duration::from_millis(10)).await;
    }
  };
  let Ok(lock) = runtime.block_on(timeout(HELD, free)) else { return Err(Fault("another daemon serves this session".to_owned())) };
  let lock = lock?;
  Site::serves(&lock)?;
  let build = Build::begin(&site.session, &here.shipped.root, from)?;
  let shipped = Shipped { root: build.texts().to_owned(), ..here.shipped.clone() };
  let served = runtime.block_on(async {
    let places = Places { furb: shipped.root.clone(), ..here.places() };
    let session = Session::new(site.session.clone(), places, shipped, interpreter()?)?.on(build);
    let socket = site.socket();
    match fs::symlink_metadata(&socket) {
      Ok(found) if found.file_type().is_socket() => fs::remove_file(&socket).map_err(Fault::at(&socket))?,
      Ok(_) => return Err(Fault(format!("{} is no socket, and furb changed nothing. Move it away, then start furb again", socket.display()))),
      Err(why) if why.kind() == io::ErrorKind::NotFound => {}
      Err(why) => return Err(Fault::at(&socket)(why)),
    }
    sessions::keep(here)?;
    far::keep(&here.shipped.home, &here.shipped.root).map_err(Fault::at(&here.shipped.home))?;
    let listener = UnixListener::bind(&socket).await.map_err(Fault::at(&socket))?;
    session.live(listener, !site.stays).await?;
    // One that rests has no job, but what a command left behind, such as a server, that somebody still uses.
    if site.stays { Ok(()) } else { talk::stop_jobs(&site.session).map_err(Fault::at(&site.session)) }
  });
  if let Err(why) = &served {
    Build::failed(&why.to_string())?;
  }
  served
}

/// The session that a command means: the one that `--in` names, else that of this folder.
struct At<'a>(Option<&'a str>);

impl At<'_> {
  fn here(&self) -> Result<Here> {
    self.0.map_or_else(|| Here::new(Path::new("."), None), sessions::named)
  }

  /// The one that hears what a person says. With no name it is that of this folder, and he is told when others run there.
  fn meant(&self) -> Result<Here> {
    self.0.map_or_else(sessions::meant, sessions::named)
  }
}

/// Sessions that you share with models and with whom you invite. Each reply of a model is a program that runs at once. With no words the window opens on
/// the session of this folder, and `furb <machine>:<folder>` opens it on a session of another machine, by ssh
#[derive(Parser)]
#[command(name = "furb", override_usage = "furb [--in <SESSION>] [--agent <AGENT>]\n       furb <MACHINE>:<FOLDER> [--agent <AGENT>]\n       furb [--in <SESSION>] <COMMAND>")]
struct Cli {
  /// The session that the command means, from any folder: its id, how that begins, or the name that `furb sessions rename` gave it
  #[arg(long = "in", value_name = "SESSION")]
  at: Option<String>,
  /// The agent on whose work the window opens, as one more window of the same session
  #[arg(long, value_name = "AGENT")]
  agent: Option<String>,
  /// Print which furb this is, as a report of a fault names it
  #[arg(short = 'V', long, exclusive = true)]
  version: bool,
  #[command(subcommand)]
  command: Option<Command>,
}

#[derive(Subcommand)]
enum Command {
  #[command(flatten)]
  At(InSession),
  #[command(flatten)]
  Alone(Alone),
  /// A machine with its folder, or a word that no command has.
  #[command(external_subcommand)]
  Other(Vec<String>),
}

/// The commands whose session `--in` can name.
#[derive(Subcommand)]
enum InSession {
  /// Ask the session of this folder, and print its answer. What comes by a pipe follows the text
  #[command(after_help = "Example: furb ask \"Which test is the slowest?\"")]
  Ask {
    #[command(flatten)]
    form: Form,
    #[command(flatten)]
    keyed: Keyed,
  },
  /// Say something in the session of this folder, or give it a command and print what came of it.
  #[command(after_help = "Example: furb say /model opus/high")]
  Say(Keyed),
  /// Print each entry of the session of this folder as it comes, as one line of JSON
  #[command(after_help = "Example: furb watch --last 0")]
  Watch {
    /// Print at most so many entries of each agent from before now, and then what comes. Without it all come, the first one first
    #[arg(long, value_name = "N")] last: Option<u32>,
  },
  /// Print all that the model of an agent read and wrote, or what one of its calls gave
  #[command(after_help = "Example: furb log main bash12")]
  Log {
    /// The agent
    #[arg(default_value = furb_protocol::MAIN)]
    agent: String,
    /// The call, by the name that it has there
    call: Option<String>,
  },
  /// Stop all that goes on in the session of this folder
  #[command(after_help = "Example: furb stop")]
  Stop,
  /// End the daemon of the session of this folder when it hangs, and let the session go on. Nothing is lost
  #[command(after_help = "Example: furb restart")]
  Restart,
  /// Open the session of this folder with the furb that worked before this one, when a new one does not. Nothing is lost
  #[command(after_help = "Example: furb rollback")]
  Rollback,
  /// Tell each setting with its value and its source, or one of them, or change one
  #[command(after_help = "Example: furb config model opus/high")]
  Config(Setting),
}

/// The commands that need no session that runs.
#[derive(Subcommand)]
enum Alone {
  /// Give one task to a session of its own, print its answer and leave nothing running. What comes by a pipe follows the text
  #[command(after_help = "Example: furb run --model opus/high \"Repair the test that fails\"")]
  Run {
    /// The model for this task alone
    #[arg(long)]
    model: Option<String>,
    #[command(flatten)]
    form: Form,
    #[command(flatten)]
    words: Words,
  },
  /// List the sessions of this machine. `furb --in <session> [<command>]` reaches one by its id or its name, from any folder
  #[command(after_help = "Example: furb sessions")]
  Sessions {
    /// Print JSON, for a program, with how each session stands: ended, silent, halted, asks, works, paused or rests
    #[arg(long, global = true)]
    json: bool,
    /// Print the list again each time that it changes, until the input ends
    #[arg(long, requires = "json")]
    watch: bool,
    #[command(subcommand)]
    act: Option<Act>,
  },
  /// Go on in this folder with a session whose own folder is gone, as after a move to another disk. A new name on the same disk needs no word
  #[command(after_help = "Example: furb move 0123456789ab")]
  Move {
    /// The name of the session, or how it begins, as `furb sessions` tells it
    session: String,
  },
  /// Run the daemon of the session of a folder. furb starts it by itself
  #[command(after_help = "Example: furb serve .")]
  Serve(Served),
  /// Carry a window to a session. A window starts it, and ssh does for `furb <machine>:<folder>`
  #[command(after_help = "Example: furb socket")]
  Socket { person: Option<String> },
  /// Run the job of a folder to its end. The daemon starts it by itself
  #[command(after_help = "Example: furb keep ~/.furb/sessions/0123456789ab/main/jobs/bash12")]
  Keep { folder: PathBuf },
  /// Compile the interpreter of a folder for another machine, as a copy of furb brings it
  #[command(after_help = "Example: furb compile interpreter aarch64-unknown-linux-gnu")]
  Compile { folder: PathBuf, target: String },
  /// Play a trial in a folder. A daemon says this to a build of furb, as the two that follow
  #[command(hide = true)]
  Try { at: PathBuf, #[command(subcommand)] serve: Serve },
  /// Open a copy of a session in a folder, as a newer build
  #[command(hide = true)]
  Take { at: PathBuf, #[command(subcommand)] serve: Serve },
  /// Say of each agent in use in a session whether it takes the texts of this build. It ends with 3 when one does not
  #[command(hide = true)]
  Fits { #[command(subcommand)] serve: Serve },
  /// Serve a session again as the build before, with the program that a newer one stands in and the folder of its own texts
  #[command(hide = true)]
  Back { program: PathBuf, root: PathBuf, #[command(subcommand)] serve: Serve },
}

/// What `furb sessions` does beside its list.
#[derive(Subcommand)]
enum Act {
  /// Begin one more session in a folder, or with no folder one that works in a place of its own, and print its name
  #[command(after_help = "Example: furb --in $(furb sessions new .)")]
  New { folder: Option<PathBuf> },
  /// Put sessions away: the list leaves them out, and nothing of them ends or goes. The next word of a person there brings one back
  #[command(after_help = "Example: furb sessions archive 0123456789ab")]
  Archive {
    /// Bring them back
    #[arg(long)]
    off: bool,
    /// Each session: its id, how that begins, or a name that it has or had
    #[arg(required = true, value_name = "SESSION")]
    sessions: Vec<String>,
  },
  /// Give a session another name. The older one still finds it
  #[command(after_help = "Example: furb sessions rename 0123456789ab \"red door\"")]
  Rename {
    /// The name is of a model, so it takes no place of one that a person gave
    #[arg(long)]
    made: bool,
    /// The session: its id, how that begins, or a name that it has or had
    session: String,
    /// Its name from now on
    name: String,
  },
}

/// The words with which that build would serve the session.
#[derive(Subcommand)]
enum Serve {
  Serve(Served),
}

/// The session of a folder, or that of one run there.
#[derive(Args)]
struct Served {
  folder: PathBuf,
  run: Option<String>,
}

/// In which form a script gets its answer.
#[derive(Args)]
struct Form {
  /// The type of the answer in the words of Python, such as int, bool, list[str] or dict[str, int]. All but a text is printed as JSON
  #[arg(long = "type", value_name = "TYPE", value_parser = NonEmptyStringValueParser::new())]
  kind: Option<String>,
}

/// What a person says, once however often a script says it.
#[derive(Args)]
struct Keyed {
  /// A name of your own for these words. Said again with it, as by a script that was cut, they count once, and you get what came of the first time
  #[arg(long, value_parser = NonEmptyStringValueParser::new())]
  key: Option<String>,
  #[command(flatten)]
  words: Words,
}

/// What a person says. All after its first word is text, `--help` too, since a text may speak of it.
#[derive(Args)]
struct Words {
  /// What you say
  #[arg(trailing_var_arg = true, allow_hyphen_values = true)]
  text: Vec<String>,
}

/// It works on the files alone, so it needs no daemon, and one that runs sees the change by itself.
#[derive(Args)]
struct Setting {
  /// Change it in your own file, for this project alone
  #[arg(long, group = "place", num_args = 0, default_missing_value = "here")]
  here: Option<String>,
  /// Change it in the file that the project shares
  #[arg(long, group = "place", num_args = 0, default_missing_value = "project")]
  project: Option<String>,
  /// Change it for this session alone
  #[arg(long, group = "place", num_args = 0, default_missing_value = "session")]
  session: Option<String>,
  /// One setting, such as `model`
  key: Option<String>,
  /// What it becomes, or `default`
  #[arg(trailing_var_arg = true, allow_hyphen_values = true)]
  value: Vec<String>,
}

/// What clap says of words that do not fit, with the example of their command.
fn misfit(why: &clap::Error) -> Fault {
  let (cli, told) = (Cli::command(), why.render().to_string());
  let example = env::args().skip(1).find_map(|word| Some(cli.find_subcommand(word)?.get_after_help()?.to_string()));
  Fault(format!("{}\n{}", told.trim_start_matches("error: ").trim_end(), example.unwrap_or_default()))
}

/// Words that clap takes and their command does not.
fn wrong(name: &str, why: &str) -> Fault {
  let mut cli = Cli::command();
  cli.build();
  misfit(&cli.find_subcommand_mut(name).map_or_else(|| Cli::command().error(ErrorKind::InvalidValue, why), |one| one.error(ErrorKind::InvalidValue, why)))
}

impl Words {
  /// The words of a person as one text. None at all is no text, and neither is an option, such as a mistyped one, which no model must read.
  fn said(&self, name: &str) -> Result<String> {
    let option = self.text.first().is_some_and(|word| word.starts_with("--") && !word.contains(char::is_whitespace));
    let text = self.text.join(" ");
    if option || text.trim().is_empty() { Err(wrong(name, "it takes a text, and no other option in front of it")) } else { Ok(text) }
  }

  /// The task of a person: his words, then what comes by a pipe, as in `git diff | furb ask "Is this right?"`.
  fn task(&self, name: &str) -> Result<String> {
    let said = if self.text.is_empty() { String::new() } else { self.said(name)? };
    let piped = talk::piped()?;
    match (said.is_empty(), piped.trim().is_empty()) {
      (true, true) => Err(wrong(name, "it takes a text, from its words or from a pipe")),
      (true, false) => Ok(piped),
      (false, true) => Ok(said),
      (false, false) => Ok(format!("{said}\n\n{piped}")),
    }
  }
}

impl InSession {
  fn call(self, at: &At) -> Result<()> {
    match self {
      Self::Ask { form, keyed: Keyed { key, words } } => words.task("ask").and_then(|text| talk::ask(&at.meant()?, key, form.kind.as_deref(), &text)),
      Self::Log { agent, call } => talk::log(&at.meant()?, &agent, call.as_deref()),
      Self::Say(Keyed { key, words }) => words.said("say").and_then(|text| talk::say(&at.meant()?, key, &text)),
      Self::Watch { last } => talk::watch(&at.meant()?, last),
      Self::Stop => talk::stop(&at.meant()?),
      Self::Restart => talk::restart(&at.meant()?),
      Self::Rollback => {
        let here = at.meant()?;
        talk::rollback(&here)?;
        if io::stdin().is_terminal() && io::stdout().is_terminal() { here.open(None, None) } else { Ok(()) }
      }
      Self::Config(Setting { here, project, session, key, value }) => {
        let (at, place) = (at.here()?, here.or(project).or(session).unwrap_or_default());
        let told = match (key.unwrap_or_default(), value.as_slice()) {
          (key, []) => at.config().told(&key).map_err(Fault)?,
          (key, value) => at.set(&place, &key, &value.join(" "))?,
        };
        print(told.trim_end())
      }
    }
  }
}

impl Alone {
  fn call(self) -> Result<()> {
    match self {
      Self::Run { model, form, words } => talk::run(model.as_deref(), form.kind.as_deref(), &words.task("run")?),
      Self::Sessions { watch: true, act: None, .. } => sessions::watch(),
      Self::Sessions { json, act: None, .. } => print(&sessions::list(json)?),
      Self::Sessions { json, act: Some(Act::New { folder }), .. } => {
        let id = sessions::begin(folder.as_deref())?;
        print(&if json { json!({"id": id, "did": true}).to_string() } else { id })
      }
      Self::Sessions { json, act: Some(Act::Archive { off, sessions }), .. } => {
        let done = if off { "is back in the list" } else { "is archived. furb sessions archive --off brings it back" };
        print(&sessions::each(&sessions, json, done, |one| sessions::archive(one, off))?)
      }
      Self::Sessions { json, act: Some(Act::Rename { made, session, name }), .. } => {
        let by = if made { sessions::By::Model } else { sessions::By::Person };
        print(&sessions::each(&[session], json, &format!("has the name {}", name.trim()), |one| sessions::rename(one, &name, by))?)
      }
      Self::Move { session } => print(&sessions::take(&session)?),
      Self::Serve(Served { folder, run }) => serve(&Here::new(&folder, run.as_deref())?, Comes::Itself),
      Self::Try { at, serve: Serve::Serve(Served { folder, run }) } => serve(&Here::new(&folder, run.as_deref())?, Comes::Trial(&at)),
      Self::Take { at, serve: Serve::Serve(Served { folder, run }) } => serve(&Here::new(&folder, run.as_deref())?, Comes::Take(&at)),
      Self::Fits { serve: Serve::Serve(Served { folder, run }) } => fits(&Here::find(&folder, run.as_deref())?),
      Self::Back { program, root, serve: Serve::Serve(Served { folder, run }) } => serve(&Here::on(&folder, run.as_deref(), root)?.made()?, Comes::Back(&program)),
      Self::Socket { person } => {
        furb_machine::goes_first();
        far::socket(person.as_deref())
      },
      Self::Keep { folder } => Runtime::new().map_err(Fault::at(&folder))?.block_on(job::keep(&folder)).map_err(Fault::at(&folder)),
      Self::Compile { folder, target } => furb_agent::compile(&folder, &target),
    }
  }
}

fn print(text: &str) -> Result<()> {
  writeln!(io::stdout(), "{text}").map_err(Fault::at("the terminal"))
}

/// Do what the words of the command line say. A wrong word is told before anything looks for a session, so it starts no daemon.
fn call(cli: Cli) -> Result<()> {
  let (named, at, agent) = (cli.at.is_some(), At(cli.at.as_deref()), cli.agent.as_deref());
  match cli.command {
    None if cli.version => print(&version()?),
    None => at.here()?.open(None, agent),
    Some(Command::At(_) | Command::Alone(_)) if agent.is_some() => Err(misfit(&Cli::command().error(ErrorKind::ArgumentConflict, "--agent goes with the window, and with no command"))),
    Some(Command::At(command)) => command.call(&at),
    Some(Command::Alone(_)) if named => Err(misfit(&Cli::command().error(ErrorKind::ArgumentConflict, "it takes no --in, since it needs no session that runs"))),
    Some(Command::Alone(command)) => command.call(),
    Some(Command::Other(words)) => match (Far::of(words.first().map_or("", String::as_str)), agent, words.get(1..).unwrap_or_default()) {
      (Some(far), _, []) if !named => Here::find(Path::new("/"), None)?.open(Some(&far), agent),
      // What follows a machine comes as it was typed.
      (Some(far), None, [option, agent]) if !named && option == "--agent" => Here::find(Path::new("/"), None)?.open(Some(&far), Some(agent)),
      (Some(far), None, [agent]) if !named && let Some(agent) = agent.strip_prefix("--agent=") => Here::find(Path::new("/"), None)?.open(Some(&far), Some(agent)),
      _ => {
        let (name, cli) = (words.first().map_or("", String::as_str), Cli::command());
        Err(Fault(format!("no command has the name {name}{}\nfurb --help lists each one", near(name, cli.get_subcommands().filter(|one| !one.is_hide_set()).map(clap::Command::get_name)))))
      }
    },
  }
}

fn main() -> ExitCode {
  let done = match Cli::try_parse() {
    Ok(cli) => call(cli),
    Err(help) if !help.use_stderr() => help.print().map_err(Fault::at("the terminal")),
    Err(why) => Err(misfit(&why)),
  };
  let Err(why) = done else { return ExitCode::SUCCESS };
  if talk::tell(&format!("furb: {why}")).is_err() { ExitCode::from(2) } else { ExitCode::FAILURE }
}
