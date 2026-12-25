"""Hızlı paketi üretir: dist/fast/ = başlatıcı + PyPy (runtime/) + ZDL (app/).

PyPy ile çalıştırılmalıdır: pypy3 scripts/build_fast.py"""

import compileall
import os
import py_compile
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist", "fast")
# ZDL'nin kullanmadığı, paketi büyüten parçalar
UNUSED = {"include", "site-packages", "test", "tests", "idlelib", "tkinter", "turtledemo",
          "ensurepip", "lib2to3", "__pycache__", "pydoc_data", "Tools", "share", "man"}
LAUNCHER = """#!/bin/sh
dir=$(dirname "$(readlink -f "$0")")
exec "$dir/runtime/{python}" -B -E -s "$dir/app/main.py" "$@"
"""


def ignore(directory, names):
    return [n for n in names if n in UNUSED or n.endswith((".pyc", ".a", ".lib", ".pdb", ".debug"))]


def main():
    if sys.implementation.name != "pypy":
        sys.exit("bu betik PyPy ile çalıştırılmalı: pypy3 scripts/build_fast.py")
    prefix = os.path.realpath(sys.base_prefix)
    python = os.path.relpath(os.path.realpath(getattr(sys, "_base_executable", sys.executable)
                                              or sys.executable), prefix)
    if python.startswith(".."):
        sys.exit(f"PyPy programı kurulum klasörünün dışında: {python}")
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    runtime, app = os.path.join(OUT, "runtime"), os.path.join(OUT, "app")
    shutil.copytree(prefix, runtime, symlinks=True, ignore=ignore)
    shutil.copytree(os.path.join(ROOT, "zdl"), os.path.join(app, "zdl"), ignore=ignore)
    shutil.copy(os.path.join(ROOT, "main.py"), app)
    shutil.copy(os.path.join(ROOT, "LICENSE"), OUT)
    # Kurulum klasörüne sonradan yazılmasın diye bytecode şimdiden üretilir (-B ile çalışır)
    compileall.compile_dir(OUT, quiet=2, workers=1,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)

    if os.name == "nt":
        launcher = os.path.join(OUT, "zdl.exe")
        subprocess.run(["gcc", "-O2", "-municode", "-s", f'-DRUNTIME=L"{python}"'.replace("\\", "\\\\"),
                        os.path.join(ROOT, "scripts", "launcher.c"), "-o", launcher], check=True)
    else:
        launcher = os.path.join(OUT, "zdl")
        with open(launcher, "w", encoding="utf-8") as f:
            f.write(LAUNCHER.format(python=python))
        os.chmod(launcher, 0o755)

    for args in (["--version"], ["run", os.path.join(ROOT, "examples", "phase24.zd")]):
        subprocess.run([launcher] + args, check=True, stdout=subprocess.DEVNULL)
        print(f"smoke ok: zdl {args[0]}")
    print(f"package ready: {launcher}")


if __name__ == "__main__":
    main()
