"""SPEC.md + CLI alt komutları, biçimlendirici ve .zdlib paket sistemi testleri."""

import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl import packages, toml_lite
from zdl.checker import check_source
from zdl.errors import ZdlRuntimeError, ZdlSyntaxError
from zdl.formatter import format_source


def _cli(*args, cwd=ROOT):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "main.py")] + list(args),
        capture_output=True, text=True, env=env, cwd=cwd,
    )


class CheckerTests(unittest.TestCase):
    def test_valid_program(self):
        self.assertEqual(check_source("let x = 1\nfor i in 0..3:\n    print(x + i)\n"), [])

    def test_undefined_name_with_hint(self):
        errors = check_source('print(prit("hi"))')
        self.assertEqual(len(errors), 1)
        self.assertIn("'prit' is not defined", str(errors[0]))
        self.assertIn("did you mean 'print'?", str(errors[0]))

    def test_syntax_error_includes_source_line(self):
        errors = check_source("if true\n    print(1)\n")
        self.assertEqual(len(errors), 1)
        self.assertIn("1 | if true", str(errors[0]))

    def test_scopes(self):
        for source, name in (
            ("fn f():\n    let y = 1\nprint(y)", "y"),
            ("if true:\n    let y = 1\nprint(y)", "y"),
            ("for i in 0..2:\n    print(i)\nprint(i)", "i"),
            ("let a = [x for x in 0..3]\nprint(x)", "x"),
            ("class A:\n    let k = 1\n    fn f(self):\n        return k", "k"),
            ("fn f():\n    return self", "self"),
            ("x = 5", "x"), ("a, b = 1, 2", "a"),
            ("with open('a') as f:\n    print(f)\nprint(f)", "f"),
            ("@yok\nfn f():\n    return 1", "yok"),
            ("class A(Yok):\n    let k = 1", "Yok"),
            ("fn f(a=yok):\n    pass", "yok"), ("try:\n    pass\ncatch Yok:\n    pass", "Yok"),
            ("match 1:\n    case Yok(): pass", "Yok"), ("if true: let z = 1\nprint(z)", "z"),
            ('let s = """a\n{yok:.2f}"""', "yok"),
        ):
            with self.subTest(source=source):
                errors = check_source(source)
                self.assertTrue(errors)
                self.assertIn(f"'{name}' is not defined", str(errors[0]))
        self.assertEqual(check_source(
            "fn f(a, *r):\n    return g(a, *r)\nfn g(*x):\n    return x\n"
            "class A:\n    class fn m(v):\n        return cls(v)\n"
            "    property p:\n        get:\n            return self\n"
            "        set(v):\n            self.q = v\n"
            "match [1, 2]:\n    case [b, *t] if b > 0:\n        print(b, t)\n"
            "try:\n    f(1)\ncatch ValueError as e:\n    print(e)\n"
            "print([x + y for x in 0..2 for y in 0..x if y], {k: v for k, v in [(1, 2)]})\n"
        ), [])

    def test_deep_code_is_reported(self):
        self.assertIn("nested too deeply", str(check_source("let x = " + "1 + " * 3000 + "1")[0]))

    def test_builtins_and_forward_functions_allowed(self):
        src = "f()\nfn f():\n    return math.sqrt(16)\n"
        self.assertEqual(check_source(src), [])


