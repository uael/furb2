//! look: what a client asks to see and no log holds, such as the bytes of an image. What blocks runs on a thread of the pool.
use crate::{build, work::apart};
use compio::{io::{AsyncReadExt as _, AsyncWriteExt as _}, process::Command, runtime::Runtime, time::timeout};
use furb_config::{Config, Kit, names};
use furb_machine::files::{self, Outcome, Places, Wanted};
use furb_protocol::Look;
use base64::{Engine as _, prelude::BASE64_STANDARD};
use futures_util::join;
use rustix::{io::Errno, process::{Pid, Signal, kill_process_group}};
use serde_json::{Value, json};
use std::{collections::HashMap, env, fs, io::{self, ErrorKind, Read as _}, path::Path, process::Stdio, sync::{Arc, OnceLock}, time::Duration};

/// The largest file whose bytes a client gets.
const LARGEST: u64 = 4 << 20;

/// How long the program of a look may take, and how many bytes it may print.
const TIME: Duration = Duration::from_secs(10);
/// The same for who answers for its models, which a kit can ask of a server first.
const WHO: Duration = Duration::from_secs(30);
const PRINTS: u64 = 1 << 20;
/// The same for another furb that makes itself ready. The first one on a machine compiles the interpreter, which takes minutes on a busy one.
const WARM: Duration = Duration::from_mins(15);

/// The name of what is seen, with its value.
pub(crate) async fn look(places: Arc<Places>, config: Arc<Config>, look: Look) -> Outcome<(&'static str, Value)> {
  match look {
    Look::Files(patterns, most) => {
      let wanted = Wanted { patterns, known: HashMap::new(), most, cwd: ".".to_owned() };
      apart(move || Ok(("files", files::find(&places, &wanted)?.value))).await
    }
    Look::Bytes(path, known) => apart(move || Ok(("bytes", bytes(&places, path.as_deref(), &known).unwrap_or_else(|why| json!({ "why": why }))))).await,
    Look::Models => apart(move || Ok(("models", models(&places, &config)))).await,
  }
}

/// A file as a client draws it, or why it cannot, in words for a person.
fn bytes(places: &Places, path: Option<&str>, known: &str) -> Result<Value, String> {
  let path = path.ok_or("you may see no file here")?;
  let real = places.real(".", path);
  // A pipe is asked for nothing: to open one waits for who writes into it.
  let about = fs::metadata(&real).map_err(|why| if why.kind() == ErrorKind::NotFound { "is not there".to_owned() } else { why.to_string() })?;
  if !about.is_file() {
    return Err("is no file".to_owned());
  }
  if about.len() > LARGEST {
    return Err(format!("has {} MB, and 4 is the most that shows here", about.len().div_ceil(1 << 20)));
  }
  let data = fs::read(&real).map_err(|why| why.to_string())?;
  let sha = files::digest(&data);
  Ok(if sha == known { json!({ "sha": sha }) } else { json!({ "sha": sha, "data": BASE64_STANDARD.encode(data) }) })
}

fn models(places: &Places, config: &Config) -> Value { config.models(|kit, about| asked(&places.home, kit, "who", about)) }

/// Begin the file of a person who has none with the model that he knows. When that fails the default serves, as with no such program.
pub(crate) fn first(places: &Places, config: &Config) -> Outcome<()> { config.first(|kit, word, about| asked(&places.home, kit, word, about)) }

/// What `look.py` of a kit prints for `said`. Nothing to show is a state that the part of the kit in the window draws, and no fault of the client.
pub(crate) async fn show(session: &Path, places: &Places, config: &Config, asked: (&str, &Value)) -> Value {
  told(session, places, config, asked).await.unwrap_or_else(|why| json!({"why": why}))
}

async fn told(session: &Path, places: &Places, config: &Config, (kit, said): (&str, &Value)) -> Outcome<Value> {
  let look = config.trusts(kit)?.folder.join("look.py");
  if !look.is_file() {
    return Err(format!("the kit {kit} has no look.py"));
  }
  let mut command = apart(move || Ok(command(&look))).await?;
  command.current_dir(&places.folder).env("FURB_SESSION", session);
  let name = format!("look.py of the kit {kit}");
  let (printed, wrong) = printed(&name, command, said.to_string(), TIME).await?;
  serde_json::from_slice(&printed).map_err(|why| match String::from_utf8_lossy(&wrong).trim().lines().last() {
    Some(last) => format!("{name} failed: {last}"),
    None => format!("{name} printed no JSON: {why}"),
  })
}

