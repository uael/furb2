//! A sandbox through its public contract: it goes on from its snapshot, and a program that never ends is cut.

#![expect(clippy::unwrap_used, reason = "a test fails by a panic")]

use compio::runtime::Runtime;
use furb_agent::{Interpreter, Start, Stopped, compile};
use furb_machine::files::replace;
use furb_machine::files::{Kind, keep, kept};
use std::{env, fs, path::Path, process};

/// Enough for a step of this test, and soon used up by a loop.
const FUEL: u64 = 1_000_000_000;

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
      fs::copy(home.join("interpreter").join(name), folder.join(name)).unwrap();
    }
    let interpreter = Interpreter::new(&folder, &home).unwrap();
    assert_ne!(interpreter.name(), small);
    interpreter.open(&Start { memory: None, snapshot: &folder.join("snapshot"), texts: &texts(), chance: 0 }).await.unwrap();
    fs::remove_dir_all(&folder).unwrap();
  });
}

const ASKED: &str = r#"["ask","ask2","int","How many?",[],"@ada"]"#;

#[test]
fn a_sandbox_goes_on_from_its_snapshot_and_a_loop_is_cut_with_its_name() {
  Runtime::new().unwrap().block_on(async {
    let home = Path::new(&env::var("HOME").unwrap()).join(".cache/furb-v2");
    let interpreter = Interpreter::new(&home.join("interpreter"), &home).unwrap();
    let (folder, texts) = (env::temp_dir().join(format!("furb-agent-{}", process::id())), texts());
    fs::create_dir_all(&folder).unwrap();
    let open = async |memory: Option<&[u8]>| {
      let saved = memory.map(|memory| {
        let (path, kind) = (folder.join("pages"), Kind { name: "pages", version: 1 });
        keep(&path, kind, "", memory).unwrap();
        kept(&path, kind).unwrap().unwrap()
      });
      interpreter.open(&Start { memory: saved.as_ref(), snapshot: &folder.join("snapshot"), texts: &texts, chance: 0 }).await.unwrap().with_fuel(FUEL)
    };

    let mut one = open(None).await;
    one.step(1.0, 1, r#"["created","agent1","script"]"#.as_bytes()).await.unwrap();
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

    let mut late = open(Some(&snapshot)).await;
    late.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    late.step(3.5, 4, answer.as_bytes()).await.unwrap();
    assert!(one.memory() != late.memory(), "another time gave the same memory, so the comparison proves nothing");

    let mut cut = open(Some(&snapshot)).await;
    cut.step(2.0, 2, ASKED.as_bytes()).await.unwrap();
    let why = cut.step(3.0, 4, r#"["done","reply3",["while True: pass",10],null]"#.as_bytes()).await.unwrap_err();
    assert!(matches!(&why, Stopped::Cut { program, .. } if program == "reply3"), "{why:?}");
    fs::remove_dir_all(&folder).unwrap();
  });
}
