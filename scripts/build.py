"""ZDL için Python'sız çalıştırılabilir paket üretir (PyInstaller)."""

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    try:
        import PyInstaller
    except ImportError:
        print("PyInstaller gerekli: pip install -e '.[build]'", file=sys.stderr)
        return 1

    dist = os.path.join(ROOT, "dist")
    if os.path.isdir(dist):
        shutil.rmtree(dist)
    for name in ("build",):
        path = os.path.join(ROOT, name)
        if os.path.isdir(path):
            shutil.rmtree(path)

    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "zdl.spec"]
    print("building:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

    exe_name = "zdl.exe" if sys.platform == "win32" else "zdl"
    exe = os.path.join(dist, exe_name)
    if not os.path.isfile(exe):
        print(f"build failed: {exe} not found", file=sys.stderr)
        return 1

    for args in (["--version"], ["run", os.path.join(ROOT, "examples", "demo.zd")]):
        result = subprocess.run([exe] + args, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"smoke test failed: {args}\n{result.stderr}", file=sys.stderr)
            return 1
        print(f"smoke ok: zdl {' '.join(args)}")

    print(f"package ready: {exe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