/// Whether the furb of this program runs here, once it made ready what its first start waits for.
pub(crate) async fn warm(program: &Path) -> Outcome<()> {
  let mut command = Command::new(program);
  command.arg("warm");
  let (printed, wrong) = printed("it", command, String::new(), WARM).await?;
  if printed.is_empty() { Err(String::from_utf8_lossy(&wrong).trim().to_owned()) } else { Ok(()) }
}

/// The words that start a file of a kit. Its first line names what runs it, as the system reads that line, so the file needs no right to run: one
/// that an agent wrote has none. A file that cannot be read stands alone, and its start says why.
pub(crate) fn starts(path: &Path) -> Vec<String> {
  let mut head = Vec::new();
  let read = fs::File::open(path).and_then(|file| file.take(256).read_to_end(&mut head));
  let line = head.split(|byte| *byte == b'\n').next().map_or_default(String::from_utf8_lossy);
  let runs = line.strip_prefix("#!").or_else(|| (read.is_ok() && path.extension().is_some_and(|end| end == "py")).then_some("python3"));
  runs.unwrap_or_default().split_whitespace().map(str::to_owned).chain([path.display().to_string()]).collect()
}

/// How a question to people names a program that is missing, which [`came`] reads there again.
const LACKS: &str = "` no kit that runs on it answers, such as `";

/// Whether this program is in a folder of the PATH. That of macOS runs nothing before the tools of Apple are there, and only asks for them.
fn there(name: &str) -> bool {
  let empty = cfg!(target_os = "macos") && ["/Library/Developer/CommandLineTools", "/var/db/xcode_select_link"].iter().all(|one| !Path::new(one).exists());
  let path = build::path().unwrap_or_else(|| "/usr/bin:/bin".to_owned());
  env::split_paths(&path).map(|folder| folder.join(name)).any(|at| at.is_file() && !(empty && at == Path::new("/usr/bin/python3")))
}

/// Why the file that these words start cannot run here, for the people, when the program that its first line names is missing.
pub(crate) fn lacks(starts: &[String]) -> Option<String> {
  let (file, words) = starts.split_last()?;
  let name = words.iter().find(|word| !word.ends_with("/env") && !word.starts_with('-') && !word.contains('=')).filter(|name| !there(name))?;
  let kit = Path::new(file).parent()?.file_name()?.display();
  let brings = if name == "python3" { ", such as by `xcode-select --install` or `sudo apt install python3`, in 3.9 or newer" } else { "" };
  Some(format!("needs a person: without `{name}{LACKS}{kit}`. Install it{brings}, and what waits here goes on by itself."))
}

/// The kit in such a question, once its program is there.
pub(crate) fn came(question: &str) -> Option<String> {
  let (name, kit) = question.split_once(LACKS)?;
  there(name.rsplit('`').next()?).then(|| kit.split('`').next().map(str::to_owned))?
}

/// The PATH that the login shell of the person sets, asked once. Its caller stands on a thread that may block.
pub(crate) fn login() -> Option<&'static str> {
  static SAID: OnceLock<Option<String>> = OnceLock::new();
  SAID.get_or_init(|| {
    let mut shell = Command::new(env::var_os("SHELL")?);
    shell.args(["-l", "-c", "printf '<PATH %s>' \"$PATH\""]);
    let (printed, _) = Runtime::new().ok()?.block_on(printed("the login shell", shell, String::new(), TIME)).ok()?;
    // Its profile can print words of its own before.
    let said = String::from_utf8_lossy(&printed);
    said.rsplit_once("<PATH ")?.1.split_once('>').map(|(path, _)| path.to_owned()).filter(|path| !path.is_empty())
  }).as_deref()
}

/// The program of a kit. Its caller stands on a thread that may block.
fn command(path: &Path) -> Command {
  let mut words = starts(path).into_iter();
  let mut command = Command::new(words.next().unwrap_or_default());
  command.args(words);
  if let Some(path) = build::path() {
    command.env("PATH", path);
  }
  command
}

