//! A sandbox through its public contract: it goes on from its snapshot, and a program that never ends is cut.

#![expect(clippy::unwrap_used, reason = "a test fails by a panic")]

use compio::runtime::Runtime;
use furb_agent::{Interpreter, Start, Stopped, compile};
use furb_machine::files::{Kind, keep, kept, replace, written};
use std::{env, fs, os::unix::fs::{MetadataExt as _, symlink}, path::Path, process, thread, time::Duration};

/// Enough for a start on a machine with nothing prepared and a step of this test, and soon used up by a loop.
const FUEL: u64 = 10_000_000_000;

fn texts() -> String {
  let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
  let text = |name: &str| fs::read_to_string(root.join(name)).unwrap();
  serde_json::to_string(&(text("crates/furb-agent/interpreter/kernel.py"), text("crates/furb-agent/text/engine.py"), Vec::<(String, String)>::new())).unwrap()
}

/// What was compiled from another interpreter ran under the name of this one, and what another wasmtime had compiled let nothing open.
#[test]
fn only_what_was_compiled_from_an_interpreter_runs_for_it() {
  Runtime::new().unwrap().block_on(async {
    let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
    let folder = env::temp_dir().join(format!("furb-agent-compiled-{}", process::id()));
    fs::create_dir_all(&folder).unwrap();
    let target = format!("{}-{}", env::consts::ARCH, if cfg!(target_os = "macos") { "apple-darwin" } else { "unknown-linux-gnu" });
    // The smallest module that there is, which has no Python in it.
    replace(&folder.join("interpreter.wasm"), b"\0asm\x01\0\0\0").unwrap();
    replace(&folder.join("library.json"), b"{}").unwrap();
    compile(&folder, &target).unwrap();
    let compiled: Vec<_> = fs::read_dir(&folder).unwrap().map(|one| one.unwrap().path()).filter(|path| path.extension().is_some_and(|end| end == "cwasm")).collect();
    assert_eq!(compiled.len(), 1);
    let small = Interpreter::new(&folder, &home).unwrap().name().to_owned();
    replace(&compiled[0], b"of another version").unwrap();
    Interpreter::new(&folder, &home).unwrap();

    compile(&folder, &target).unwrap();
    for name in ["interpreter.wasm", "library.json"] {
      replace(&folder.join(name), &fs::read(home.join("interpreter").join(name)).unwrap()).unwrap();
    }
    let interpreter = Interpreter::new(&folder, &home).unwrap();
    assert_ne!(interpreter.name(), small);
    interpreter.open(&Start { memory: None, snapshot: &folder.join("snapshot"), texts: &texts(), chance: 0 }).await.unwrap();
    fs::remove_dir_all(&folder).unwrap();
  });
}

/// Sessions that began side by side on a machine with nothing compiled yet each compiled for minutes, and none of them was heard.
#[test]
#[expect(clippy::disallowed_methods, reason = "it waits on threads of its own, and no loop runs here")]
fn one_compiles_and_the_others_take_it() {
  let folder = env::temp_dir().join(format!("furb-agent-turn-{}", process::id()));
  fs::create_dir_all(&folder).unwrap();
  replace(&folder.join("interpreter.wasm"), b"\0asm\x01\0\0\0").unwrap();
  replace(&folder.join("library.json"), b"{}").unwrap();
  let cache = folder.join("cache");
  Interpreter::new(&folder, &cache).unwrap();
  let [kept] = fs::read_dir(&cache).unwrap().map(|one| one.unwrap().path()).collect::<Vec<_>>().try_into().unwrap();
  let compiled = fs::read(&kept).unwrap();
  fs::remove_file(&kept).unwrap();

  // This test is the one that compiles, and takes longer than another needs to do it too.
  let turn = fs::File::open(folder.join("interpreter.wasm")).unwrap();
  turn.lock().unwrap();
  thread::scope(|scope| {
    let waits = scope.spawn(|| Interpreter::new(&folder, &cache).map(drop));
    thread::sleep(Duration::from_millis(500));
    assert!(!kept.exists(), "it compiled beside the one that does so");
    replace(&kept, &compiled).unwrap();
    let made = fs::metadata(&kept).unwrap().ino();
    turn.unlock().unwrap();
    waits.join().unwrap().unwrap();
    assert_eq!(fs::metadata(&kept).unwrap().ino(), made, "it compiled what stood there by then");
  });
  fs::remove_dir_all(&folder).unwrap();
}

/// What a save writes at once.
const PAGE: usize = 4096;
const ASKED: &str = r#"["ask","ask2","int","How many?",[],"@ada"]"#;

