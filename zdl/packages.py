""".zdlib kitabxana sistemi: paketleme, GitHub'dan sabit sürüm kurulumu, kilit dosyası."""

import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

from . import __version__, toml_lite
from .errors import ZdlRuntimeError
from .project import LIB_DIR, MANIFEST, project_root

LOCKFILE = "zdl.lock"
CHECKSUMS = "SHA256SUMS"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
NAME_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*")
BRANCH_NAMES = {"main", "master", "dev", "develop", "HEAD", "latest"}


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _fail(msg):
    raise ZdlRuntimeError(msg)


def _safe_member(name):
    if not name or name.startswith("/") or "\\" in name:
        return False
    parts = name.replace("/", os.sep).split(os.sep)
    return all(p not in ("", ".", "..") for p in parts)


def _check_name(name):
    """Paket adı klasör yolu olarak kullanılır; yol ayırıcı veya '..' içeremez."""
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        _fail(f"invalid package name {name!r} (use letters, digits, '-' and '_')")


def _min_zdl(spec):
    """`>=X.Y.Z` (veya `X.Y.Z`) koşulundaki en düşük ZDL sürümünü demet olarak döner."""
    m = re.fullmatch(r"(?:>=)?\s*(\d+)\.(\d+)\.(\d+)", str(spec).strip())
    if not m:
        _fail(f"unsupported ZDL version requirement {spec!r} (expected >=X.Y.Z)")
    return tuple(int(part) for part in m.groups())


def _validate_manifest(directory):
    path = os.path.join(directory, MANIFEST)
    if not os.path.isfile(path):
        _fail(f"{MANIFEST} not found in '{directory}'")
    data = toml_lite.load(path)
    pkg = data.get("package") or data.get("project") or {}
    name = pkg.get("name")
    version = pkg.get("version")
    zdl_version = pkg.get("zdl")
    if not name or not isinstance(name, str):
        _fail(f"{MANIFEST}: [package].name is required")
    _check_name(name)
    if not version or not VERSION_RE.match(str(version)):
        _fail(f"{MANIFEST}: [package].version must be a fixed semver (e.g. 1.2.0)")
    if not zdl_version:
        _fail(f"{MANIFEST}: [package].zdl (required ZDL version) is required")
    _min_zdl(zdl_version)
    src = os.path.join(directory, "src")
    if not os.path.isdir(src) or not any(f.endswith(".zd") for f in os.listdir(src)):
        _fail(f"'{directory}/src' must contain at least one .zd file")
    return name, str(version), str(zdl_version)


