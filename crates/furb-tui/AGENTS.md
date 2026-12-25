# furb-tui: the terminal as a face

Load `rust` before you change a line here, and `rust-io`: a terminal is a file that others write too. The trait is `crates/furb-client/src/face.rs`, and its unit here is a column.

Only what a terminal alone has stands here: bytes, signals, its modes and its size. A rule of layout, a word for a person or the name of a widget is refused by `cargo xtask check apart`.

- **A window that goes over leaves the terminal as it stands**, with its page, in the second screen and with no echo, so nothing blinks between two windows. Until the next one enters, no word would reach a person: `tell` in `crates/furb/src/talk.rs` gives the terminal back first, by `gives_back` of `term.rs`.
- **An image goes only to a terminal whose name stands in `DRAWS`** of `term.rs` (85). Another one can answer `a=q` with OK and still show the signs that stand in the place of the image, so that answer decides nothing (60). There the name of the image stands, and a press opens it.
- What only some terminals can do, such as an image or a light under the pointer, turns on by their name, and elsewhere words and keys give the same.
- A title, a copy and a status lose each sign of control in `plain`, or a text of a session would steer the terminal.
