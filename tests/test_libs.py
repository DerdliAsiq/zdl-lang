"""`import` ile alınan kütüphaneler: davranış, hata çevirisi ve belge eksiksizliği."""

import json
import os
import re
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import StringIO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from zdl import libs
from zdl.checker import check_source
from zdl.errors import ZdlRuntimeError, ZdlSyntaxError
from zdl.evaluator import Evaluator, ModuleLoader
from zdl.formatter import format_source
from zdl.lexer import Lexer
from zdl.parser import Parser
from zdl.runtime import Module, literal


def value(source, **kwargs):
    """Kullanılan kütüphaneleri import edip son ifadenin ZDL yazımını döner."""
    used = [name for name in libs.LIBRARIES if re.search(rf"\b{name}\.", source)]
    source = "".join(f"import {name}\n" for name in used) + source
    program = Parser(Lexer(source).tokenize()).parse_program()
    return literal(Evaluator(source=source, interactive=True, **kwargs).run(program))


class LibraryTestCase(unittest.TestCase):
    def check(self, cases):
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(value(source), expected)

    def fails(self, cases):
        """{kaynak: `catch` türü}; None: yakalanmayan programlama hatası."""
        for source, kind in cases.items():
            with self.subTest(source=source):
                with self.assertRaises(ZdlRuntimeError) as caught:
                    value(source)
                self.assertEqual(caught.exception.type_name, kind)


class LanguageTests(LibraryTestCase):
    def test_raw_strings(self):
        self.check({
            r'r"\d{2}\n"': r"'\\d{2}\\n'", "r'a}'": "'a}'", 'r""': "''",
            'r"""a{x}\n\\t"""': r"'a{x}\n\\t'", "let r = 3\nr": "3",
            '"{r\'\\d\'}!"': r"'\\d!'",
        })
        source = 'match r"\\d":\n    case r"\\d":\n        print(r"""\n  \\{ """)\n'
        self.assertEqual(format_source(source), (source, False))

    def test_keyword_after_dot(self):
        self.check({'regex.match("a", "ab").text': "'a'"})
        with self.assertRaises(ZdlSyntaxError):
            value('math."sqrt"')

    def test_format_of_library_numbers(self):
        self.check({"let d = decimals.Decimal('1234.5')\n\"{d:,.2f}\"": "'1,234.50'",
                    '"{true:>5}"': "' true'"})


class ImportTests(LibraryTestCase):
    def test_every_library_loads_and_is_documented(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            text = f.read()
        section = text[text.index("### İçe Aktarılan Kütüphaneler"):text.index("### Dosya Nesnesi")]
        for name in libs.LIBRARIES:
            with self.subTest(library=name):
                module = libs.load(name)
                self.assertIsInstance(module, Module)
                row = next(line for line in section.split("\n") if line.startswith(f"| `{name}` |"))
                words = set(re.findall(r"\w+", row))
                self.assertEqual(set(module.__dict__) - words, set())

    def test_needs_import(self):
        for errors in (check_source("print(regex)"),):
            self.assertIn("add 'import regex'", str(errors[0]))
        with self.assertRaisesRegex(ZdlRuntimeError, "add 'import regex'"):
            Evaluator(source="regex").run(Parser(Lexer("regex\n").tokenize()).parse_program())
        self.assertEqual(check_source("import regex\nregex.find('a', 'a')"), [])
        self.check({"import regex as r\nfrom letters import digits as d\n[r.test('a', 'a'), d]":
                    "[true, '0123456789']"})
        self.fails({"import regex.find": None, "from regex import yok": None, "regex.yok": None})

    def test_user_file_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "colors.zd"), "w", encoding="utf-8") as f:
                f.write("let red = 'benim'\n")
            self.assertEqual(
                value("colors.red", module_loader=ModuleLoader([folder])), "'benim'")


class TextTests(LibraryTestCase):
    def test_regex(self):
        self.check({
            r'regex.find(r"\d+", "ab 12").start': "3", 'regex.find("x", "a")': "none",
            r'regex.full(r"\d", "12")': "none", 'regex.test("A", "a", ignore_case=true)': "true",
            'regex.test("^b", "a\\nb")': "false", 'regex.test("^b", "a\\nb", multiline=true)': "true",
            'regex.test("a.b", "a\\nb")': "false", 'regex.test("a.b", "a\\nb", dot_all=true)': "true",
            r'regex.find_all(r"(\w)(\d)", "a1 b2")[1].groups': "['b', '2']",
            r'regex.replace(r"\d", fn(m): int(m.text) * 2, "1 2")': "'2 4'",
            r'regex.split(r",\s*", "a, b")': "['a', 'b']",
        })
        self.fails({'regex.find("(", "a")': "ValueError", 'regex.find("a", 5)': "TypeError",
                    'regex.find("a")': None, 'regex.find("a", "b", x=1)': None})

    def test_other_text(self):
        self.check({
            "paragraph.shorten('bir iki üç dört', 10)": "'bir ...'",
            "compare.lines('a\\nb', 'a\\nc')": "['  a', '- b', '+ c']",
            "compare.ratio('a', 'a')": "1.0", "unicode.char(unicode.name('ş'))": "'ş'",
        })
        self.fails({"paragraph.fill(5)": "TypeError", "unicode.char('YOK')": "ValueError"})


