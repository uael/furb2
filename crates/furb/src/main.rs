//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod fault;
mod talk;

use crate::fault::{Fault, Result};
use compio::{net::UnixListener, runtime::Runtime, time::{sleep, timeout}};
use furb_agent::Interpreter;
use furb_config::{Config, Known, Shipped, Wish, near};
use furb_machine::{files::{Places, digest}, job};
use furb_protocol::Site;
use furb_session::{Build, Session};
use serde_json::{Value, json};
use std::{env, fs::{self, Permissions}, io::{self, Write as _}, os::unix::{fs::{FileTypeExt as _, PermissionsExt as _}, net::SocketAddr}, path::{Path, PathBuf}, process::ExitCode, rc::Rc, time::Duration};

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
  let program = env::current_exe().and_then(fs::canonicalize).map_err(Fault::at(Path::new("furb")))?;
  let folder = program.ancestors().find(|folder| folder.join("text/engine.py").is_file()).map(Path::to_path_buf);
  folder.ok_or_else(|| Fault::Refused(format!("no folder above {} holds text/engine.py: keep furb in its folder, or name that folder in FURB_ROOT", program.display())))
}

impl Here {
  /// `root` is the folder of the texts, when who starts this knows it.
  fn new(folder: &Path, once: Option<&str>, model: Option<&str>, root: Option<&str>) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault::Refused("HOME names no folder".to_owned()))?);
    let place = env::var_os("FURB_HOME").map_or_else(|| home.join(".furb"), PathBuf::from);
    let root = root.map(PathBuf::from).or_else(|| env::var_os("FURB_ROOT").map(PathBuf::from)).map_or_else(own, Ok)?;
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = digest(folder.as_os_str().as_encoded_bytes());
    name.truncate(12);
    if let Some(once) = once {
      name = format!("{name}-{once}");
    }
    let session = place.join("sessions").join(name);
    // The system takes the path of a socket up to about 100 bytes, so a longer one is refused before a daemon ends of it with nobody to hear.
    let site = Site { session, folder, once: once.map(str::to_owned), model: model.map(str::to_owned) };
    let socket = site.socket();
    SocketAddr::from_pathname(&socket).map_err(|why| Fault::Refused(format!("{} has {} bytes, which is too long for a socket ({why}): let FURB_HOME name a folder with a shorter path", socket.display(), socket.as_os_str().len())))?;
    fs::create_dir_all(&site.session).map_err(Fault::at(&site.session))?;
    // What people and models say to each other is for this person alone.
    let all = place.join("sessions");
    fs::set_permissions(&all, Permissions::from_mode(0o700)).map_err(Fault::at(&all))?;
    // FURB_HOME moves all that furb keeps, so a check never meets the settings of the person.
    let mine = if env::var_os("FURB_HOME").is_some() { place.join("furb.toml") } else { home.join(".config/furb/furb.toml") };
    Ok(Self { shipped: Shipped { root, home: place, mine, own: site.session.join("furb.toml"), model: model.map(str::to_owned) }, home, site })
  }

  fn places(&self) -> Places {
    Places { folder: self.site.folder.clone(), home: self.home.clone(), furb: self.shipped.root.clone() }
  }

  /// The settings of now, as one that looks at the files alone sees them.
  fn config(&self) -> Config {
    Config::read(&self.shipped, &self.places(), &Known::new())
  }

  /// The folder of the interpreter. A folder of furb that was copied holds its own.
  fn interpreter(&self) -> PathBuf {
    env::var_os("FURB_INTERPRETER").map_or_else(|| {
      let own = self.shipped.root.join("interpreter");
      if own.join("interpreter.wasm").is_file() { own } else { self.home.join(".cache/furb-v2/interpreter") }
    }, PathBuf::from)
  }

  /// The folder that keeps the compiled interpreter.
  fn cache(&self) -> PathBuf {
    self.home.join(".cache/furb-v2")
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
  let interpreter = || Interpreter::new(&here.interpreter(), &here.cache()).map(Rc::new);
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
    let listener = UnixListener::bind(&socket).await.map_err(Fault::at(&socket))?;
    session.live(listener, site.once.is_some()).await?;
    talk::stop_jobs(&site.session).map_err(Fault::at(&site.session))
  });
  if let Err(why) = &served {
    Build::failed(&why.to_string())?;
  }
  served
}

fn serves(words: &[&str], comes: Comes) -> Result<()> {
  let (folder, once, model) = match words {
    [folder] => (folder, None, None),
    [folder, once] => (folder, Some(*once), None),
    [folder, once, model] => (folder, Some(*once), Some(*model)),
    _ => return Err(Fault::Words),
  };
  let root = if let Comes::Back(_, root) = comes { Some(root) } else { None };
  serve(&Here::new(Path::new(folder), once, model, root)?, comes)
}

/// Open the window on the session of this folder.
fn window() -> Result<()> {
  let here = here()?;
  Ok(furb_window::open(&furb_window::Here { site: &here.site, shipped: &here.shipped, places: &here.places(), interpreter: &here.interpreter(), cache: &here.cache() })?)
}

