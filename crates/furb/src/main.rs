//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod far;
mod fault;
mod sessions;
mod talk;

use crate::{far::Far, fault::{Fault, Result}};
use compio::{net::UnixListener, runtime::Runtime, time::{sleep, timeout}};
use furb_agent::Interpreter;
use furb_config::{Config, Known, Shipped, Wish, near};
use furb_machine::{files::{Places, digest}, job};
use furb_protocol::{Daemon, Site};
use furb_session::{Build, Session};
use serde_json::{Value, json};
use std::{env, fs::{self, Permissions}, io::{self, Write as _}, os::unix::{fs::{FileTypeExt as _, PermissionsExt as _}, net::SocketAddr}, path::{Path, PathBuf}, process::{self, ExitCode}, rc::Rc, time::Duration};

/// So long at most a daemon waits for the lock of the one before it.
const HELD: Duration = Duration::from_secs(10);

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  site: Site,
}

/// The folder of this furb: the nearest one above its program that holds `text/engine.py`. That is the repository for a build in it,
/// and the folder of the program for a folder that was copied anywhere.
fn own() -> Result<PathBuf> {
  // A link to furb, such as one in a folder of the PATH, stands for the furb that it names.
  let program = env::current_exe().and_then(fs::canonicalize).map_err(Fault::at("furb"))?;
  let folder = program.ancestors().find(|folder| folder.join("text/engine.py").is_file()).map(Path::to_path_buf);
  folder.ok_or_else(|| Fault::Refused(format!("no folder above {} holds text/engine.py: keep furb in its folder, or name that folder in FURB_ROOT", program.display())))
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
  fn new(folder: &Path, once: Option<&str>) -> Result<Self> {
    Self::find(folder, once)?.made()
  }

  /// The same, once its folder stands.
  fn made(self) -> Result<Self> {
    // The system takes the path of a socket up to about 100 bytes, so a longer one is refused before a daemon ends of it with nobody to hear.
    let socket = self.site.socket();
    SocketAddr::from_pathname(&socket).map_err(|why| Fault::Refused(format!("{} has {} bytes, which is too long for a socket ({why}): let FURB_HOME name a folder with a shorter path", socket.display(), socket.as_os_str().len())))?;
    private(&self.site.session)?;
    Ok(self)
  }

  /// The place of a session, whether one stands there or not. It makes nothing.
  fn find(folder: &Path, once: Option<&str>) -> Result<Self> {
    Self::on(folder, once, env::var_os("FURB_ROOT").map_or_else(own, |root| Ok(root.into()))?)
  }

  /// The same on the texts in `root`.
  fn on(folder: &Path, once: Option<&str>, root: PathBuf) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault::Refused("HOME names no folder".to_owned()))?);
    let moved = env::var_os("FURB_HOME").map(PathBuf::from);
    // FURB_HOME moves all that furb keeps, so a check never meets the settings of the person.
    let mine = moved.as_ref().map_or_else(|| home.join(".config/furb/furb.toml"), |place| place.join("furb.toml"));
    let place = moved.unwrap_or_else(|| home.join(".furb"));
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = named(folder.as_os_str().as_encoded_bytes());
    if let Some(once) = once {
      name = format!("{name}-{once}");
    }
    let site = Site { session: place.join("sessions").join(name), folder, once: once.map(str::to_owned) };
    Ok(Self { shipped: Shipped { root, home: place, mine, own: site.session.join("furb.toml"), model: None }, home, site })
  }

  /// The daemon for a word to this session. That of a run ends with who started it, so none is started there.
  fn daemon(&self) -> Daemon {
    Daemon::new(self.site.once.is_none())
  }

  fn places(&self) -> Places {
    Places { folder: self.site.folder.clone(), home: self.home.clone(), furb: self.shipped.root.clone(), kept: self.shipped.home.clone() }
  }

  /// The settings of now, as one that looks at the files alone sees them.
  fn config(&self) -> Config {
    Config::read(&self.shipped, &self.places(), &Known::new())
  }

  /// Change a setting in the file that `place` names, and say what changed.
  fn set(&self, place: &str, key: &str, value: &str) -> Result<String> {
    let wish = Wish { key: key.to_owned(), value: Value::String(value.to_owned()), place: place.to_owned() };
    self.config().set(&self.shipped, &self.places(), &wish).map_err(Fault::Refused)
  }

  /// The folder of the interpreter: the one that a person names, else that of a furb that was copied, else the one that `build.sh` fills.
  fn interpreter(&self) -> Result<PathBuf> {
    let own = self.shipped.root.join("interpreter");
    let folders = env::var_os("FURB_INTERPRETER").map_or_else(|| vec![own.clone(), self.cache().join("interpreter")], |named| vec![named.into()]);
    let (mut lacks, build) = (Vec::new(), own.join("build.sh"));
    for folder in &folders {
      let Some(gone) = ["interpreter.wasm", "library.json"].map(|name| folder.join(name)).into_iter().find(|file| !file.is_file()) else { return Ok(folder.clone()) };
      lacks.push(gone.display().to_string());
    }
    let way = if build.is_file() { format!("Make it with {} {}", build.display(), folders.last().unwrap_or(&own).display()) } else { "Copy the folder of furb here again, whole".to_owned() };
    Err(Fault::Refused(format!("the Python that furb runs its agents in is missing: there is no {}. {way}, or name in FURB_INTERPRETER a folder that holds interpreter.wasm and library.json", lacks.join(" and no "))))
  }

  /// The folder that keeps the compiled interpreter.
  fn cache(&self) -> PathBuf {
    self.home.join(".cache/furb-v2")
  }

  /// Open the window on this session, or on one of another machine. Its folder here then holds what the window keeps, and no log.
  #[expect(clippy::disallowed_methods, reason = "the window starts the program and waits for it")]
  fn open(mut self, far: Option<&Far>) -> Result<()> {
    let name = far.map(Far::name);
    let open = far.map_or_else(|| json!({"open": self.site.folder, "session": self.site.once}), |far| json!({"open": far.folder}));
    if let Some(name) = &name {
      self.site.session = self.shipped.home.join("far").join(named(name.as_bytes()));
      private(&self.site.session)?;
    }
    let program = env::current_exe().map_err(Fault::at("furb"))?;
    let link = |asks| far.map_or_else(|| {
      let mut near = process::Command::new(&program);
      near.arg("socket");
      near
    }, |far| far.ssh(asks));
    let (places, interpreter, cache) = (self.places(), self.interpreter()?, self.cache());
    Ok(furb_window::open(&furb_window::Here { site: &self.site, shipped: &self.shipped, places: &places, interpreter: &interpreter, cache: &cache, link: &link, open: &open.to_string(), far: name.as_deref() })?)
  }
}

