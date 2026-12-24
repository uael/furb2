def barestart(s):
  """From a bare start, as over ssh or from an app, each command said that the tools of the person are not there."""
  his, shell = s.folder / "his", s.folder / "sh"
  his.mkdir(); (his / "histool").write_text("#!/bin/sh\necho found\n"); (his / "histool").chmod(0o755)
  shell.write_text(f'#!/bin/sh\necho words of his profile\n[ "$1" = -l ] || exit 9\nPATH="{his}:$PATH"; export PATH; shift; exec /bin/sh "$@"\n'); shell.chmod(0o755)
  def found(key): return s.answer(s.ask(key, "got = await bash('histool', ok=None)\nanswer([got.code, str(got).strip()])"), most=60)
  s.env.update(SHELL=str(shell), PATH="/usr/bin:/bin:/usr/sbin:/sbin", TERM="dumb"); s.again()
  law((got := found("a"))[0] == 127, "a daemon that a terminal started asks another shell for its PATH:", got)
  del s.env["TERM"]; s.again()
  law((got := found("b")) == [0, "found"], "from a bare start a command that needs the PATH of his login shell gives", got)
