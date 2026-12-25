//! What a client and a session say to each other, and how a client reaches the daemon of a session.
//!
//! A *session* is one folder of work in which people and agents call. An *agent* is one model with its living Python. One *daemon* serves a session through a
//! socket. A *client* is whoever connects there, such as the window or `furb ask`. Each side writes one JSON object to a line.
//!
//! [`Site`] says where a session stands and starts its daemon. [`talk`] is a whole client. A daemon reads its clients by [`lines`] and [`Caller::asked`].
//!
//! # What a client reads
//!
//! Each agent has a log of its own, whose rows it numbers. A client says `{"entries": {agent: row}}` to read the rows after those, then each new one as it
//! comes, as `{"entry": {"agent": a, "row": r, "cause": c, "at": t, "said": [..], "undone": why}}`. A long look at files or at the settings comes without what
//! it found, and `"left": n` beside it says how many bytes that is, for a look at that row. An agent that it does not name is read from its creation on, and so
//! is each new one. With `"last": m` those that work begin at most m rows before their end and those that rest at their end, but the first one always gives
//! its last rows. Then `{"open": [entries], "rows": {agent: row}}` comes once, before the first entry: each open call with the reply that began it, and after which row each
//! agent is read. What is said after that line is answered in the sight of the client. Who comes back names these rows with no `last`, so an agent that is new since comes whole.
//!
//! A window begins with `{"window": true, "view": agent, "most": m}`. It gets no past row but by one line, after all that follows here: `{"past": [entries],
//! "view": agent, "before": cursor, "rows": {agent: row}}`, the last m rows of what this view shows, the oldest first, at most 1 MB. Each new row of each agent
//! comes after it as an entry. The view of an agent shows its rows, those that a copy took over too, but not what a kit looked up for itself. That of the first
//! one shows beside its own what each other agent and people say, in the order of time. `{"view": agent, "before": cursor, "most": m}` is answered once, by such a
//! line with the rows before that one. The cursor is null at the beginning of the past, and one of null asks for the end of it. An agent that a cursor leaves out
//! gives nothing, so `{"view": a, "before": {a: 9007199254740992}, "most": 1}` gives the last row that the agent `a` shows, also when it is the first one.
//! A window that comes back names its rows in `entries`, with `"last": 0` so that an agent that it does not name begins at its end. `rows` holds them for
//! each agent: the last one that this connection was sent, or that stood before it began.
//!
//! Who reads entries also gets what no row holds:
//! - `{"first": agent}` names the one that hears a word to nobody: `main`, with which the session began, and once that has ended the oldest one that lives. It
//!   comes before any past and at each change. A window that begins with the view of an agent that has ended or never was gets that of this one, by its name.
//! - `{"waits": {agent: {ask: [names]}}}` says what each open ask of an agent waits for, at each change.
//! - `{"flow": [agent, name, text]}` is what a command wrote since the last one, or the lines of the provider of a reply, while it runs.
//! - `{"halted": [[agent, why]], "plays": [[agent, percent]]}` names each agent that cannot go on, and how far each one is that plays its past from the log.
//! - `{"agents": {name: {"model": m, "used": n, "window": w, "folder": path}}}` says at each change what model each agent has, how many tokens its last reply
//!   read, how many that model can read, and where its last command ran, as `.` for the folder of the session. `errand` marks one that a kit made for itself. It says null for one that has ended.
//!
//! `{"look": k, "files": [patterns], "most": n}`, `{"look": k, "models": true}`, `{"look": k, "people": true}` and `{"look": k, "agents": true}` ask for what
//! no log holds, and `{"seen": k, "files": [[path, text]]}`, or the other word in its place, answers once. Of each model it gives `name`, `kit`, `efforts`,
//! `ready`, `why` and `who`. Of each agent it gives `name`, `source`, `by`, `model`, `used`, `window`, `spent` by model, `at`, the time of its last row, `size` in
//! bytes, how many calls are `open`, `born` as its first name, `asks` as `{ask: {"text", "who", "waits"}}`, `halted` and `ended`. `{"look": k, "to": agent, "past": 0}` gives all that
//! its model read and wrote, as `{"seen": k, "past": text}`, and since its last reply 8 kB of each text. With the number of a row in the place of 0 it gives
//! what came there whole, such as what a command wrote. With `"upto": row` beside the 0 it is the past as it stood at that row, with what the agent let go of since then. `{"look": k, "to": agent,
//! "paths": word, "folders": false}` gives what [`What::Paths`] says, as `{"seen": k, "fault": why, "many": n, "paths": [100 at most]}`, where `fault` is empty
//! or says why some are missing. A later answer holds. `{"seen": k}` alone says that a newer word came. `{"look": k, "bytes": path, "known": sha}` gives a file of any
//! kind, up to 4 MiB, as `{"seen": k, "bytes": {"sha": s, "data": base64}}`. There is no `data` when `known` is the SHA-256 that it has, and `{"why": text}`
//! alone says why there is nothing to see. `{"look": k, "to": agent, "context": true}` gives what its model reads, in bytes, as `{"agent": a, "system": [[name,
//! size]], "turns": [[name, size]], "cut": c, "pasts": [[row, at, used]]}`: what stands before its turns, its turns by their names, and whether it let go of a
//! part of them since its last reply. `pasts` has each time that it did so, the oldest first, with the tokens that the last reply to end before had read: `"past": 0`
//! with `"upto": row - 1` gives the past that it cut there. With a name of `system` in the place of true, it gives that part as it was last sent, as `{"seen":
//! k, "part": text}`. `{"look": k, "kit": name, "said": value}` starts the file `look.py` of that kit in the folder of the session, with the value as JSON on
//! its stdin and the place of its logs as `$FURB_SESSION`, and gives the JSON that it prints as `{"seen": k, "kit": value}`. It has 10 seconds and 1 MB, then
//! its process group ends, but the end of a session stops none, so it bounds its own time too. Who asks for the same while it runs gets the same answer. With
//! nothing to give, as for a kit that is off or the ninth that one client waits for, the value is `{"why": text}`. It takes the right of a command.
//!
//! No agent is asked for `/clear`: it goes back to before the first word that somebody said to it, with the model that it has now. While it works that is
//! refused with what would end, and `/clear stop` does it all the same. `/clear back` undoes its last way back, `/clear back <row>` the one of that
//! row, and a message of `furb` names it to people. Only a person says it.
//!
//! # Who a client is
//!
//! Nobody says who he is. The socket opens to the account of the machine alone, so who comes through it is its owner. `furb socket <name>`, which the key of a
//! guest runs at his login, says `{"login": name}` before anything of him, and no later line can. Each client hears `{"you": "@bob", "may": "speak", "people":
//! [{"name": "@bob", "may": "speak", "owner": false, "here": false, "windows": 0, "gone": at}], "home": "/Users/ada"}` at each change, where `home` is that of
//! the machine of the session. A right is read, speak or command, each with those before it. The session looks at the right of a person again for each line
//! that he sends, so one that he lost counts from his next line on. With `"window": true` beside `entries` the person counts as here, until such a client says
//! nothing for 35 seconds, not even `{}`. The command `/allow bob read` changes what somebody may do, with no agent: `{"kept": k, "text": t}` answers.
//!
//! # What a client says
//!
//! `{"key": k, "to": agent, "say": text, "about": place, "for": reader}`, `{"key": k, "to": agent, "ask": text, "answer_type": "str"}` and `{"key": k, "to":
//! agent, "stop": name}` are events. The entry of a stop is `["stop", name, who]`, and `who` is not there when no person sent it.
//! A stop with no name ends all that goes on in every agent, and `{"kept": k, "text": t}` names it. An ask with
//! `"first_programs": [programs]`, or with a type that calls something, takes the right of a command, since it runs code with no model between. `{"key": k,
//! "to": agent, "answer": name, "value": v}` answers a question to people, and with `"why": text` in the place of `value` the agent reads why nobody answers it.
//!
//! What a person says or asks goes to the agent of the line, which is where he stands, unless it begins with a name, as `@kits are the tests red?`. Then it
//! goes to the living agent `kits`, without the name, else to the person of that name, or to everybody as `@everyone`, which a row names `@people`, as `for`
//! does. An agent which has ended lives again by what a person says to it, with all that it knew and nothing of what ran. A question or a command to it is
//! refused, and so are two readers in front, as `@kits @window`. All else stays whole where the line says: `@src/a.rs`, a name that nobody has, one with
//! nothing behind it or in the middle, and the words of an agent, which names its reader itself. A line that comes again goes to the agent that holds its key.
//!
//! `"by": "main@7f49a9f82298"` beside `say`, `ask` or `command` says that this agent of that session speaks. The entry names it, it has the rights of an agent,
//! and what is said to it stands in this log alone. Only who may command says so. The key is made by the client, so a line that he sends twice counts once, also
//! after a restart. The same key with other words is refused. `{"kept": k, "agent": a, "row": r}` says that the log of the agent holds it as row r, with `"for"`
//! when people are its readers, and `{"refused": k, "why": text}` that it changed nothing. A field that nobody knows is passed over, but a line that asks for
//! nothing is refused with the names of its fields. One with no field, `{}`, says that its client is there. A client that reads no answers is asked nothing more
//! until it reads, so what waits for it has a bound. Each question ends with one line more, behind the entries before it, also for who says it again:
//! `{"answered": k, "value": v}`, or `{"ended": k, "why": text}` when no answer comes. The log of the agent names it `ask<r>` and says who asked.
//!
//! # Agents
//!
//! `{"key": k, "to": label, "begin": {"model": m, "given": {}, "source": agent, "row": r}}` begins an agent, and `kept` names it: a label that was ever taken
//! gets a number. With a source it is a copy of that one at the end of the step of its event r, or as it stands. With `before` in place of `row` it is as that
//! one was before that step. `{"key": k, "to": agent, "end": "keep"}` ends one, and `"delete"` takes its files too, but never the last one that lives. With
//! `"rest"` it stays, but no timer of it counts and it takes no memory until a word or what it waits for comes. One that works is refused, and `rests` beside
//! its model says since when. An agent speaks to another by these lines, with its name as who speaks and its call as the key, so a kill between the logs
//! neither loses nor doubles a word. To `kits@shop`, of another session, its daemon says them through `furb socket` with `by`, again when that link is cut.
//!
//! `{"key": k, "to": agent, "rename": name}` gives a living one another name, by the entry `["named", name, who]`. Each client that reads along, and one that
//! comes again with its first name in `entries`, hears `{"named": {"was": old, "is": name}}` once, and each line from there on has the new name. The name with
//! which it is born stays its address: a word to it still arrives, and no other agent gets it. Once `main` is deleted, a word to it is one to nobody.
//!
//! `{"key": k, "to": agent, "choose": true}` says to whom a person speaks from now on: what he says, asks or commands with no `to` goes to that agent as
//! long as it lives, also after a restart, and else to the first one. `people` has it beside his name as `agent`, by the name of its birth. Such a line that
//! comes again goes where it went at first, whatever he chose since. An agent chooses nobody. What he began to write goes with him by [`What::Keep`].
//!
//! An agent can be taken back to an earlier moment of its log. Its readers then get `["back", row, model, [names], given]`: it is as before that row, with
//! that model and `me.given`, and of what was open only these names go on. What lies between stays in the log, and out of its past.
//!
//! # Commands
//!
//! `{"key": k, "to": agent, "command": "/model opus"}` is an event as well: it calls the function `model` of that agent with no model between. After `kept`
//! with the row r, its answer is the entry `["say", "command<r>", who, "command<r>", text, failed]`. Who gave it also hears `{"answered": k, "value": text}`,
//! or `{"ended": k, "why": text}` when it failed or was stopped, or when its agent ended, cannot go on or went back to before it. What it starts outside is
//! signed by `command<r>`, and `{"stop": "command<r>"}` ends it. The end of what it left to run is one more such entry each, as `bash7: ok`. An unknown name is refused.
//!
//! `{"commands": {agent: [{"name": "bash", "kit": "furb", "label": "", "about": text, "words": [{"name": "command", "type": "text", "must": true}, {"name":
//! "timeout", "type": "number", "must": false, "default": 600}]}]}}` says what an agent can be told so, at each change. Words that must be there come
//! in their order, and the last takes the rest of the line. The others stand before or after those, as `timeout=60`. With none that must be there it
//! takes all in their order. `kit` is the kit that gives it, or `furb`. `label` is its name in a list for people: empty for one meant for agents,
//! which a person can give too, and missing when its kit does not say for whom it is. `of` in a word says what it names, as `"agent"`, or lists its
//! few values. `now` stands at an older name, for that of today. A command can have its kit in front, as `/git:commit`. Of two kits with one name the
//! last to begin has the bare name, and the other one is listed so. A window hears those of the agent alone that its last `view` names, as `{"view": agent, "most": 0}`.
//!
//! # Settings
//!
//! `{"config": {"keys": [{"key": "kits.clock.quiet", "value": 60, "default": 30, "type": "seconds", "title": text, "about": text, "file": path, "line": 7}],
//! "wrong": [{"file": path, "line": 9, "key": key, "why": text, "unknown": false}]}}` holds every setting, at each change of one, whoever made it. `file` and
//! `line` are null when the default holds. `unknown` tells a name of the project that a newer furb may know. A type is text, model, seconds, number, yes or no,
//! secret, words with ` or ` between them, or `list of ` one of these. `list of tables` comes with `"fields": [{"key": "name", "type": "text", "about":
//! text}]`. A secret is only its place: `{"file": path}`, `{"env": name}` or `{"keychain": service}`. `kits.<name>.on` turns a kit on and off. `commands`
//! beside it lists those of a kit that is off. A wrong line counts as not there. `/config <key> <value>` changes a setting, and answers with its file and line.