def _extract_zdlib(data, dest):
    """ZIP içeriğini doğrulayıp kod çalıştırmadan hedefe açar."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        _fail("invalid .zdlib archive (not a valid ZIP)")
    with zf:
        for info in zf.infolist():
            name = info.filename[:-1] if info.is_dir() else info.filename
            if not _safe_member(name):
                _fail(f"unsafe path in .zdlib: {info.filename}")
        parent = os.path.dirname(os.path.abspath(dest))
        os.makedirs(parent, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=".tmp-", dir=parent)
        try:
            zf.extractall(tmp)
            sums = os.path.join(tmp, CHECKSUMS)
            if os.path.isfile(sums):
                with open(sums, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        expected, _, name = line.partition("  ")
                        if not _safe_member(name):
                            _fail(f"unsafe path in {CHECKSUMS}: {name}")
                        path = os.path.join(tmp, name)
                        if not os.path.isfile(path):
                            _fail(f"missing file '{name}' listed in {CHECKSUMS}")
                        with open(path, "rb") as f:
                            if _sha256(f.read()) != expected:
                                _fail(f"checksum mismatch for '{name}' in {CHECKSUMS}")
            if os.path.exists(dest):
                shutil.rmtree(dest)
            shutil.move(tmp, dest)
        finally:
            if os.path.isdir(tmp):
                shutil.rmtree(tmp, ignore_errors=True)


# ---------- zdl pack ----------

def cmd_pack(args):
    directory = args[0] if args else os.getcwd()
    if not os.path.isdir(directory):
        _fail(f"directory not found: {directory}")
    name, version, _ = _validate_manifest(directory)
    archive = os.path.join(directory, f"{name}-{version}.zdlib")
    entries = []
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "tests")]
        for fn in files:
            # Gizli dosyalar (.env gibi) sır içerebilir; özet dosyaları pakete girmez
            if fn.startswith(".") or fn.endswith((".zdlib", ".sha256")) or fn == CHECKSUMS:
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, directory).replace(os.sep, "/")
            if _safe_member(rel):
                entries.append((rel, full))
    entries.sort()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        sums = []
        for rel, full in entries:
            zf.write(full, rel)
            with open(full, "rb") as f:
                sums.append(f"{_sha256(f.read())}  {rel}")
        zf.writestr(CHECKSUMS, "\n".join(sums) + "\n")
    with open(archive, "rb") as f:
        digest = _sha256(f.read())
    with open(archive + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{digest}  {os.path.basename(archive)}\n")
    print(f"created {archive}")
    print(f"sha256: {digest}")


# ---------- GitHub release indirme ----------

def _parse_github_ref(ref):
    m = re.match(r"^github:([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)@([0-9A-Za-z_.-]+)$", ref)
    if not m:
        _fail(f"invalid GitHub reference '{ref}' (expected github:user/repo@1.2.0)")
    user, repo, version = m.groups()
    if version.lower() in BRANCH_NAMES or not VERSION_RE.match(version.lstrip("v")):
        _fail("install from a fixed version tag, not a branch or moving ref")
    return user, repo, version.lstrip("v")


def _http_get(url, accept=None, missing_ok=False):
    """İçeriği döner; `missing_ok` ise 404 için None."""
    headers = {"User-Agent": f"zdl-package-manager/{__version__}"}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read()
    except (urllib.error.URLError, OSError) as e:
        if missing_ok and getattr(e, "code", None) == 404:
            return None
        _fail(f"download failed ({url}): {e}")


def _download_github_zdlib(user, repo, version):
    for tag in (version, "v" + version):
        url = f"https://api.github.com/repos/{user}/{repo}/releases/tags/{tag}"
        try:
            raw = _http_get(url, accept="application/vnd.github+json", missing_ok=True)
            if raw is None:
                continue
            release = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        assets = release.get("assets", [])
        archive = next((a for a in assets
                        if a.get("name", "").endswith(".zdlib") and version in a["name"]), None)
        if archive is None:
            continue
        data = _http_get(archive["browser_download_url"])
        sidecar = next((a for a in assets
                        if a.get("name") == archive["name"] + ".sha256"), None)
        if sidecar is not None:
            try:
                expected = _http_get(sidecar["browser_download_url"]).decode("utf-8").split()[0]
            except (UnicodeDecodeError, IndexError):
                _fail(f"invalid checksum file for '{archive['name']}'")
            if _sha256(data) != expected:
                _fail(f"checksum mismatch for '{archive['name']}'")
        return data, archive["name"]
    _fail(f"no .zdlib asset found for github:{user}/{repo}@{version}")


def _read_lock(root):
    return toml_lite.load(os.path.join(root, LOCKFILE))


def _write_lock(root, data):
    with open(os.path.join(root, LOCKFILE), "w", encoding="utf-8") as f:
        f.write(toml_lite.dumps(data))


def _edit_manifest(root, name, values):
    """zdl.toml'da yalnızca `name` satırlarını değiştirir; değer None ise siler."""
    path = os.path.join(root, MANIFEST)
    text = ""
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    for section, value in values.items():
        text = toml_lite.set_key(text, section, name, value)
    # Yazmadan önce sonucu doğrula: desteklenmeyen biçimde dosyayı bozma
    try:
        data = toml_lite.loads(text)
        ok = all(data.get(s, {}).get(name) == v for s, v in values.items())
    except (ValueError, TypeError, AttributeError):
        ok = False
    if not ok:
        _fail(f"cannot update {MANIFEST} automatically; edit '{name}' by hand")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _update_project_dep(root, name, version, source=None):
    values = {"dependencies": str(version)}
    if source:
        values["sources"] = source
    _edit_manifest(root, name, values)


def _install_archive(root, name, version, source, data, expected_sha=None):
    _check_name(name)
    digest = _sha256(data)
    if expected_sha and digest != expected_sha:
        _fail(f"checksum mismatch for '{name}': expected {expected_sha}, got {digest}")
    # Paket kimliğini ZIP içindeki zdl.toml'dan doğrula (kod çalıştırmadan)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            pkg = toml_lite._parse_text(zf.read(MANIFEST).decode("utf-8"))
        meta = pkg.get("package") or pkg.get("project") or {}
        pkg_name, pkg_version = meta.get("name"), str(meta.get("version", ""))
    except (zipfile.BadZipFile, KeyError, ValueError, UnicodeDecodeError):
        _fail(f"invalid .zdlib: missing or broken {MANIFEST}")
    if pkg_name != name or pkg_version != version:
        _fail(f"package identity mismatch: expected {name}@{version}, got {pkg_name}@{pkg_version}")
    if _min_zdl(meta.get("zdl")) > _min_zdl(__version__):
        _fail(f"{name}@{version} requires ZDL {meta['zdl']}, but this is {__version__}")
    dest = os.path.join(root, LIB_DIR, name)
    _extract_zdlib(data, dest)
    _validate_manifest(dest)
    lock = _read_lock(root)
    packages = lock.setdefault("packages", {})
    packages[name] = {"version": version, "sha256": digest, "source": source}
    _write_lock(root, lock)
    print(f"installed {name}@{version} → {os.path.relpath(dest, root)}")