class TimeTests(LibraryTestCase):
    def test_dates(self):
        self.check({
            "let d = dates.Date(2024, 2, 28)\n[d + dates.Duration(days=2), d.weekday, "
            "d.replace(year=2023), d == dates.Date(2024, 2, 28), isinstance(d, dates.Date)]":
                "[2024-03-01, 3, 2023-02-28, true, true]",
            "(dates.Date(2026, 1, 2) - dates.Date(2026, 1, 1)).days": "1",
            "dates.parse('2026-01-02T03:04:05Z').to_zone('UTC').hour": "3",
            "dates.parse('02.01.2026', '%d.%m.%Y').date()": "2026-01-02",
            "dates.DateTime(2026, 1, 1, 5).replace(hour=0).iso()": "'2026-01-01T00:00:00'",
            "dates.Duration(hours=5) / 2": "2:30:00", "calendar.weekday(2026, 12, 26)": "6",
        })
        self.fails({
            "dates.Date(2026, 13, 1)": "ValueError", "dates.Date(2026, 1, 1) + 1": "TypeError",
            "dates.Date(2026, 1, 1) < 3": "TypeError", "dates.Date(1)": None,
            "dates.Date(2026, 1, 1).yok()": None, "dates.Date(2026, 1, 1).__class__": None,
            "timezones.now('Yok/Yer')": "ValueError",
        })

    def test_time_zones(self):
        if value("timezones.exists('Asia/Baku')") != "true":
            self.skipTest("bu bilgisayarda saat dilimi verisi yok")
        self.check({"timezones.convert(dates.parse('2026-01-01T00:00:00Z'), 'Asia/Baku').hour": "4",
                    "timezones.offset('Asia/Baku')": "4.0"})


class DataTests(LibraryTestCase):
    def test_containers(self):
        self.check({
            "let c = containers.Counter('aab')\nc.add('b', 5)\n[c, c['x'], c.total()]":
                "[Counter({'a': 2, 'b': 6}), 0, 8]",
            "let d = containers.DefaultDict(list)\nd['a'].append(1)\n[d.items(), 'b' in d]":
                "[[['a', [1]]], false]",
            "let q = containers.Queue([1, 2, 3], size=3)\nq.add(4)\n[q.take(), q.take_last(), q]":
                "[2, 4, Queue([3])]",
            "let p = priority.PriorityQueue()\np.add('b', 2)\np.add('a', 1)\np.add('c', 2)\n"
            "[p.take(), p.take(), p.peek(), len(p)]": "['a', 'b', 'c', 1]",
            "[binsearch.find([1, 3], 3), binsearch.find([1, 3], 2)]": "[1, -1]",
        })
        self.fails({"containers.Queue().take()": "IndexError",
                    "priority.PriorityQueue().take()": "IndexError",
                    "containers.DefaultDict(5)": "TypeError"})

    def test_sequences_and_functions(self):
        self.check({
            "sequences.product([1, 2], ['a'])": "[[1, 'a'], [2, 'a']]",
            "sequences.group_by([1, 1, 2])": "[[1, [1, 1]], [2, [2]]]",
            "sequences.zip_longest([1], [2, 3], fill=0)": "[[1, 2], [0, 3]]",
            "sequences.pairs([1, 2, 3])": "[[1, 2], [2, 3]]",
            "functions.partial(fn(a, b): a - b, 10)(3)": "7",
            "functions.compose(fn(x): x + 1, str)(4)": "'5'",
            "map(operators.item('a'), [{'a': 5}])": "[5]", "operators.method('upper')('a')": "'A'",
        })
        self.fails({"sequences.chunks([1], 0)": "ValueError",
                    "operators.attribute('__class__')('a')": None,
                    "operators.method('encode')('a')": None,
                    "functions.compose(fn(x): yok)(1)": None})