/// What the program of a kit writes to its stdout and its stderr once it read `said`. It ends after `most` at the latest, with all that it started.
async fn printed(name: &str, mut command: Command, said: String, most: Duration) -> Outcome<(Vec<u8>, Vec<u8>)> {
  let failed = |why: io::Error| format!("{name} failed: {why}");
  let Ok(_) = command.process_group(0).stdin(Stdio::piped()).and_then(|it| it.stdout(Stdio::piped())).and_then(|it| it.stderr(Stdio::piped()));
  let mut child = command.spawn().map_err(failed)?;
  let group = i32::try_from(child.id()).ok().and_then(Pid::from_raw);
  let (Some(mut stdin), Some(stdout), Some(stderr)) = (child.stdin.take(), child.stdout.take(), child.stderr.take()) else { return Err(format!("{name} has no pipe")) };
  let asks = async move { stdin.write_all(said).await.0 };
  let (mut stdout, mut stderr) = (stdout.take(PRINTS), stderr.take(PRINTS));
  let ends = async {
    let printed = timeout(most, stdout.read_to_end(Vec::new())).await;
    // The leader is not reaped yet, so the number is still its own. This ends also what it started, and with that the other two waits.
    (printed, group.map_or(Ok(()), |group| kill_process_group(group, Signal::KILL)))
  };
  // A process that left the group can hold a pipe open, so each wait has a bound of its own.
  let (_, (printed, ended), wrong) = join!(timeout(most, asks), ends, timeout(most, stderr.read_to_end(Vec::new())));
  if let Err(why) = ended && !matches!(why, Errno::SRCH | Errno::PERM) {
    return Err(failed(why.into()));
  }
  child.wait().await.map_err(failed)?;
  let Ok(printed) = printed else { return Err(format!("{name} took more than {} seconds", most.as_secs())) };
  printed.0.map_err(failed)?;
  if stdout.limit() == 0 {
    return Err(format!("{name} printed more than 1 MB"));
  }
  Ok((printed.1, wrong.map_or_default(|read| read.1)))
}

/// What the program of a kit prints for a word, such as who answers for its models. One that fails says nothing. Its caller stands on a thread
/// that may block.
fn asked(home: &Path, kit: &Kit, word: &str, about: &Value) -> Value {
  let mut command = command(&kit.folder.join(&kit.program));
  command.arg(word).current_dir(home);
  let said = if about.is_null() { String::new() } else { about.to_string() };
  let got = Runtime::new().map_err(|why| why.to_string()).and_then(|here| here.block_on(printed(&kit.name, command, said, WHO)));
  got.ok().and_then(|(printed, _)| serde_json::from_slice(&printed).ok()).unwrap_or_default()
}

/// Who answers for a model now, in words for a person.
pub(crate) fn who(places: &Places, config: &Config, model: &str) -> String {
  let all = models(places, config);
  let one = all.as_array().into_iter().flatten().find(|one| one.get("name").and_then(Value::as_str).is_some_and(|name| names(name, model)));
  let said = |what: &str| one?.get(what)?.as_str();
  match (said("who"), said("why")) {
    (Some(who), _) => format!("{model} answers now as {who}."),
    (None, Some(why)) => format!("{model} cannot answer now: {why}"),
    (None, None) => String::new(),
  }
}

/// The model that a name stands for now, such as `cheap`.
pub(crate) fn real(places: &Places, config: &Config, name: &str) -> String { config.real(name, |kit, about| asked(&places.home, kit, "who", about)) }

/// The model with which a new agent begins, or why that one would wait, with those that answer here. When its kit has not told, or none
/// answers, it may begin: then to wait is all that is left.
pub(crate) fn begins(places: &Places, config: &Config, model: &str) -> Outcome<String> {
  let model = real(places, config, model);
  let kit = config.takes(&model)?;
  let all = models(places, config);
  let said = |one: &Value, what: &str| one.get(what).and_then(Value::as_str).map(str::to_owned);
  let mut all = all.as_array().into_iter().flatten().filter_map(|one| Some((said(one, "kit")?, said(one, "name")?, said(one, "why"))));
  let (mut lacks, mut can) = (None, Vec::new());
  for (by, name, why) in &mut all {
    match why {
      None => can.push(name),
      Some(why) if by == kit.name && names(&name, kit.split(&model).0) => lacks = Some(why),
      Some(_) => {}
    }
  }
  match lacks {
    Some(why) if !can.is_empty() => Err(format!("{model} cannot answer: {}. These can: {}", why.trim_end_matches('.'), can.join(", "))),
    _ => Ok(model),
  }
}