pub use furb_machine::{Fault, Result};

use compio::net::UnixStream;
use serde::{Deserialize, Serialize};
use serde_json::{Value, value::RawValue};
use std::{borrow::Cow, collections::BTreeMap, fs, io, os, path::{Path, PathBuf}, process::Child, result, sync::mpsc::Sender, time::Duration};

mod site;
mod socket;

/// The first agent of a session, by the name of its birth. He who never chose another one speaks to it when he names nobody.
pub const MAIN: &str = "main";

/// The variable in which each command of an agent finds who runs it, as `main@7f49a9f82298`: the agent, and the folder of its session.
pub const BY: &str = "FURB_BY";

/// The variable by which who starts a daemon names the folder of a session that stands. When it is gone by then, a person removed it, and nobody makes it anew.
pub const STANDS: &str = "FURB_STANDS";

/// Room for the bytes of a client that is larger than this is given back once what filled it is gone.
pub const KEPT: usize = 256 << 10;

/// The file in the folder of a session that a person put away, with the time. It goes with his next word there or the next window that he opens on it.
pub const ARCHIVED: &str = "archived";

/// How a session stands, as its daemon keeps it in the file [`Stands::FILE`] of its folder, so whoever lists the sessions reads no log.
#[derive(Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Stands {
  /// When one of its agents last heard something, in whole seconds, so a session at work writes no more often for that alone.
  pub at: f64,
  /// How the first words of a person there begin, on one line.
  pub first: String,
  /// Who said them: a person as `@ada`, or the agent of another session as `main@7f49a9f82298`.
  pub by: Option<String>,
  /// The bytes of the logs of all its agents.
  pub size: u64,
  /// The folder whose furb it runs, when `FURB_ROOT` named another one than that of its program as it began.
  pub texts: Option<PathBuf>,
  /// Each agent that lives, the first one before all others. A daemon of an older furb writes none.
  #[serde(default)]
  pub agents: Vec<Talk>,
}

