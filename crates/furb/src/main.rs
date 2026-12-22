//! furb: sessions in which people and models work, and in which each reply of a model is a program.
mod act;
mod door;
mod fault;
mod files;
mod guest;
mod job;
mod log;
mod session;
mod shipped;
mod talk;

use crate::{fault::{Fault, Result}, files::Places, guest::Guest, session::Session, shipped::Shipped};
use compio::{net::UnixListener, runtime::Runtime};
use std::{env, fs, io::{self, Write as _}, path::{Path, PathBuf}, process::ExitCode, rc::Rc};

/// The model of a new session, when nobody names one.
const MODEL: &str = "haiku";

/// Where all stands: the folder of furb, the home of its files, and the session of a folder.
pub(crate) struct Here {
  shipped: Shipped,
  home: PathBuf,
  folder: PathBuf,
  session: PathBuf,
  /// The model of a session that is new.
  model: String,
  /// What names the session of one run, whose daemon ends with the process that started it.
  once: Option<String>,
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
  fn new(folder: &Path, once: Option<&str>) -> Result<Self> {
    let home = PathBuf::from(env::var_os("HOME").ok_or_else(|| Fault::Refused("HOME names no folder".to_owned()))?);
    let place = env::var_os("FURB_HOME").map_or_else(|| home.join(".furb"), PathBuf::from);
    let root = match env::var_os("FURB_ROOT") {
      Some(root) => PathBuf::from(root),
      None => own()?,
    };
    let folder = fs::canonicalize(folder).map_err(Fault::at(folder))?;
    let mut name = log::digest(folder.as_os_str().as_encoded_bytes());
    name.truncate(12);
    if let Some(once) = once {
      name = format!("{name}-{once}");
    }
    let session = place.join("sessions").join(name);
    fs::create_dir_all(&session).map_err(Fault::at(&session))?;
    let model = env::var("FURB_MODEL").unwrap_or_else(|_| MODEL.to_owned());
    Ok(Self { shipped: Shipped { root, home: place }, home, folder, session, model, once: once.map(str::to_owned) })
  }

  pub(crate) fn door(&self) -> PathBuf {
    self.session.join("door")
  }
}

fn serve(here: &Here, model: &str) -> Result<()> {
  let path = here.session.join("lock");
  let lock = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(&path).map_err(Fault::at(&path))?;
  if lock.try_lock().is_err() {
    return Err(Fault::Refused("another daemon serves this session".to_owned()));
  }
  let runtime = Runtime::new().map_err(Fault::at(&here.session))?;
  runtime.block_on(async {
    // A folder of furb that was copied holds its own guest.
    let guest = env::var_os("FURB_GUEST").map_or_else(|| {
      let own = here.shipped.root.join("guest");
      if own.join("guest.wasm").is_file() { own } else { here.home.join(".cache/furb-v2/guest") }
    }, PathBuf::from);
    let guest = Rc::new(Guest::new(&guest, &here.home.join(".cache/furb-v2"))?);
    let places = Places { folder: here.folder.clone(), home: here.home.clone(), furb: here.shipped.root.clone() };
    let session = Session::new(here.session.clone(), places, here.shipped.clone(), guest)?;
    let door = here.door();
    if door.exists() {
      fs::remove_file(&door).map_err(Fault::at(&door))?;
    }
    let listener = UnixListener::bind(&door).await.map_err(Fault::at(&door))?;
    session::live(session, listener, model, here.once.is_some()).await?;
    job::quit(&here.session.join("jobs")).map_err(Fault::at(&here.session))
  })
}

fn act() -> Result<()> {
  let words: Vec<String> = env::args().skip(1).collect();
  let words: Vec<&str> = words.iter().map(String::as_str).collect();
  match words.as_slice() {
    ["keep", folder] => {
      let folder = Path::new(folder);
      Runtime::new().map_err(Fault::at(folder))?.block_on(job::keep(folder)).map_err(Fault::at(folder))
    }
    ["compile", folder, target] => guest::compile(Path::new(folder), target),
    ["serve", folder, model] => serve(&Here::new(Path::new(folder), None)?, model),
    ["serve", folder, model, once] => serve(&Here::new(Path::new(folder), Some(once))?, model),
    ["run", "--model", model, text @ ..] if !text.is_empty() => talk::run(Some(model), &text.join(" ")),
    ["run", text @ ..] if text.first().is_some_and(|word| !word.starts_with("--")) => talk::run(None, &text.join(" ")),
    ["ask", text @ ..] => talk::ask(&Here::new(Path::new("."), None)?, &text.join(" ")),
    ["say", text @ ..] => talk::say(&Here::new(Path::new("."), None)?, &text.join(" ")),
    ["watch"] => talk::watch(&Here::new(Path::new("."), None)?),
    _ => Err(Fault::Refused("furb run [--model <model>] <text> | furb ask <text> | furb say <text> | furb watch | furb serve <folder> <model>".to_owned())),
  }
}

fn main() -> ExitCode {
  let Err(why) = act() else { return ExitCode::SUCCESS };
  if writeln!(io::stderr(), "furb: {why}").is_err() {
    return ExitCode::from(2);
  }
  ExitCode::FAILURE
}
