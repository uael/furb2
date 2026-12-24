#!/usr/bin/env python3
"""about.py: what the list of skills needs of this machine, as {"plugins": {name: folder}, "here": "https://github.com/owner/name/tree/branch", "session": its folder}.

It runs outside of the agent since the settings of Claude Code and Codex can hold a key and the address of a repository a token: what an agent reads stands in its log."""
import glob
import json
import os
import re
import subprocess


def load(path):
  try:
    with open(os.path.expanduser(path)) as file:
      return json.load(file)
  except (OSError, ValueError):
    return {}


def plugins():
  """Those that are on here, as Claude Code says it. A project can turn one on or off for itself."""
  on, held, found = {}, load('~/.claude/plugins/installed_plugins.json').get('plugins') or {}, {}
  for path in '~/.claude/settings.json', '.claude/settings.json', '.claude/settings.local.json':
    on.update(load(path).get('enabledPlugins') or {})
  for plugin in on:
    places = [one['installPath'] for one in held.get(plugin) or [] if os.path.isdir(one.get('installPath', ''))]
    if on[plugin] and places:
      found[plugin.split('@')[0]] = places[0]
  for plugin, folder in codex():
    found.setdefault(plugin, folder)
  return found


def codex():
  """The plugins that are on in Codex. Those that it brings itself work with its own runtime alone. Its settings are TOML, which Python 3.9 cannot read, so the two lines that count are sought."""
  try:
    with open(os.path.expanduser('~/.codex/config.toml')) as file:
      text = file.read()
  except (OSError, ValueError):
    return
  for name, shop in re.findall(r'(?m)^\[plugins\."([^"@]+)@([^"]+)"\] *\n(?:(?!\[).*\n)*?enabled *= *true', text):
    places = glob.glob(os.path.expanduser('~/.codex/plugins/cache/%s/%s/*/' % (shop, name)))
    if places and shop not in ('openai-bundled', 'openai-primary-runtime'):
      yield name, max(places, key=os.path.getmtime).rstrip('/')


def git(*words):
  done = subprocess.run(['git', *words], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
  return done.stdout.decode(errors='replace').strip() if done.returncode == 0 else ''


def here():
  """The repository of this folder and its branch, by the address of origin with no user and no token in it."""
  found = re.match(r'(?:\w+://)?(?:[^@/]*@)?([\w.-]+)(?::\d+)?[:/]+(.+?)(?:\.git)?/?$', git('remote', 'get-url', 'origin'))
  branch = git('symbolic-ref', '--short', '-q', 'HEAD')
  return 'https://%s/%s' % found.groups() + ('/tree/' + branch if branch else '') if found else ''


def session():
  """The folder of this session, where the kits stand that were made for it alone."""
  found = re.search(r'/sessions/([^/]+)/[^/]+/tmp/?$', os.environ.get('TMPDIR', ''))
  return '$FURB_HOME/sessions/' + found[1] if found else ''


print(json.dumps({'plugins': plugins(), 'here': here(), 'session': session()}))