/// How a build comes to a session: to serve it, to play a trial in a folder, as a newer one that opens a copy in a folder, or as the one
/// before, with the program that a newer one stands in and the folder of its own texts.
#[derive(Clone, Copy)]
enum Comes<'a> {
  Itself,
  Trial(&'a str),
  Take(&'a str),
  Back(&'a str, &'a str),
}

fn serve(here: &Here, comes: Comes) -> Result<()> {
  let site = &here.site;
  let runtime = Runtime::new().map_err(Fault::at(&site.session))?;
  let interpreter = || -> Result<Rc<Interpreter>> { Ok(Rc::new(Interpreter::new(&here.interpreter()?, &here.cache())?)) };
  let from = match comes {
    Comes::Itself => None,
    Comes::Back(program, _) => Some(Path::new(program)),
    Comes::Trial(folder) => return Ok(runtime.block_on(furb_session::test_on_past(Path::new(folder), interpreter()?))?),
    Comes::Take(folder) => {
      let folder = Path::new(folder);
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
  let Ok(lock) = runtime.block_on(timeout(HELD, free)) else { return Err(Fault::Refused("another daemon serves this session".to_owned())) };
  let _lock = lock?;
  let build = Build::begin(&site.session, &here.shipped.root, from)?;
  let served = runtime.block_on(async {
    let session = Session::new(site.session.clone(), here.places(), here.shipped.clone(), interpreter()?)?.on(build);
    let socket = site.socket();
    match fs::symlink_metadata(&socket) {
      Ok(found) if found.file_type().is_socket() => fs::remove_file(&socket).map_err(Fault::at(&socket))?,
      Ok(_) => return Err(Fault::Refused(format!("{} is no socket, and furb changed nothing. Move it away, then start furb again", socket.display()))),
      Err(why) if why.kind() == io::ErrorKind::NotFound => {}
      Err(why) => return Err(Fault::at(&socket)(why)),
    }
    sessions::keep(here)?;
    far::keep(&here.shipped.home).map_err(Fault::at(&here.shipped.home))?;
    let listener = UnixListener::bind(&socket).await.map_err(Fault::at(&socket))?;
    session.live(listener, site.once.is_some()).await?;
    talk::stop_jobs(&site.session).map_err(Fault::at(&site.session))
  });
  if let Err(why) = &served {
    Build::failed(&why.told())?;
  }
  served
}

fn serves(words: &[&str], comes: Comes) -> Result<()> {
  let (folder, once) = match words {
    [folder] => (Path::new(folder), None),
    [folder, once] => (Path::new(folder), Some(*once)),
    _ => return Err(Fault::Words),
  };
  let here = if let Comes::Back(_, root) = comes { Here::on(folder, once, root.into())?.made()? } else { Here::new(folder, once)? };
  serve(&here, comes)
}

/// Tell each setting or one, change one, or give the schema of them all. It works on the files alone, so it needs no daemon, and one that
/// runs sees the change by itself.
fn config(here: &Here, words: &[&str]) -> Result<()> {
  let (place, words) = match words {
    [place @ ("--project" | "--here" | "--session"), rest @ ..] => (place.trim_start_matches('-'), rest),
    _ => ("", words),
  };
  let told = match words {
    ["--schema"] => format!("{:#}", here.config().schema()),
    [] | [_] => here.config().told(words.first().unwrap_or(&"")).map_err(Fault::Refused)?,
    [key, value @ ..] => here.set(place, key, &value.join(" "))?,
  };
  print(told.trim_end())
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

/// A command of furb: its name, what it takes, whether `--in` can name its session, what it does, what it is for, and an example. One that
/// this table lacks cannot be called, so `furb --help` lists each one.
struct Command(&'static str, &'static str, bool, fn(&At, &[&str]) -> Result<()>, &'static str, &'static str);

const COMMANDS: &[Command] = &[
  Command("run", "[--model <model>] <text>", false, |_, words| match words {
    ["--model", model, words @ ..] => talk::run(Some(model), &task(words)?),
    _ => talk::run(None, &task(words)?),
  }, "Give one task to a session of its own, print its answer and leave nothing running. What comes by a pipe follows the text.", "run --model opus/high \"Repair the test that fails\""),
  Command("ask", "<text>", true, |at, words| task(words).and_then(|text| talk::ask(&at.meant()?, &text)),
    "Ask the session of this folder, and print its answer. What comes by a pipe follows the text.", "ask \"Which test is the slowest?\""),
  Command("say", "<text> | /<command>", true, |at, words| text(words).and_then(|text| talk::say(&at.meant()?, &text)),
    "Say something in the session of this folder, or give it a command and print what came of it.", "say /model opus/high"),
  Command("watch", "", true, |at, words| none(words).and_then(|()| talk::watch(&at.meant()?)),
    "Print each entry of the session of this folder as it comes, as one line of JSON.", "watch"),
  Command("stop", "", true, |at, words| none(words).and_then(|()| talk::stop(&at.meant()?)), "Stop all that goes on in the session of this folder.", "stop"),
  Command("sessions", "", false, |_, words| none(words).and_then(|()| print(&sessions::list()?)),
    "List the sessions of this machine. furb --in <session> [<command>] reaches one by its name, from any folder.", "sessions"),
  Command("config", "[--here | --project | --session] [<key> [<value>]] | --schema", true, |at, words| config(&at.here()?, words),
    "Tell each setting with its value and its source, or one of them, or change one. --schema gives the JSON Schema of them all.", "config model opus/high"),
  Command("serve", "<folder> [<run>]", false, |_, words| serves(words, Comes::Itself), "Run the daemon of the session of a folder. furb starts it by itself.", "serve ."),
  Command("socket", "[<person>]", false, |_, words| if words.len() > 1 { Err(Fault::Words) } else { far::socket(words.first().copied()) },
    "Carry a window to a session. A window starts it, and ssh does for furb <machine>:<folder>.", "socket"),
  Command("keep", "<folder>", false, |_, words| {
    let [folder] = words else { return Err(Fault::Words) };
    Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(Path::new(folder))).map_err(Fault::at(folder))
  }, "Run the job of a folder to its end. The daemon starts it by itself.", "keep ~/.furb/sessions/0123456789ab/main/jobs/bash12"),
  Command("compile", "<folder> <target>", false, |_, words| {
    let [folder, target] = words else { return Err(Fault::Words) };
    Ok(furb_agent::compile(Path::new(folder), target)?)
  }, "Compile the interpreter of a folder for another machine, as a copy of furb brings it.", "compile interpreter aarch64-unknown-linux-gnu"),
];

fn none(words: &[&str]) -> Result<()> {
  if words.is_empty() { Ok(()) } else { Err(Fault::Words) }
}

/// The words of a person as one text. None at all is no text, and neither is an option, such as a mistyped one, which no model must read.
fn text(words: &[&str]) -> Result<String> {
  let text = words.join(" ");
  let option = words.first().is_some_and(|word| word.starts_with("--") && !word.contains(char::is_whitespace));
  if option || text.trim().is_empty() { Err(Fault::Words) } else { Ok(text) }
}

/// The task of a person: his words, then what comes by a pipe, as in `git diff | furb ask "Is this right?"`.
fn task(words: &[&str]) -> Result<String> {
  let said = if words.is_empty() { String::new() } else { text(words)? };
  let piped = talk::piped()?;
  match (said.is_empty(), piped.trim().is_empty()) {
    (true, true) => Err(Fault::Words),
    (true, false) => Ok(piped),
    (false, true) => Ok(said),
    (false, false) => Ok(format!("{said}\n\n{piped}")),
  }
}

fn print(text: &str) -> Result<()> {
  writeln!(io::stdout(), "{text}").map_err(Fault::at("the terminal"))
}

/// Do what the words of the command line say. Help and a wrong word are told before anything looks for a session, so they start no daemon.
fn call() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  let (at, words) = match words.as_slice() {
    ["--in", name, rest @ ..] => (At(Some(name)), rest),
    all => (At(None), all),
  };
  let (name, words) = match words {
    [] => return at.here()?.open(None),
    ["--help" | "-h" | "help", ..] => {
      let list: Vec<String> = COMMANDS.iter().map(|Command(name, _, _, _, about, _)| format!("  furb {name:<8} {about}")).collect();
      return print(&format!("  furb          Open the window on the session of this folder.\n{}\n  furb <machine>:<folder>  Open the window on a session of another machine, by ssh.\nfurb <command> --help tells what a command takes, with an example.", list.join("\n")));
    }
    // A daemon says these to a build of furb, and no person does.
    ["try", folder, "serve", words @ ..] => return serves(words, Comes::Trial(folder)),
    ["take", folder, "serve", words @ ..] => return serves(words, Comes::Take(folder)),
    ["back", program, root, "serve", words @ ..] => return serves(words, Comes::Back(program, root)),
    [name, words @ ..] => (*name, words),
  };
  let Some(Command(_, takes, placed, call, about, example)) = COMMANDS.iter().find(|one| one.0 == name) else {
    if let (At(None), [], Some(far)) = (&at, words, Far::of(name)) {
      return Here::find(Path::new("/"), None)?.open(Some(&far));
    }
    let near = near(name, COMMANDS.iter().map(|one| one.0));
    return Err(Fault::Refused(format!("no command has the name {name}{near}\nfurb --help lists each one")));
  };
  let usage = format!("{}\n{about}\nExample: furb {example}", format!("furb {name} {takes}").trim_end());
  // Help counts in front of a text and never inside it, since a text may speak of it.
  if let ["--here" | "--project" | "--session", word, ..] | ["--model", _, word, ..] | [word, ..] = words && matches!(*word, "--help" | "-h") {
    return print(&usage);
  }
  if at.0.is_some() && !placed {
    return Err(Fault::Refused(format!("furb {name} takes no --in, since it needs no session that runs")));
  }
  call(&at, words).map_err(|why| if matches!(why, Fault::Words) { Fault::Refused(format!("{}. Usage:\n{usage}", why.told())) } else { why })
}

fn main() -> ExitCode {
  let Err(why) = call() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {}", why.told()).is_err() { ExitCode::from(2) } else { ExitCode::FAILURE }
}