/// How one agent of a session stands, so who lists the sessions tells each talk that a person has there.
#[derive(Clone, PartialEq, Serialize, Deserialize)]
pub struct Talk {
  /// Its name of now.
  pub name: String,
  /// The name of its birth, which never changes.
  pub born: String,
  /// How the first words of a person to it begin, on one line. Empty while there are none.
  pub first: String,
  /// When it last heard something, in whole seconds.
  pub at: f64,
  /// When it last said something to people or gave one of them an answer. None while it did not.
  pub said: Option<f64>,
  /// What it does, and why it does nothing.
  #[serde(flatten)]
  pub state: State,
  /// The kind of its newest call that is open, and the first line of the first word of that.
  pub does: Option<(String, String)>,
  /// Each question of it that waits for a person: the name of the call and its first line.
  pub asks: Vec<(String, String)>,
  /// The folder of each call at work, whose process can outlive the daemon.
  pub works: Vec<PathBuf>,
}

/// What an agent does as its daemon sees it, with a sentence on why where it does nothing: the first of these that is true. A session does the
/// first that one of its agents does.
#[derive(Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(tag = "state", content = "why", rename_all = "lowercase")]
pub enum State {
  /// It cannot go on.
  Halted(String),
  /// A question of it waits for a person.
  Asks,
  /// A reply or a call of its own runs.
  Works,
  /// It asks no model until somebody lets it go on.
  Paused(String),
  /// It waits for a word.
  Rests,
}

