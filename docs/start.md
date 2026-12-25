# The first hour

Each step takes a minute or two, and each one works by itself.

## 1. Open it

```sh
cd my-project
furb
```

One folder has one session. Come back in a month and `furb` opens the same one, with all that was said and made there.

## 2. Say something real

Take a task that you had to do today anyway, and say it as you would to a colleague. You see the program grow, and each line begins to run before the next is written. Beside a line stands what came of it. Press it to see more.

## 3. Interrupt

Write while it works and press Enter. It hears you at its next step and goes on from there. Press `■ stop` beside one command to stop that one alone, and Esc twice to stop all of it.

## 4. Hand it things

| Type | For |
|---|---|
| `@` | a file, a folder or an agent |
| `$` | a skill |
| `/` | a command |
| Ctrl+V | an image from the clipboard |

`/help` or F1 finds the rest by a few letters.

## 5. Look at an agent

When furb begins other agents, they stand in the side. Press one, and you see its work and can talk with it. Ctrl+B shows or hides the side.

## 6. Try its Python

Ctrl+Y turns the input into a line of Python that runs in the module of the agent, with every name that it has bound. Look into a value, or call a function that it wrote.

## 7. Take another model

F2 lists the models that answer on this machine, and F3 how much they think. `/claude_login`, `/codex_login` and `/openrouter_login` sign you in. A model of Ollama, LM Studio or llama.cpp that runs here is in the list by itself.

## 8. Go back

`/rewind` shows the moments of the session. Take one, and the files go back with it when you want. Nothing is lost by it: you can go forward again.

## 9. Go away

Close the window. The work goes on. Open `furb` again, and it shows what happened since. `/recap` tells it in a few rows. `/away` before you leave lets furb decide by itself what it would have asked, and keeps a list of that for you.

## 10. Make it yours

Say what you miss: "Put the state of CI at the top of the window." furb writes a kit for it, and your open window loads it without a restart. [Write a kit](../kits/README.md) says how that works.

---

[Commands](commands.md) and [Settings and kits](settings.md) are made from the program itself, so they are never old.
