# The first hour

Each step takes a minute or two and works by itself.

1. **Open it.** `cd my-project`, then `furb`. Come back in a month, and `furb` in this folder opens the same session. Ctrl+N begins another one beside it, and until your first word the row under the input sets its folder, name, kits and model.
2. **Say something real.** Take a task that you had to do today anyway, and say it as you would to a colleague. You see the program grow, and each line begins to run before the next is written. Beside a line stands what came of it. Press it to see more.
3. **Interrupt.** Write while it works and press Enter: it goes on from there with your words. `■ stop` beside a command ends that one alone, and Esc twice ends all.
4. **Hand it things.** `@` brings a file, a folder or an agent, `$` a skill and `/` a command. With the kit for images Ctrl+V pastes one.
5. **Look at an agent.** When furb begins others, they stand in the side. Press one: you see its work and can talk with it.
6. **Try its Python.** Ctrl+Y turns the input into a line of Python that runs where the agent runs, with every name that it has bound.
7. **Take another model.** F2 lists the models that answer here, and → sets how much one thinks. `/login` adds more.
8. **Hold it.** `/pause`, `/resume` and `/stop` take the name of anything that runs, or none for the agent itself.
9. **Go away.** Close the window. The work goes on, and the next `furb` shows what happened since.
10. **Make it yours.** Say what you miss: "Put the state of CI at the top of the window." furb writes a kit for it, and your open window has it without a restart. [Write a kit](../kits/README.md) says how that works. Others are made already, such as images, a browser and your voice: run `git clone https://github.com/uael/furb-store ~/.furb/home/kits/store` once, press Enter on `Kit store` in `/kits`, and then `/store` lists them and Enter installs one.

When furb or a session does not start, `furb repair` in a shell mends what it can and says what was wrong.

`/help` finds each key and command by a few letters, `/config` each setting with what it does, and `/history` whatever you once sent.