impl Stands {
  /// Its name in the folder of a session.
  pub const FILE: &str = "stands";
  /// So many signs at most has the name of a session, and `first`.
  pub const LONGEST: usize = 80;
}

/// Where a session stands, and with what its daemon is started.
pub struct Site {
  /// The folder with all that the session keeps.
  pub session: PathBuf,
  /// The folder in which it works.
  pub folder: PathBuf,
  /// What names a session beside the first one of its folder. The first one has none.
  pub beside: Option<String>,
  /// Whether its daemon goes on once the process that started it is gone. That of a run ends with it.
  pub stays: bool,
}

/// The way to the daemon of a session, with the one that this process started, if it did. Give the same one to each [`talk`].
pub struct Daemon<'site> {
  site: &'site Site,
  child: Option<Child>,
  starts: u32,
}

/// What a person may do. Each right holds those before it.
#[derive(Clone, Copy, Debug, Default, Deserialize, Serialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "lowercase")]
pub enum May {
  /// He takes no part.
  #[default]
  Nothing,
  /// He reads along.
  Read,
  /// He speaks, asks and answers.
  Speak,
  /// He calls functions and runs programs, as the owner does.
  Command,
}

/// What a session knows of who speaks through one connection.
pub struct Caller {
  /// His name: that of an agent, or one with `@`, which is that of the owner until a login gives another.
  pub who: String,
  /// The last row that he has of each agent, once he reads entries. The session moves it on with each row that it sends him, and reads him an
  /// agent that does not stand in it from its first row on.
  pub from: Option<BTreeMap<String, i64>>,
  /// How many rows before the end he wants at most of the agents that he did not name in `from`. The session uses it once, to give each of them
  /// its place in `from`, and leaves nothing here. So an agent that begins later is read whole.
  pub last: Option<i64>,
  /// The view with which he begins, and how many rows of its past he wants. The session uses it once, as it gives him his place in each agent,
  /// so no row is missing or twice between that past and what comes after it.
  pub view: Option<(String, usize)>,
  /// How far the connection came.
  pub stage: Stage,
}