class FormatterTests(unittest.TestCase):
    def test_normalizes_tabs_spaces_and_blank_lines(self):
        src = "if true:\n\tlet x = 1   \n\tprint(x)\n\n\n\nprint('done')\n"
        out, changed = format_source(src)
        self.assertTrue(changed)
        self.assertEqual(
            out,
            "if true:\n    let x = 1\n    print(x)\n\n\nprint('done')\n",
        )
        _, changed_again = format_source(out)
        self.assertFalse(changed_again)

    def test_comments_are_kept_and_follow_their_block(self):
        src = (
            "# header\n\n\n\nif true:\n  # first\n  print(1)  # tail\n"
            "  if true:\n    print(2)\n    # inner end\n  # outer end\n"
            "# top\nlet x = [\n  # item\n  1,\n]\n"
            "let y = x\n    # step\n    |> len\nprint(y)\n# eof"
        )
        out, _ = format_source(src)
        self.assertEqual(
            out,
            "# header\n\n\nif true:\n    # first\n    print(1)  # tail\n"
            "    if true:\n        print(2)\n        # inner end\n    # outer end\n"
            "# top\nlet x = [\n  # item\n  1,\n]\n"
            "let y = x\n    # step\n    |> len\nprint(y)\n# eof\n",
        )
        self.assertEqual(format_source(out), (out, False))

    def test_brackets_in_strings_and_comments_are_not_counted(self):
        out, _ = format_source(
            "if true:\n  print('(')  # [\n  print(']')\n  let x = [\n   1,\n  ]\n  print(x)\n"
        )
        self.assertEqual(
            out,
            "if true:\n    print('(')  # [\n    print(']')\n    let x = [\n   1,\n  ]\n    print(x)\n",
        )
        self.assertEqual(format_source(out), (out, False))

    def test_multiline_strings_are_untouched(self):
        src = ('if true:\n  let s = """a  \n\n\n\n\t  (x  \n # y\n """  \n  print(s)  \n'
               "let t = '''  \n'''\n")
        out, _ = format_source(src)
        self.assertEqual(out, 'if true:\n    let s = """a  \n\n\n\n\t  (x  \n # y\n """  \n'
                              "    print(s)\nlet t = '''  \n'''\n")
        self.assertEqual(format_source(out), (out, False))

    def test_inline_blocks_are_kept(self):
        out, _ = format_source("if true:\n  if 1 < 2: print(1)\n  else: print(2)\nprint(3)\n")
        self.assertEqual(out, "if true:\n    if 1 < 2: print(1)\n    else: print(2)\nprint(3)\n")

    def test_invalid_source_rejected(self):
        with self.assertRaises(ZdlSyntaxError):
            format_source("if true\n    print(1)\n")