# ---------- zdl add / install / remove / list / publish ----------

def cmd_add(args):
    if not args:
        _fail("Usage: zdl add github:user/repo@1.2.0")
    user, repo, version = _parse_github_ref(args[0])
    root = project_root()
    source = f"github:{user}/{repo}"
    data, _ = _download_github_zdlib(user, repo, version)
    # Manifestsiz geçici okuma: adı ZIP içinden al
    name = os.path.basename(repo)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            pkg = toml_lite._parse_text(zf.read(MANIFEST).decode("utf-8"))
        name = (pkg.get("package") or pkg.get("project") or {}).get("name", name)
    except (zipfile.BadZipFile, KeyError, ValueError):
        _fail("invalid .zdlib archive")
    _install_archive(root, name, version, source, data)
    _update_project_dep(root, name, version, source)


def cmd_install(args):
    root = project_root()
    manifest = toml_lite.load(os.path.join(root, MANIFEST))
    deps = manifest.get("dependencies", {})
    sources = manifest.get("sources", {})
    lock = (_read_lock(root).get("packages") or {})
    if not deps:
        print("no dependencies in zdl.toml")
        return
    for name, version in deps.items():
        version = str(version)
        entry = lock.get(name, {})
        source = sources.get(name) or entry.get("source")
        if source and entry.get("version") == version and os.path.isdir(
                os.path.join(root, LIB_DIR, name, "src")):
            print(f"already installed {name}@{version}")
            continue
        if not source:
            _fail(f"no source for dependency '{name}' (use: zdl add github:user/repo@{version})")
        if not source.startswith("github:"):
            _fail(f"unsupported package source '{source}'")
        user, repo, _ = _parse_github_ref(f"{source}@{version}")
        data, _ = _download_github_zdlib(user, repo, version)
        _install_archive(root, name, version, source, data,
                         expected_sha=(entry.get("sha256")
                                       if entry.get("version") == version else None))


def cmd_remove(args):
    if not args:
        _fail("Usage: zdl remove <package>")
    name = args[0]
    _check_name(name)
    root = project_root()
    if os.path.isfile(os.path.join(root, MANIFEST)):
        _edit_manifest(root, name, {"dependencies": None, "sources": None})
    lock = _read_lock(root)
    if name in (lock.get("packages") or {}):
        del lock["packages"][name]
        _write_lock(root, lock)
    dest = os.path.join(root, LIB_DIR, name)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    print(f"removed {name}")


def cmd_list(args):
    root = project_root()
    packages = (_read_lock(root).get("packages") or {})
    if not packages:
        print("(no installed packages)")
        return
    for name in sorted(packages):
        info = packages[name]
        print(f"  {name}@{info.get('version', '?')}  {info.get('source', '')}")


def cmd_publish(args):
    root = project_root()
    archives = [f for f in os.listdir(root) if f.endswith(".zdlib")]
    if not archives:
        _fail("no .zdlib found; run 'zdl pack <dir>' first")
    archive = os.path.join(root, sorted(archives)[-1])
    version = re.search(r"-(\d+\.\d+\.\d+.*)\.zdlib$", archive)
    tag = version.group(1) if version else "v0.1.0"
    gh = shutil.which("gh")
    if gh:
        import subprocess
        subprocess.run([gh, "release", "create", tag, archive], check=True)
        print(f"published {archive} as release {tag}")
    else:
        print(f"Create a GitHub release for tag '{tag}' and attach {archive}")
        print("(install 'gh' CLI to publish automatically)")


def dispatch(cmd, args):
    handlers = {
        "pack": cmd_pack, "add": cmd_add, "install": cmd_install,
        "remove": cmd_remove, "list": cmd_list, "publish": cmd_publish,
    }
    try:
        handlers[cmd](args)
    except ZdlRuntimeError as e:
        print(f"zdl {cmd}: {e}", file=sys.stderr)
        sys.exit(1)