/// How far a connection came.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stage {
  /// It has said nothing yet, so a login can still name it.
  Fresh,
  /// It gave its first line, so its name stays as it is.
  Speaks,
  /// It is a window, whose person counts as here.
  Window,
  /// It is told no more than what waits for it, and then it ends.
  Ends,
}

/// What a line of a client asks and for whom. It borrows from the line, so what is refused or known already takes no memory.
pub struct Asked<'a> {
  /// The agent that it is for, or what a new one should be called. Without it the session finds who hears what is said.
  pub to: Option<Cow<'a, str>>,
  /// The agent of a session that says it through this client, or nothing when the client speaks for himself.
  pub by: Option<Cow<'a, str>>,
  /// What it asks of the session.
  pub what: What<'a>,
}

/// What a line of a client asks of a session.
pub enum What<'a> {
  /// Nothing more than what the [`Caller`] holds now.
  Nothing,
  /// To be taken for the guest of this name. Nobody has looked yet whether he may come.
  Login(String),
  /// A part of the past of a view.
  View {
    /// The agent that he looks at. That of the first agent shows also what all others and people say.
    of: Cow<'a, str>,
    /// The first row that he has of each agent, as the part after this one named them, or nothing for the end of the past. An
    /// agent that it leaves out gives none.
    before: Option<BTreeMap<String, i64>>,
    /// How many rows at most.
    most: usize,
  },
  /// Something that no log holds.
  Look(Look),
  /// The files and the folders that hold the letters of this word in their order, the best first. A folder ends with `/`. When the word can be a path,
  /// such as `src/` or `~`, what stands there comes first. It counts from the folder of the agent, and what was sought while that was read anew is
  /// answered once more after that.
  Paths {
    /// Some letters of a path, or a path as a shell reads it, as far as he typed it.
    word: String,
    /// Whether folders alone are meant.
    folders: bool,
    /// Whether he may see what stands outside of the folder of the session.
    outside: bool,
  },
  /// What the program `look.py` of the kit of this name prints for this value.
  Show(String, Value),
  /// What each agent is and does.
  Agents,
  /// Who takes part.
  People,
  /// How much of what the model of the agent reads is what, or the text of this part before its turns.
  Context(Option<String>),
  /// With 0 all that the model of the agent read and wrote, and with the number of a row the longest text in that row.
  /// A second row is the one up to which that past counts, so what the agent let go of since then stands there too.
  Past(i64, Option<i64>),
  /// A new agent.
  Begin(Begin),
  /// That the agent rests or ends.
  End(End),
  /// Another name for the agent.
  Rename(Cow<'a, str>),
  /// That this person speaks to the agent from now on when he names nobody.
  Choose,
  /// `{"key": k, "keep": name, "value": any, "was": n, "until": key}`: a thing of the owner beside his talk, such as the draft of a message, for all his
  /// clients. It wakes no agent and stands in no log. `{"kept": k, "is": n}` says that a kill of the daemon loses it no more, and `n` is the next `was`.
  ///
  /// Each client of his that reads entries hears `{"keeps": {name: {"value": any, "is": n, "until": key}}}` before the first entry, also when it is empty,
  /// and then the names that another client changed, with null for what is over. A number is larger than each one before, also after a restart.
  /// When another one stands there than he knows, `keeps` says it anew and the line is refused. What stands there already is kept already, whatever `was`
  /// says. A line of more than 1 MiB is refused, and one of a guest or with `by` too.
  Keep {
    /// What each client calls it, such as `draft`.
    name: Cow<'a, str>,
    /// None drops it.
    value: Option<&'a RawValue>,
    /// The number that this client knows of it, or 0.
    was: u64,
    /// The key of the line by which it will be sent. Once a log holds that line the thing is over, and no later one can wait for the same key.
    until: Option<Cow<'a, str>>,
  },
  /// The end of all that goes on.
  Stop,
  /// An event as JSON, such as `["command", "@ada", "/model opus"]`, and the line of it when it is a command.
  Event(String, Option<Cow<'a, str>>),
  /// A message or an ask. Whom it is for is open until somebody looked at the name in front of it.
  Said(Words<'a>),
  /// An answer to an ask of the agent to people, such as `ask7`, or why it gets none.
  Answer(Cow<'a, str>, Result<&'a RawValue, Cow<'a, str>>),
}

/// How an agent that nobody needs now goes.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum End {
  /// It goes on once somebody uses it.
  Rest,
  /// It only stands to be read.
  Keep,
  /// Its files go too.
  Delete,
}

/// What a message or an ask says, with the names in front of it still there.
pub struct Words<'a> {
  reader: Cow<'a, str>,
  about: Cow<'a, str>,
  text: Cow<'a, str>,
  /// The type of the answer and the first programs, when it is an ask.
  asks: Option<(Cow<'a, str>, Vec<socket::Word<'a>>)>,
}

/// Whom a name in front of a message means.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Whom {
  /// The agent of that name.
  Agent,
  /// A person, or all of them.
  Person,
  /// Nobody, so it is a part of what is said.
  Nobody,
}