class CliCommandTests(unittest.TestCase):
    def test_help_and_version(self):
        out = _cli("--help")
        self.assertEqual(out.returncode, 0)
        for cmd in ("run", "check", "test", "fmt", "pack", "add", "install"):
            self.assertIn(cmd, out.stdout)
        self.assertIn("0.6.0", _cli("--version").stdout)

    def test_run_command_and_shortcut(self):
        demo = os.path.join("..", "examples", "demo.zd") if False else os.path.join(ROOT, "examples", "demo.zd")
        for args in (("run", demo), (demo,)):
            res = _cli(*args)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "0\n1\n2\n3\n4\n")

    def test_check_command(self):
        res = _cli("check", os.path.join(ROOT, "examples", "phase20.zd"))
        self.assertEqual(res.returncode, 0)
        self.assertIn("OK", res.stdout)
        with tempfile.TemporaryDirectory() as base:
            bad = os.path.join(base, "bad.zd")
            with open(bad, "w") as f:
                f.write('print(prit("hi"))\n')
            res = _cli("check", bad)
            self.assertEqual(res.returncode, 1)
            self.assertIn("did you mean 'print'?", res.stderr)

    def test_check_reports_every_file(self):
        with tempfile.TemporaryDirectory() as base:
            paths = [os.path.join(base, n) for n in ("ok.zd", "bad1.zd", "bad2.zd")]
            for path, text in zip(paths, ("let a = 1\n", "print(yok)\n", "let = 1\n")):
                with open(path, "w") as f:
                    f.write(text)
            res = _cli("check", *paths)
        self.assertEqual(res.returncode, 1)
        self.assertIn("ok.zd: OK", res.stdout)
        self.assertIn("bad1.zd", res.stderr)
        self.assertIn("bad2.zd", res.stderr)

    def test_test_command_exit_codes(self):
        with tempfile.TemporaryDirectory() as base:
            os.mkdir(os.path.join(base, "tests"))
            path = os.path.join(base, "tests", "a.zd")
            for text, code in (("sys.exit(0)\n", 0), ("sys.exit(2)\n", 1),
                               ("assert false\n", 1), ("assert true\n", 0)):
                with self.subTest(text=text):
                    with open(path, "w") as f:
                        f.write(text)
                    self.assertEqual(_cli("test", base).returncode, code)

    def test_installed_package_found_from_subfolder(self):
        with tempfile.TemporaryDirectory() as base:
            src = os.path.join(base, ".zdl", "lib", "ok", "src")
            sub = os.path.join(base, "a", "b")
            os.makedirs(src)
            os.makedirs(sub)
            with open(os.path.join(src, "ok.zd"), "w") as f:
                f.write("let x = 5\n")
            with open(os.path.join(sub, "main.zd"), "w") as f:
                f.write("import ok\nprint(ok.x)\n")
            res = _cli("main.zd", cwd=sub)
            self.assertEqual(res.stdout, "5\n", res.stderr)

    def test_fmt_command(self):
        with tempfile.TemporaryDirectory() as base:
            path = os.path.join(base, "messy.zd")
            with open(path, "w") as f:
                f.write("if true:\n\tlet x = 1  \n\tprint(x)\n")
            res = _cli("fmt", "--check", path)
            self.assertEqual(res.returncode, 1)
            self.assertIn("needs formatting", res.stdout)
            res = _cli("fmt", path)
            self.assertEqual(res.returncode, 0)
            with open(path) as f:
                self.assertEqual(f.read(), "if true:\n    let x = 1\n    print(x)\n")
            self.assertEqual(_cli("fmt", "--check", path).returncode, 0)

    def test_test_command(self):
        # Yinelemeli unittest çalıştırmamak için izole bir .zd test dizini kullan
        with tempfile.TemporaryDirectory() as base:
            tests_dir = os.path.join(base, "tests")
            os.makedirs(tests_dir)
            with open(os.path.join(tests_dir, "smoke.zd"), "w") as f:
                f.write("assert 1 + 1 == 2\n")
            res = _cli("test", base)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("Ran 1 test(s), 0 failure(s)", res.stdout)


class TomlLiteTests(unittest.TestCase):
    def test_roundtrip(self):
        data = {
            "package": {"name": "json-tools", "version": "1.2.0", "zdl": ">=0.2.0"},
            "dependencies": {"other": "0.1.0"},
        }
        text = toml_lite.dumps(data)
        self.assertEqual(toml_lite._parse_text(text), data)


