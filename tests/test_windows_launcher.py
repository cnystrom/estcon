# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Windows run.bat finds the game from the top level and packaging/windows."""
import os
import re
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class WindowsLauncherTest(unittest.TestCase):
    def test_launcher_finds_game_root(self):
        with open(os.path.join(ROOT, "packaging", "windows", "run.bat"),
                  encoding="ascii") as f:
            lines = f.read().splitlines()
        launch = next(i for i, line in enumerate(lines) if "-m estcon" in line and not line.startswith("rem "))
        directory = [line for line in lines[:launch] if "cd /d" in line]
        self.assertTrue(directory)

        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "outer", "other", "estcon game")
            nested = os.path.join(root, "packaging", "windows")
            os.makedirs(os.path.join(root, "estcon"))
            os.makedirs(nested)
            with open(os.path.join(root, "estcon", "__init__.py"), "w"):
                pass

            def local(base, path):
                return os.path.normpath(os.path.join(base, *path.split("\\")))

            def run(folder):
                cwd = tmp
                for line in directory:
                    rest = line
                    ok = True
                    while rest.startswith("if "):
                        cond = re.match(r'if (not )?exist "([^"]+)" ', rest)
                        self.assertIsNotNone(cond, line)
                        found = os.path.exists(local(cwd, cond.group(2)))
                        ok = ok and (not found if cond.group(1) else found)
                        rest = rest[cond.end():]
                    cmd = re.fullmatch(r'cd /d "%~dp0(.*)"', rest)
                    self.assertIsNotNone(cmd, line)
                    if ok:
                        cwd = local(folder, cmd.group(1))
                return cwd

            outer = os.path.join(tmp, "estcon")
            for extra in (False, True):
                if extra:
                    # The top-level launcher must stay put even if a folder
                    # two levels above also contains an estcon package.
                    os.makedirs(outer)
                    with open(os.path.join(outer, "__init__.py"), "w"):
                        pass
                for folder in (root, nested):
                    with self.subTest(folder=folder, outer=extra):
                        self.assertEqual(run(folder), root)

            lonely = os.path.join(tmp, "lonely")
            os.makedirs(lonely)
            self.assertEqual(run(lonely), lonely)