/// With what an agent begins.
#[derive(Debug, Default, Deserialize)]
#[serde(default)]
pub struct Begin {
  /// Its model, which can be the name of a list, or nothing for that of its source, and with no source for that of the settings.
  pub model: String,
  /// What it finds in `me.given`.
  pub given: Value,
  /// The agent that it is a copy of, or nothing.
  pub source: String,
  /// The event of the source with whose step the copy ends, or 0 for the last one.
  pub row: i64,
  /// The event of the source before which the copy ends, or a call of its step, or 0 for none.
  pub before: i64,
}

/// What a client can ask to see and no log holds.
pub enum Look {
  /// The files that fit these patterns, such as `src/*.rs`, each with its text, up to so many bytes.
  Files(Vec<String>, usize),
  /// The bytes of the file at this path, such as an image, unless their digest is the known one. A person who may see no file has no path.
  Bytes(Option<String>, String),
  /// The models that can answer.
  Models,
}

/// Reaching a session.
impl Site {
  /// The socket at which its daemon listens.
  pub fn socket(&self) -> PathBuf { self.session.join("socket") }

  /// The right to serve this session, for as long as the file is held, or nothing while another daemon has it, or becomes another build.
  /// Who takes it to serve signs it by `furb_machine::sign`, so that [`Site::end`] finds it when it hangs.
  pub fn lock(&self) -> Result<Option<fs::File>> { site::lock(self) }

