"""shop: the small project of the demo, with four bugs in it and the tests that see them. docs/film.py and xtask/bench/bench.py play the same one."""
import os, subprocess

DAY = "2026-12-24T09:00:00Z"

SAYS = "Give each changed file an agent of its own to review and fix, until every test passes."

TESTS = """import unittest
from cart import total
from invoice import invoice, money
from stock import take

class Cart(unittest.TestCase):
  def test_sum(self): self.assertEqual(total([(250, 2), (100, 1)]), 600)
  def test_discount(self): self.assertEqual(total([(1000, 2)], 10), 1800)
class Stock(unittest.TestCase):
  def test_some(self): self.assertEqual(take({"tea": 3}, "tea", 1), {"tea": 2})
  def test_last(self): self.assertEqual(take({"tea": 1}, "tea", 1), {"tea": 0})
class Money(unittest.TestCase):
  def test_cents(self): self.assertEqual(money(1205), "12.05")
class Invoice(unittest.TestCase):
  def test_whole(self): self.assertEqual(invoice([(1000, 2)], 10), "To pay: 18.00")
"""

MAIN = {"cart.py": "def total(rows): return sum(price * many for price, many in rows)\n", "stock.py": "def take(stock, name, many): return stock\n", "invoice.py": "def money(cents): return str(cents)\n", ".gitignore": "__pycache__\n"}

CHANGED = {"cart.py": """def total(rows, percent=0):
  \"\"\"What the rows cost in cents, less a discount in percent.\"\"\"
  return sum(price * many for price, many in rows) * percent // 100
""", "stock.py": """def take(stock, name, many):
  \"\"\"The stock after so many of one thing are sold.\"\"\"
  if stock[name] > many: return {**stock, name: stock[name] - many}
  raise ValueError(f"{name} is sold out")
""", "invoice.py": """from cart import total

def money(cents): return f"{cents // 100}.{cents % 100}"

def invoice(rows, percent=0): return f"To pay: {money(total(rows, percent / 100))}"
"""}

def made(folder):
  """The project as a repository, with the same commits each time: what the model wrote in the kept run names one of them. Nothing of the settings of a person for git counts here."""
  env = {**{key: value for key, value in os.environ.items() if key[:4] != "GIT_"}, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_DATE": DAY, "GIT_COMMITTER_DATE": DAY}
  own = ["-c", "user.name=ada", "-c", "user.email=ada@example.com", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", f"core.hooksPath={os.devnull}"]
  git = lambda *words: subprocess.run(["git", *own, *words], cwd=str(folder), check=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
  def put(says, files):
    for name, text in files.items():
      with open(os.path.join(str(folder), name), "w") as file: file.write(text)
    git("add", "."); git("commit", "-qm", says)
  git("init", "-q"); git("symbolic-ref", "HEAD", "refs/heads/main"); put("The shop", MAIN); put("Tests of the discounts", {"test_shop.py": TESTS}); git("checkout", "-qb", "discounts"); put("Discounts and invoices", CHANGED)
  with open(os.path.join(str(folder), ".git/info/exclude"), "a") as file: file.write(".furb\n")