#[test]
fn a_sandbox_goes_on_from_its_snapshot_and_a_loop_is_cut_with_its_name() {
  Runtime::new().unwrap().block_on(async {
    let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
    let interpreter = Interpreter::new(&home.join("interpreter"), &home).unwrap().with_fuel(FUEL);
    let (folder, texts) = (env::temp_dir().join(format!("furb-agent-{}", process::id())), texts());
    fs::create_dir_all(&folder).unwrap();
    let open = async |memory: Option<&[u8]>| {
      let saved = memory.map(|memory| {
        let (path, kind) = (folder.join("pages"), Kind { name: "pages", version: 1 });
        keep(&path, kind, "", memory).unwrap();
        kept(&path, kind).unwrap().unwrap()
      });
      interpreter.open(&Start { memory: saved.as_ref(), snapshot: &folder.join("snapshot"), texts: &texts, chance: 0 }).await.unwrap()
    };

    let mut one = open(None).await;
    one.step(1.0, 1, r#"["created","agent1","script",{"bare":true}]"#.as_bytes()).await.unwrap();
    let snapshot = one.memory().to_vec();
    let answer = r#"["done","reply3",["answer(1 + 1)",10],null]"#;
    one.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    assert!(one.said().unwrap().calls.get().starts_with(r#"[["reply", "ask2""#), "{:?}", one.said());
    one.step(3.0, 4, answer.as_bytes()).await.unwrap();
    assert!(one.said().unwrap().calls.get().contains(r#"["answer", "ask2", "ask2", 2]"#), "{:?}", one.said());

    let mut two = open(Some(&snapshot)).await;
    two.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    two.step(3.0, 4, answer.as_bytes()).await.unwrap();
    assert!(one.memory() == two.memory(), "the same events gave another memory");

    let own = written(two.memory(), PAGE);
    let same = |(at, page): (usize, &[u8])| snapshot.get(at * PAGE..at * PAGE + page.len()).map_or_else(|| page.iter().all(|byte| *byte == 0), |old| old == page);
    let lost: Vec<usize> = two.memory().chunks(PAGE).enumerate().filter(|one| !own[one.0] && !same(*one)).map(|(at, _)| at).collect();
    assert!(lost.is_empty(), "a save would miss what the agent wrote at these pages: {lost:?}");
    let (reads, other) = (own.iter().filter(|own| **own).count(), two.memory().chunks(PAGE).enumerate().filter(|one| !same(*one)).count());
    assert!(reads * 4 < own.len() * 3, "a save reads {reads} of {} pages, and the agent wrote {other}", own.len());

    let mut late = open(Some(&snapshot)).await;
    late.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    late.step(3.5, 4, answer.as_bytes()).await.unwrap();
    assert!(one.memory() != late.memory(), "another time gave the same memory, so the comparison proves nothing");

    let mut cut = open(Some(&snapshot)).await;
    cut.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    let why = cut.step(3.0, 4, r#"["done","reply3",["while True: pass",10],null]"#.as_bytes()).await.unwrap_err();
    assert!(matches!(&why, Stopped::Cut { program, .. } if program == "reply3"), "{why:?}");
    // A full memory is the fault of what was put there, so no session leaves its furb for it. Any other raise is one of the text that ran.
    let fails = async |code: &str| {
      let mut one = open(Some(&snapshot)).await;
      one.step(2.0, 2, r#"["kit","held","pass",{}]"#.as_bytes()).await.unwrap(); // only a kit that stood before lets its fault out
      one.step(3.0, 3, format!(r#"["kit","held","raise {code}",{{}}]"#).as_bytes()).await.unwrap_err()
    };
    let (full, raised) = (fails("MemoryError").await, fails("ValueError").await);
    assert!(matches!(&full, Stopped::Cut { .. }), "{full:?}");
    assert!(matches!(&raised, Stopped::Raised(why) if why.contains("ValueError")), "{raised:?}");
    fs::remove_dir_all(&folder).unwrap();
  });
}

/// Each new text of furb or a kit had an agent import the library of Python anew, which took four fifths of its first start.
#[test]
fn a_new_text_begins_from_the_modules_that_stand_and_gives_the_same_memory() {
  Runtime::new().unwrap().block_on(async {
    let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
    let folder = env::temp_dir().join(format!("furb-agent-imports-{}", process::id()));
    fs::create_dir_all(&folder).unwrap();
    symlink(home.join("compiled"), folder.join("compiled")).unwrap();
    let interpreter = Interpreter::new(&home.join("interpreter"), &folder).unwrap();
    let (one, other) = (folder.join("one"), folder.join("other"));
    let open = async |snapshot: &Path, texts: &str| interpreter.open(&Start { memory: None, snapshot, texts, chance: 0 }).await.unwrap().memory().to_vec();
    let first = open(&one, &texts()).await;
    let shared: Vec<_> = fs::read_dir(folder.join("imports")).unwrap().map(|file| file.unwrap().path()).collect();
    let [shared] = shared.as_slice() else { panic!("one file holds the modules, and not {shared:?}") };

    let (kernel, engine, kits): (String, String, Vec<(String, String)>) = serde_json::from_str(&texts()).unwrap();
    let made = fs::metadata(shared).unwrap().ino();
    open(&other, &serde_json::to_string(&(&kernel, format!("{engine}\n# another text"), &kits)).unwrap()).await;
    assert_eq!(fs::metadata(shared).unwrap().ino(), made, "another text made the modules again");

    // From modules that stand, from none, and from a file that is damaged.
    fs::remove_file(&one).unwrap();
    assert!(open(&one, &texts()).await == first, "the modules that stood gave another memory");
    for damage in [None, Some(b"of another version")] {
      fs::remove_file(&one).unwrap();
      damage.map_or_else(|| fs::remove_file(shared), |bytes| replace(shared, bytes)).unwrap();
      assert!(open(&one, &texts()).await == first, "modules that were made again gave another memory");
    }
    fs::remove_dir_all(&folder).unwrap();
  });
}