  /// Ends the daemon of the session at once, as one that hangs, and says whether there was one. The log keeps all, so the next one that
  /// [`talk`] or [`Daemon::join`] starts goes on with it.
  pub fn end(&self) -> Result<bool> { site::end_daemon(self) }
}

impl<'site> Daemon<'site> {
  /// None yet. `starts` says whether one may be started: who asks what only a daemon that runs can answer starts none.
  pub fn new(site: &'site Site, starts: bool) -> Self { Self { site, child: None, starts: u32::from(starts).saturating_mul(site::STARTS) } }

  /// A connection to the daemon of the session. One is started when none holds the session and this may start one. It outlives this process,
  /// unless the session is that of one run: that one ends when its stdin does, so also when this process is killed.
  pub fn join(&mut self) -> Result<os::unix::net::UnixStream> { site::join(self) }

  /// Lets the daemon of a run end: its stdin ends, so it stops its jobs and goes. One that does not go is killed.
  pub fn end(self) -> io::Result<()> { site::end(self) }
}

/// Goes to a session, says `event` when there is one, and calls `each` with every line that comes back.
///
/// First come at most `last` entries of each agent from before now, or with none all from the first one on, and then what happens. `each`
/// says whether it has what it wanted. With false the next line comes. With true `talk` closes its connection and returns, and what the
/// event began goes on in the session. An error of `each` ends `talk` with that error, and so does a line that says why nothing comes.
///
/// A lost connection is made again. An event is then said again too, and its key lets the session know it, so it counts once. The entries go on
/// where they stood, so each comes once, also one from the time between. A daemon that says nothing for five seconds is told on stderr, with the
/// command that helps, and `talk` goes on waiting.
pub fn talk(daemon: &mut Daemon<'_>, event: Option<&Value>, last: Option<u32>, each: impl FnMut(&Value) -> Result<bool>) -> Result<()> {
  site::talk(daemon, event, last, each)
}

/// Says `what` on stderr once `after` has passed, unless the value that it gives was dropped before: keep that one for as long as you wait.
pub fn late(after: Duration, what: String) -> Sender<()> { site::late(after, what) }

/// The path by which this process was called, such as a link that each update moves to a newer furb.
///
/// `env::current_exe` names the file behind a link on Linux. The first call finds it, so it comes before an update can move that link.
pub fn program() -> Result<PathBuf> {
  site::program()
}

/// What `look` finds, which looks so many times at most, 10 ms apart. It blocks, so nothing of a loop may run on this thread yet.
pub fn soon<T>(looks: u32, look: impl FnMut() -> Option<T>) -> Option<T> { site::soon(looks, look) }

/// The PATH of a program that furb starts for a person, also one beside his window.
///
/// It is his own, with that of his login shell before it when `login` gives one, and behind them the folder of `program`, so a landing moves nothing.
/// Where the installer put a python3 beside it, that one is found too. With no PATH at all there is none here either, since the system has one of its own.
pub fn path(login: Option<&str>, program: &Path) -> Option<String> { site::path(login, program) }

/// A key that no other event has.
pub fn key() -> String { site::key() }

/// The rights of people.
impl May {
  /// Reads a right from its word, or says which there are.
  pub fn of(word: &str) -> result::Result<Self, String> { socket::may(word) }