class PackageSystemTests(unittest.TestCase):
    def _make_lib(self, base, name="json_tools", version="1.2.0"):
        lib_dir = os.path.join(base, "mylib")
        os.makedirs(os.path.join(lib_dir, "src"))
        with open(os.path.join(lib_dir, "zdl.toml"), "w") as f:
            f.write(toml_lite.dumps({
                "package": {"name": name, "version": version, "zdl": ">=0.2.0"}
            }))
        with open(os.path.join(lib_dir, "src", f"{name}.zd"), "w") as f:
            f.write(f"let VERSION = '{version}'\nfn greet():\n    return 'hi'\n")
        with open(os.path.join(lib_dir, "README.md"), "w") as f:
            f.write("# test lib\n")
        with open(os.path.join(lib_dir, "LICENSE"), "w") as f:
            f.write("MIT\n")
        return lib_dir

    def test_pack_and_install_without_execution(self):
        with tempfile.TemporaryDirectory() as base:
            project = os.path.join(base, "project")
            os.makedirs(project)
            lib_dir = self._make_lib(base)
            with open(os.path.join(project, packages.MANIFEST), "w") as f:
                f.write(toml_lite.dumps({
                    "project": {"name": "app", "version": "0.1.0", "zdl": ">=0.2.0"},
                }))

            old_cwd = os.getcwd()
            try:
                os.chdir(lib_dir)
                buf = io.StringIO()
                with redirect_stdout(buf):
                    packages.cmd_pack([])
                archive = os.path.join(lib_dir, "json_tools-1.2.0.zdlib")
                self.assertTrue(os.path.isfile(archive))
                with open(archive, "rb") as f:
                    data = f.read()
                digest = hashlib.sha256(data).hexdigest()
                self.assertIn(digest, buf.getvalue())
                with open(archive + ".sha256", encoding="utf-8") as f:
                    self.assertEqual(f.read(), f"{digest}  json_tools-1.2.0.zdlib\n")
                with zipfile.ZipFile(archive) as zf:
                    self.assertIn(b"src/json_tools.zd", zf.read("SHA256SUMS"))

                os.chdir(project)
                packages._install_archive(project, "json_tools", "1.2.0",
                                          "github:u/json-tools", data)
                installed = os.path.join(project, ".zdl", "lib", "json_tools", "src", "json_tools.zd")
                self.assertTrue(os.path.isfile(installed))
                lock = packages._read_lock(project)
                self.assertEqual(lock["packages"]["json_tools"]["sha256"], digest)
                # import arama yolu kurulu paketi bulur
                from zdl.cli import _search_paths
                self.assertIn(os.path.join(project, ".zdl", "lib", "json_tools", "src"),
                              _search_paths(os.path.join(project, "main.zd")))
                # kurulum kod çalıştırmadı: yan etki dosyası yok
                self.assertFalse(os.path.exists(os.path.join(project, "executed.txt")))

                packages._update_project_dep(project, "json_tools", "1.2.0",
                                             "github:u/json-tools")
                buf = io.StringIO()
                with redirect_stdout(buf):
                    packages.cmd_list([])
                self.assertIn("json_tools@1.2.0", buf.getvalue())
                packages.cmd_remove(["json_tools"])
                self.assertFalse(os.path.isdir(os.path.join(project, ".zdl", "lib", "json_tools")))
            finally:
                os.chdir(old_cwd)

    def test_checksum_mismatch_and_unsafe_zip(self):
        with tempfile.TemporaryDirectory() as base:
            lib_dir = self._make_lib(base)
            archive = os.path.join(lib_dir, "json_tools-1.2.0.zdlib")
            with open(archive, "wb") as f:
                with zipfile.ZipFile(f, "w") as zf:
                    zf.writestr("zdl.toml", '[[package]]\nname = "json_tools"\n')
                    zf.writestr("../escape.zd", "print('bad')")
            with open(archive, "rb") as f:
                data = f.read()
            with self.assertRaises(ZdlRuntimeError):
                packages._install_archive(base, "json_tools", "1.2.0",
                                          "github:u/json-tools", data,
                                          expected_sha="0" * 64)
            with self.assertRaises(ZdlRuntimeError):
                packages._extract_zdlib(data, os.path.join(base, "out"))

    def test_pack_sha256sums_detect_tampering(self):
        with tempfile.TemporaryDirectory() as base:
            lib_dir = self._make_lib(base)
            old_cwd = os.getcwd()
            try:
                os.chdir(lib_dir)
                with redirect_stdout(io.StringIO()):
                    packages.cmd_pack([])
            finally:
                os.chdir(old_cwd)
            archive = os.path.join(lib_dir, "json_tools-1.2.0.zdlib")
            buf = io.BytesIO()
            with zipfile.ZipFile(archive) as src, zipfile.ZipFile(buf, "w") as dst:
                for info in src.infolist():
                    data = src.read(info.filename)
                    if info.filename == "src/json_tools.zd":
                        data = b"let VERSION = '9.9.9'\n"
                    dst.writestr(info.filename, data)
            with self.assertRaisesRegex(ZdlRuntimeError, "checksum mismatch"):
                packages._extract_zdlib(buf.getvalue(), os.path.join(base, "out"))

    def test_download_verifies_sha256_sidecar(self):
        def urlopen(req, timeout):
            url = req.full_url
            if url.endswith("/tags/1.0.0"):
                return io.BytesIO(b'{"assets": ['
                                  b'{"name": "lib-1.0.0.zdlib", "browser_download_url": "https://x/lib"},'
                                  b'{"name": "lib-1.0.0.zdlib.sha256", "browser_download_url": "https://x/sum"}]}')
            if url == "https://x/lib":
                return io.BytesIO(b"data")
            if url == "https://x/sum":
                return io.BytesIO(b"0" * 64 + b"  lib-1.0.0.zdlib\n")
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

        with mock.patch("urllib.request.urlopen", urlopen):
            with self.assertRaisesRegex(ZdlRuntimeError, "checksum mismatch"):
                packages._download_github_zdlib("u", "r", "1.0.0")

    def _archive(self, name="lib", version="1.0.0", zdl=">=0.2.0", dirs=()):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("zdl.toml", toml_lite.dumps(
                {"package": {"name": name, "version": version, "zdl": zdl}}))
            for d in dirs:
                zf.writestr(d, "")
            zf.writestr("src/lib.zd", "let x = 1\n")
        return buf.getvalue()

    def _in_project(self, manifest):
        """Geçici projeye geçer; test sonunda eski klasöre döner."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self._write(packages.MANIFEST, manifest)

    def _write(self, path, text):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def _read(self, path):
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()

    def _run(self, cmd, *args, archive=None):
        with mock.patch.object(packages, "_download_github_zdlib",
                               return_value=(archive, "x.zdlib")), \
                redirect_stdout(io.StringIO()):
            cmd(list(args))

    def test_package_name_cannot_escape_lib_dir(self):
        self._in_project("[project]\nname = 'app'\n")
        os.makedirs(os.path.join(".zdl", "lib"))
        os.mkdir("mycode")
        self._write("mycode/keep.txt", "x")
        for bad in ("../../mycode", "..", ".", "", "a/b", "a\\b", "/abs", "ok\n"):
            with self.subTest(name=bad):
                with self.assertRaises(ZdlRuntimeError):
                    self._run(packages.cmd_remove, bad)
                with self.assertRaises(ZdlRuntimeError):
                    packages._install_archive(os.getcwd(), bad, "1.0.0", "s", b"")
        with self.assertRaises(ZdlRuntimeError):
            self._run(packages.cmd_add, "github:u/r@1.0.0",
                      archive=self._archive("../../mycode"))
        self.assertTrue(os.path.isfile("mycode/keep.txt"))
        self.assertEqual(self._read("zdl.toml"), "[project]\nname = 'app'\n")

    def test_pack_skips_hidden_files(self):
        with tempfile.TemporaryDirectory() as base:
            lib_dir = self._make_lib(base)
            os.mkdir(os.path.join(lib_dir, ".secret"))
            for rel in (".env", ".secret/key", "src/.token"):
                self._write(os.path.join(lib_dir, rel), "x")
            self._run(packages.cmd_pack, lib_dir)
            with zipfile.ZipFile(os.path.join(lib_dir, "json_tools-1.2.0.zdlib")) as zf:
                self.assertEqual(zf.namelist(),
                                 ["LICENSE", "README.md", "src/json_tools.zd", "zdl.toml",
                                  "SHA256SUMS"])

    def test_install_upgrade_and_same_version_checksum(self):
        manifest = '[dependencies]\nlib = "%s"\n[sources]\nlib = "github:u/r"\n'
        self._in_project(manifest % "1.0.0")
        self._run(packages.cmd_install, archive=self._archive())
        self._write("zdl.toml", manifest % "1.1.0")
        self._run(packages.cmd_install, archive=self._archive(version="1.1.0"))
        self.assertEqual(packages._read_lock(".")["packages"]["lib"]["version"], "1.1.0")
        self.assertEqual(os.listdir(os.path.join(".zdl", "lib")), ["lib"])
        # Aynı sürümün içeriği değişmişse hâlâ reddedilir
        shutil.rmtree(".zdl")
        with self.assertRaisesRegex(ZdlRuntimeError, "checksum mismatch"):
            self._run(packages.cmd_install, archive=self._archive(version="1.1.0") + b"x")

    def test_add_and_remove_preserve_manifest(self):
        original = ('# yorum\r\n[project]\r\nauthors = ["a", "b"]\r\n\r\n'
                    '[dependencies]  # bağımlılıklar\r\nother = "2.0.0"\r\n\r\n'
                    '[sources]\r\nother = "github:u/o"\r\n')
        self._in_project(original)
        self._run(packages.cmd_add, "github:u/r@1.0.0", archive=self._archive())
        self.assertEqual(self._read("zdl.toml"), original
                         .replace('"2.0.0"\r\n', '"2.0.0"\r\nlib = "1.0.0"\r\n')
                         .replace('u/o"\r\n', 'u/o"\r\nlib = "github:u/r"\r\n'))
        self._run(packages.cmd_remove, "lib")
        self.assertEqual(self._read("zdl.toml"), original)

    def test_set_key_edge_cases(self):
        set_key = toml_lite.set_key
        self.assertEqual(set_key("", "d", "a", "1"), '[d]\na = "1"\n')
        self.assertEqual(set_key("[d]", "d", "a", "1"), '[d]\na = "1"\n')
        self.assertEqual(set_key('[d]\n"a" = "1" # sabit\n', "d", "a", "2"),
                         '[d]\n"a" = "2" # sabit\n')
        other = '[x]\na = "1"\n[d]\nab = "1"\n'
        self.assertEqual(set_key(other, "d", "a", None), other)

    def test_unsupported_manifest_is_left_untouched(self):
        original = 'dependencies = { other = "1.0.0" }\n'
        self._in_project(original)
        with self.assertRaisesRegex(ZdlRuntimeError, "by hand"):
            packages._update_project_dep(".", "lib", "1.0.0")
        self.assertEqual(self._read("zdl.toml"), original)

    def test_zdl_version_requirement(self):
        self._in_project("")
        for spec, message in ((">=99.0.0", "requires ZDL"), ("yeni", "unsupported ZDL")):
            with self.assertRaisesRegex(ZdlRuntimeError, message):
                packages._install_archive(".", "lib", "1.0.0", "s", self._archive(zdl=spec))
            self.assertFalse(os.path.exists(".zdl"))

    def test_zip_directory_entries(self):
        self._in_project("")
        with redirect_stdout(io.StringIO()):
            packages._install_archive(".", "lib", "1.0.0", "s", self._archive(dirs=["src/"]))
        self.assertTrue(os.path.isfile(".zdl/lib/lib/src/lib.zd"))
        with self.assertRaisesRegex(ZdlRuntimeError, "unsafe path"):
            packages._install_archive(".", "lib", "1.0.0", "s", self._archive(dirs=["../x/"]))

    def test_download_falls_back_to_v_tag(self):
        def urlopen(req, timeout):
            url = req.full_url
            if url.endswith("/tags/v1.0.0"):
                return io.BytesIO(b'{"assets": [{"name": "lib-1.0.0.zdlib",'
                                  b' "browser_download_url": "https://x/lib"}]}')
            if url == "https://x/lib":
                return io.BytesIO(b"data")
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

        with mock.patch("urllib.request.urlopen", urlopen):
            self.assertEqual(packages._download_github_zdlib("u", "r", "1.0.0"),
                             (b"data", "lib-1.0.0.zdlib"))
            with self.assertRaisesRegex(ZdlRuntimeError, "no .zdlib asset"):
                packages._download_github_zdlib("u", "r", "2.0.0")

    def test_fallback_toml_comments(self):
        self.assertEqual(
            toml_lite._parse_text("a = \"x#y\" # not\nb = 'p#q'\n# yorum\nc = 1 # n\n"),
            {"a": "x#y", "b": "p#q", "c": 1})

    def test_github_ref_validation(self):
        self.assertEqual(packages._parse_github_ref("github:user/repo@1.2.0"),
                         ("user", "repo", "1.2.0"))
        for bad in ("github:user/repo@main", "github:user/repo@HEAD",
                    "not-a-ref", "github:user/repo@1.2"):
            with self.assertRaises(ZdlRuntimeError):
                packages._parse_github_ref(bad)


if __name__ == "__main__":
    unittest.main()
