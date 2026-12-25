"""ZDL ile Python'u aynı programlarda karşılaştırır (süreye program açılışı dahildir).

python benchmarks/run.py                      # bu Python ile çalışan ZDL
python benchmarks/run.py --zdl dist/zdl       # derlenmiş paket
python benchmarks/run.py --min 1.0            # ZDL herhangi bir testte bu orandan yavaşsa hata"""

import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


# Bytecode önbelleği kapalıysa ZDL her açılışta yeniden derlenir; kullanıcıda böyle olmaz
ENV = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}


def measure(command, repeat):
    best = output = None
    for _ in range(repeat):
        start = time.perf_counter()
        result = subprocess.run(command, capture_output=True, text=True, check=True, env=ENV)
        elapsed = time.perf_counter() - start
        if best is None or elapsed < best:
            best, output = elapsed, result.stdout
    return best, output


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zdl", help="zdl programının yolu")
    parser.add_argument("--python", default=sys.executable, help="karşılaştırılacak Python")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--min", type=float, default=0, help="en düşük Python/ZDL süre oranı")
    args = parser.parse_args()
    zdl = [args.zdl] if args.zdl else [sys.executable, os.path.join(HERE, "..", "main.py")]

    print("| Test | ZDL (sn) | Python (sn) | Python / ZDL |\n|---|---|---|---|")
    slow = []
    for file in sorted(f for f in os.listdir(HERE) if f.endswith(".zd")):
        path = os.path.join(HERE, file[:-3])
        zdl_time, zdl_out = measure(zdl + [path + ".zd"], args.repeat)
        py_time, py_out = measure([args.python, path + ".py"], args.repeat)
        if zdl_out != py_out:
            sys.exit(f"{file}: çıktılar farklı: {zdl_out!r} / {py_out!r}")
        ratio = py_time / zdl_time
        print(f"| {file[:-3]} | {zdl_time:.2f} | {py_time:.2f} | {ratio:.1f}x |", flush=True)
        if ratio < args.min:
            slow.append(file)
    if slow:
        sys.exit(f"beklenenden yavaş: {', '.join(slow)}")


if __name__ == "__main__":
    main()