  /// Its word, such as `speak`.
  pub fn word(self) -> String { socket::word(self) }

  /// What an ask takes. Its first programs run as they stand, and so does a type that calls something, with no model between.
  pub fn asking(answer_type: &str, crafted: bool) -> Self { socket::asking(answer_type, crafted) }
}

/// The name of a person as a session writes it, such as `@bob` for `bob`, or why it is none.
pub fn person(word: &str) -> result::Result<String, String> { socket::person(word) }

/// Serving clients.
impl Caller {
  /// Who comes through the socket. It opens to the account of the machine alone, so he is `owner` until a login says else.
  pub fn new(owner: &str) -> Self { Self { who: owner.to_owned(), from: None, last: None, view: None, stage: Stage::Fresh } }

  /// Reads one line of this client, who holds the right `may` now: its key, and what it asks, or why that cannot be in words for who wrote the
  /// client. An event counts once by its key, and the answer to a look names it. It is empty when the line gives none. `owner` is who can give him more.
  ///
  /// A line can also say from which rows the client reads, or that it is a window. That changes `from`, `last` and `stage` here, and when the
  /// line asks for nothing else it is [`What::Nothing`]. No line changes `who`: a login comes back as [`What::Login`], and the session decides.
  pub fn asked<'a>(&mut self, line: &'a str, may: May, owner: &str) -> (Cow<'a, str>, result::Result<Asked<'a>, String>) { self.read(line, may, owner) }
}

/// Finding who is meant.
impl Words<'_> {
  /// The name in front and one more right behind it, or nothing when the line names people as its readers or when no name stands in front.
  pub fn names(&self) -> Option<(&str, Option<&str>)> { socket::names(self) }

  /// Whether it waits for an answer, which only an agent gives.
  pub const fn asks(&self) -> bool { self.asks.is_some() }

  /// The event as JSON, such as `["message", "@ada", "", "", "hello"]`, that `who` says when the name in front means `whom`.
  pub fn event(&self, who: &str, whom: Whom) -> String { socket::event(self, who, whom) }
}

/// What a client wrote after `rest`, with where its last whole line ends, or nothing once he left.
///
/// Take the lines away, and give what is left back as `rest`: it is the start of the next line, and the same memory takes what comes.
///
/// Drop it only together with the connection: `rest` goes with it, and perhaps bytes that came.
pub async fn lines(stream: &UnixStream, rest: Vec<u8>) -> Option<(usize, Vec<u8>)> { socket::lines(stream, rest).await }

/// Writes to a client, and says whether he is still there. After the `last` bytes he reads an end. It gives the memory of the bytes back.
///
/// Drop it only together with the connection: he may have got a part of a line.
pub async fn send(stream: &UnixStream, bytes: Vec<u8>, last: bool) -> (bool, Vec<u8>) { socket::send(stream, bytes, last).await }

/// What the program of a provider wrote, as `[program, used, spent]`.
///
/// It is the program that the model replied, how many tokens it read and wrote, and the rest of what the provider says of them: `read` from its cache, `written` to it, `new` beside both, `out`, the `window` of
/// the model, for how many seconds the cache `keeps` it, what it costs at list price in `usd`, and whether a subscription covers it, as `plan`.
///
/// It writes a JSON object to a line too: `{"text": part}` for each part of the program, and `{"done": {"used": n}}` at the end.
/// A line with `again` takes back the text and the thought before it: the reply broke off, and the provider asks once more.
/// `{"thinks": part}`, the next words of a thought, and `{"thought": n}`, its tokens by now, are for a person alone, so [`replied`] drops them.
/// As soon as the model says what it read, `{"spent": {..}}` tells that in the form of `done`, so that a reply which is stopped counts too.
pub fn replied(out: &str) -> result::Result<Value, String> { socket::replied(out) }

/// What a reply that was stopped spent, in the form of [`replied`] with no program, when its provider said so before the stop.
pub fn spent(out: &str) -> Option<Value> { socket::spent(out) }