class FileTests(LibraryTestCase):
    def test_files_and_archives(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(value(f"""
let kok = paths.Path({folder!r}, "k")
(kok / "alt").make_dir()
(kok / "a.txt").write("ş")
(kok / "alt" / "b.txt").write("b")
ziparchive.create(kok / "x.zip", kok)
tararchive.create(kok / "x.tar.gz", [kok / "a.txt", kok / "alt"])
let zip_adlari = ziparchive.names(kok / "x.zip")
let okunan = [ziparchive.read(kok / "x.zip", "k/a.txt"), tararchive.read(kok / "x.tar.gz", "alt/b.txt")]
tararchive.extract(kok / "x.tar.gz", kok / "t")
gzip.pack(kok / "a.txt", kok / "a.gz")
folders.copy(kok / "alt", kok / "alt2")
folders.delete_all(kok / "alt")
[zip_adlari, okunan, gzip.read(kok / "a.gz"), len(finder.find("**/*.txt", kok)),
 [p.name for p in kok.list()]]"""),
                "[['k/', 'k/a.txt', 'k/alt/', 'k/alt/b.txt'], ['ş', 'b'], 'ş', 4, "
                "['a.gz', 'a.txt', 'alt2', 't', 'x.tar.gz', 'x.zip']]")
            self.assertEqual(value(
                "with tempfiles.TempFolder() as yol:\n    paths.Path(yol, 'a').write('x')\n"
                "    var son = yol\nlet t = tempfiles.file('.x')\nlet p = paths.Path(t)\n"
                "let vardi = p.exists()\np.delete()\n[vardi, p.exists()]"), "[true, false]")
        self.fails({"paths.Path('/yok/a').read()": "FileNotFoundError",
                    f"ziparchive.names({__file__!r})": "ValueError",
                    f"tararchive.names({__file__!r})": "ValueError"})

    def test_formats(self):
        self.check({
            r'csv.parse("a;b\n\"x;1\";2\n", ";")': "[['a', 'b'], ['x;1', '2']]",
            "csv.parse_dicts(csv.stringify([{'ad': 'Ali, V', 'yas': none}]))":
                "[{'ad': 'Ali, V', 'yas': ''}]",
            "ini.parse(ini.stringify({'A': {'Key': '5%'}}))": "{'A': {'Key': '5%'}}",
            "toml.parse(toml.stringify({'a': 1, 'b': {'c': 'x'}}))": "{'a': 1, 'b': {'c': 'x'}}",
            'xml.stringify(xml.parse("<a x=\'1\'>t<b>i</b>son</a>"))':
                "'<a x=\"1\">t<b>i</b>son</a>'",
            "compression.decompress(compression.compress('şğ'))": "'şğ'",
            "let b = textbuffer.create('a\\nb')\n[b.readline(), b.read()]": "['a\\n', 'b']",
        })
        self.fails({"csv.parse_dicts('a,b\\n1\\n')": "ValueError", "ini.parse('x')": "ValueError",
                    "toml.parse('a = = 1')": "ValueError", "xml.parse('<a>')": "ValueError",
                    "csv.stringify([{'a': 1}, {'b': 1}])": "ValueError",
                    "compression.decompress('aaaa')": "ValueError"})
        if sys.version_info >= (3, 11):
            self.check({"toml.parse('a = 2026-01-02\\nb = 07:30:00')":
                        "{'a': 2026-01-02, 'b': '07:30:00'}"})


class NumberTests(LibraryTestCase):
    def test_numbers(self):
        self.check({
            "decimals.Decimal('0.1') + decimals.Decimal(0.2)": "0.3",
            "decimals.Decimal('2.675').round(2)": "2.68", "1 - decimals.Decimal('0.5')": "0.5",
            "decimals.Decimal('123456789012345678901234567890.125').round(2)":
                "123456789012345678901234567890.13",
            "sum([fractions.Fraction(1, 3), fractions.Fraction('1/6')])": "1/2",
            "[abs(complex.Complex(3, 4)), complex.sqrt(-1)]": "[5.0, 1j]",
            "{fractions.Fraction(1, 2): 1}[fractions.Fraction(2, 4)]": "1",
            "stats.quantiles([1, 2, 3, 4])": "[1.25, 2.5, 3.75]",
        })
        self.fails({"decimals.Decimal('abc')": "ValueError",
                    "decimals.Decimal(1) + 0.5": "TypeError",
                    "decimals.Decimal(1) / 0": "ZeroDivisionError",
                    "decimals.Decimal('inf').round(2)": "ValueError",
                    "fractions.Fraction(1, 0)": "ZeroDivisionError",
                    "complex.Complex(1) < complex.Complex(2)": "TypeError",
                    "stats.mean([])": "ValueError"})

    def test_security(self):
        self.check({
            "hashing.sha256('a')":
                "'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb'",
            "signing.verify('k', 'm', signing.sign('k', 'm'))": "true",
            "signing.verify('k', 'm', 'ş')": "false", "len(secrets.password(20))": "20",
            "encoding.from_base64(encoding.to_base64('~~~???', url_safe=true), url_safe=true)":
                "'~~~???'",
            "encoding.from_base64('xZ8')": "'ş'", "encoding.from_hex(encoding.to_hex('ş'))": "'ş'",
        })
        self.fails({"hashing.file('a', 'yok')": "ValueError", "hashing.md5(5)": "TypeError",
                    "encoding.from_base64('***')": "ValueError",
                    "encoding.from_base64('/w==')": "ValueError"})


class _Handler(BaseHTTPRequestHandler):
    def _reply(self, body=""):
        data = json.dumps({"path": self.path, "body": body,
                           "type": self.headers["Content-Type"]}).encode()
        self.send_response(404 if self.path == "/yok" else 200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._reply()

    def do_POST(self):
        self._reply(self.rfile.read(int(self.headers["Content-Length"])).decode())

    def log_message(self, *args):
        pass


class SystemTests(LibraryTestCase):
    def test_commands_and_options(self):
        python = repr(sys.executable)
        self.check({
            f"let r = commands.run([{python}, '-c', 'print(input())'], input='x y')\n"
            "[r.ok, r.output]": "[true, 'x y\\n']",
            "commands.shell('exit 3').code": "3",
            "options.Options('%').argument('a').option('n', '%', default=1, kind=int, short='n')"
            ".flag('v').parse(['x', '-n', '5'])": "{'a': 'x', 'n': 5, 'v': false}",
        })
        self.fails({"commands.run('ls')": "TypeError",
                    "commands.run(['zdl-yok-program'])": "FileNotFoundError",
                    f"commands.run([{python}, '-c', 'while 1: pass'], timeout=0.2)": "OSError"})
        with redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit):
            value("options.Options().option('n', kind=int).parse(['--n', 'z'])")
        self.assertIn("invalid int value", err.getvalue())

    def test_output(self):
        self.check({
            "pretty.format({'a': [1, 2], 'b': 'uzun metin'}, 20)":
                "\"{\\n    'a': [1, 2],\\n    'b': 'uzun metin',\\n}\"",
            "let l = [1]\nl.append(l)\npretty.format(l, 3)": "'[\\n    1,\\n    ...,\\n]'",
            "colors.enable()\nlet x = colors.red('a')\ncolors.enable(false)\n"
            "[len(x), colors.remove(x), colors.red('a')]": "[10, 'a', 'a']",
            "stopwatch.measure(fn(): 1, times=3) >= 0": "true",
        })
        with redirect_stderr(StringIO()) as err:
            value("logs.info('kayıt', [true], '%s')\nlogs.debug('gizli')")
        self.assertIn("INFO kayıt [true] %s", err.getvalue())
        self.assertNotIn("gizli", err.getvalue())

    def test_web(self):
        server = HTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        self.check({
            f"web.get('{url}/a').json()['path']": "'/a'",
            f"let r = web.get('{url}/yok')\n[r.status, r.ok]": "[404, false]",
            f"web.post('{url}/', json={{'a': true}}).json()":
                "{'path': '/', 'body': '{\"a\": true}', 'type': 'application/json'}",
            f"web.post('{url}/', data={{'a': 'ş b'}}).json()['body']": "'a=%C5%9F+b'",
        })
        self.fails({"web.get('file:///etc/passwd')": "ValueError",
                    f"web.download('{url}/yok', 'zdl-yok')": "OSError"})
        self.assertFalse(os.path.exists("zdl-yok"))


class GuiTests(LibraryTestCase):
    def setUp(self):
        try:
            import tkinter
            root = tkinter.Tk()
        except Exception:
            self.skipTest("tkinter or display unavailable")
        root.destroy()

    def test_window_canvas_and_widgets(self):
        source = """
let w = gui.Window("Deneme", 320, 200)
let c = w.canvas()
c.rectangle(10, 10, 50, 50, fill="red")
c.line(0, 0, 10, 10)
c.oval(1, 2, 3, 4)
c.text(5, 5, "merhaba")
c.clear()
let lbl = w.label("etiket")
let ent = w.entry("baslangic")
var say = 0
fn tikla():
    say += 1
    lbl.set_text("tik {say}")
let b = w.button("Bas", on_click=tikla)
b.invoke()
let sonuc = [w.title(), lbl.text(), ent.value(), say]
w.close()
sonuc
"""
        self.assertEqual(value(source), "['Deneme', 'tik 1', 'baslangic', 1]")

    def test_callback_error_becomes_zdl_error(self):
        source = """
let w = gui.Window("Deneme")
fn tikla():
    print(yok)
let b = w.button("Bas", on_click=tikla)
b.invoke()
w.close()
"""
        with self.assertRaises(ZdlRuntimeError):
            value(source)


if __name__ == "__main__":
    unittest.main()