/// Tell each setting or one, change one, or give the schema of them all. It works on the files alone, so it needs no daemon, and one that
/// runs sees the change by itself.
fn config(here: &Here, words: &[&str]) -> Result<()> {
  let (place, words) = match words {
    ["--project", rest @ ..] => ("project", rest),
    ["--here", rest @ ..] => ("here", rest),
    ["--session", rest @ ..] => ("session", rest),
    _ => ("", words),
  };
  let (places, all) = (here.places(), here.config());
  let told = match words {
    [] => all.told(""),
    ["--schema"] => Ok(format!("{:#}", all.schema())),
    [key] => all.told(key),
    [key, value @ ..] => {
      let wish = Wish { key: (*key).to_owned(), value: Value::String(value.join(" ")), place: place.to_owned() };
      all.set(&here.shipped, &places, &wish)
    }
  };
  print(told.map_err(Fault::Refused)?.trim_end())
}

/// A command of furb. One that this table lacks cannot be called, so `furb --help` lists each one.
struct Command {
  name: &'static str,
  takes: &'static str,
  about: &'static str,
  example: &'static str,
  call: fn(&[&str]) -> Result<()>,
}

const COMMANDS: &[Command] = &[
  Command {
    name: "run",
    takes: "[--model <model>] <text>",
    about: "Give one task to a session of its own, print its answer and leave nothing running. What comes by a pipe follows the text.",
    example: "run --model opus/high \"Repair the test that fails\"",
    call: |words| match words {
      ["--model", model, words @ ..] => talk::run(Some(model), &task(words)?),
      _ => talk::run(None, &task(words)?),
    },
  },
  Command {
    name: "ask",
    takes: "<text>",
    about: "Ask the session of this folder, and print its answer. What comes by a pipe follows the text.",
    example: "ask \"Which test is the slowest?\"",
    call: |words| {
      let text = task(words)?;
      talk::ask(&here()?, &text)
    },
  },
  Command {
    name: "say",
    takes: "<text> | /<command>",
    about: "Say something in the session of this folder, or give it a command and print what came of it.",
    example: "say /model opus/high",
    call: |words| {
      let text = text(words)?;
      talk::say(&here()?, &text)
    },
  },
  Command {
    name: "watch",
    takes: "",
    about: "Print each entry of the session of this folder as it comes, as one line of JSON.",
    example: "watch",
    call: |words| if words.is_empty() { talk::watch(&here()?) } else { Err(Fault::Words) },
  },
  Command {
    name: "config",
    takes: "[--here | --project | --session] [<key> [<value>]] | --schema",
    about: "Tell each setting with its value and its source, or one of them, or change one. --schema gives the JSON Schema of them all.",
    example: "config model opus/high",
    call: |words| config(&here()?, words),
  },
  Command {
    name: "serve",
    takes: "<folder> [<run> [<model>]]",
    about: "Run the daemon of the session of a folder. furb starts it by itself.",
    example: "serve .",
    call: |words| serves(words, Comes::Itself),
  },
  Command {
    name: "keep",
    takes: "<folder>",
    about: "Run the job of a folder to its end. The daemon starts it by itself.",
    example: "keep ~/.furb/sessions/0123456789ab/main/jobs/bash12",
    call: |words| {
      let [folder] = words else { return Err(Fault::Words) };
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    },
  },
  Command {
    name: "compile",
    takes: "<folder> <target>",
    about: "Compile the interpreter of a folder for another machine, as a copy of furb brings it.",
    example: "compile interpreter aarch64-unknown-linux-gnu",
    call: |words| {
      let [folder, target] = words else { return Err(Fault::Words) };
      Ok(furb_agent::compile(Path::new(folder), target)?)
    },
  },
];

impl Command {
  fn usage(&self) -> String {
    format!("{}\n{}\nExample: furb {}", format!("furb {} {}", self.name, self.takes).trim_end(), self.about, self.example)
  }
}

fn here() -> Result<Here> {
  Here::new(Path::new("."), None, None, None)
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
  writeln!(io::stdout(), "{text}").map_err(|why| Fault::File("the terminal".to_owned(), why))
}

/// Do what the words of the command line say. Help and a wrong word are told before anything looks for a session, so they start no daemon.
fn call() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  let (name, words) = match words.as_slice() {
    [] => return window(),
    ["--help" | "-h" | "help", ..] => {
      let list: Vec<String> = COMMANDS.iter().map(|one| format!("  furb {:<8} {}", one.name, one.about)).collect();
      return print(&format!("  furb          Open the window on the session of this folder.\n{}\nfurb <command> --help tells what a command takes, with an example.", list.join("\n")));
    }
    // A daemon says these to a build of furb, and no person does.
    ["try", folder, "serve", words @ ..] => return serves(words, Comes::Trial(folder)),
    ["take", folder, "serve", words @ ..] => return serves(words, Comes::Take(folder)),
    ["back", program, root, "serve", words @ ..] => return serves(words, Comes::Back(program, root)),
    [name, words @ ..] => (*name, words),
  };
  let Some(command) = COMMANDS.iter().find(|one| one.name == name) else {
    let near = near(name, COMMANDS.iter().map(|one| one.name));
    return Err(Fault::Refused(format!("no command has the name {name}{near}\nfurb --help lists each one")));
  };
  // Help counts in front of a text and never inside it, since a text may speak of it.
  if let ["--here" | "--project" | "--session", word, ..] | ["--model", _, word, ..] | [word, ..] = words && matches!(*word, "--help" | "-h") {
    return print(&command.usage());
  }
  (command.call)(words).map_err(|why| if matches!(why, Fault::Words) { Fault::Refused(format!("{why}. Usage:\n{}", command.usage())) } else { why })
}

fn main() -> ExitCode {
  let Err(why) = call() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
