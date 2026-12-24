"""Proje kökü ve dosya düzeni (CLI ile paket yöneticisi ortak kullanır)."""

import os

MANIFEST = "zdl.toml"
LIB_DIR = os.path.join(".zdl", "lib")


def project_root():
    """cwd'den yukarı doğru `zdl.toml` veya `.zdl/lib` arar; yoksa cwd döner."""
    cur = os.path.abspath(os.getcwd())
    while True:
        if os.path.isfile(os.path.join(cur, MANIFEST)) or os.path.isdir(os.path.join(cur, LIB_DIR)):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return os.getcwd()
        cur = parent
