/**
 * furb from TypeScript: open a session, say, ask for a typed value, read what comes, stop.
 *
 * Copy this file beside yours. It needs the program furb, and Node 22.18, Bun or Deno, which run it as it stands.
 *
 *   import { Session } from "./furb.ts";
 *   const slow = await new Session().ask<string[]>("Which tests take over a second?", "list[str]");
 */
import { execFile, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { promisify } from "node:util";

/** One thing that happened. `said` has its kind first: pass over one that you do not know. */
export type Entry = { agent: string; row: number; at: number; cause: number; said: unknown[] };
export type Row = { id: string; name: string; folder: string; state: string; [more: string]: unknown };

const FURB = process.env.FURB ?? "furb";

async function furb(words: string[], folder = ".", text = ""): Promise<string> {
  const run = promisify(execFile)(FURB, words, { cwd: folder, maxBuffer: Infinity });
  run.child.stdin?.on("error", () => {}).end(text); // furb can refuse the words before it reads the text, and then it says why
  const got = await run.catch((why) => { throw new Error(why.stderr?.trim().replace(/^furb: /, "") || why.message); });
  process.stderr.write(got.stderr);
  return got.stdout.replace(/\n$/, "");
}

/** Each session of this machine. */
export async function sessions(): Promise<Row[]> {
  return JSON.parse(await furb(["sessions", "--json"])).sessions;
}

export class Session {
  readonly folder: string;
  readonly name: string;

  /** The session of a folder, which a person can have open there too. With no session there it begins. */
  constructor(folder = ".", name = "") {
    this.folder = folder;
    this.name = name;
  }

  /** The one with this name or id, from any folder. */
  static named(name: string): Session {
    return new Session(".", name);
  }

  /** One more in a folder, beside those that are there. */
  static async begin(folder = "."): Promise<Session> {
    return Session.named(await furb(["sessions", "new", "."], folder));
  }

  #words(...words: string[]): string[] {
    return this.name ? ["--in", this.name, ...words] : words;
  }

  /** The answer, as a value of a type in the words of Python. It can take minutes. With a key it is asked once: the same key gives the same answer again. */
  async ask<T = string>(text: string, type = "str", key = ""): Promise<T> {
    const told = await furb(this.#words("ask", `--type=${type}`, ...(key ? [`--key=${key}`] : [])), this.folder, text);
    return type === "str" ? (told as T) : JSON.parse(told);
  }

  /** Tell it something and go on, or give it a command, such as "/recap", for what came of it. */
  say(text: string, key = ""): Promise<string> {
    return furb(this.#words("say", ...(key ? [`--key=${key}`] : []), "--", text), this.folder);
  }

  /** Stop all that goes on there. What was done stays. */
  stop(): Promise<string> {
    return furb(this.#words("stop"), this.folder);
  }

  /** Each entry from this call on, behind the `last` ones before it. */
  async watch(last = 0): Promise<AsyncGenerator<Entry>> {
    const words = this.#words("watch", `--last=${last}`);
    const cwd = this.folder;
    const news = (async function* () {
      const child = spawn(FURB, words, { cwd, stdio: ["ignore", "pipe", "inherit"] });
      let why = "furb watch ended, and said why on stderr";
      child.on("error", (fault) => { why = fault.message; }); // with nobody to hear it, a furb that is not there would end the whole program
      try {
        for await (const text of createInterface({ input: child.stdout })) {
          const line = JSON.parse(text);
          if (line.open) yield line;
          else if (line.entry) yield line.entry;
        }
        throw new Error(why);
      } finally {
        child.kill();
      }
    })();
    await news.next(); // the line `open`: from it on nothing is missed, so what you say next is heard here, and to close it ends furb also when nothing was read
    return news;
  }
}
