"""zdl.toml için minimal TOML okuyucu/yazıcı (tomllib 3.11 ile geldi)."""

import os
import re


def load(path):
    if not os.path.isfile(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return loads(f.read())


def loads(text):
    try:
        import tomllib
    except ImportError:
        return _parse_text(text)
    return tomllib.loads(text)


def set_key(text, section, key, value):
    """`[section]` içindeki `key` satırını yazar (None: siler), kalan metni korur."""
    lines = text.split("\n")
    header = re.compile(r"\s*\[\s*" + re.escape(section) + r"\s*\]\s*(#.*)?")
    k = re.escape(key)
    entry = re.compile(
        rf"""(\s*(?:{k}|"{k}"|'{k}')\s*=\s*)("[^"]*"|'[^']*'|[^#\s]+)(.*)""", re.S)
    eol = "\r" if lines[0].endswith("\r") else ""
    start = next((i for i, line in enumerate(lines) if header.fullmatch(line)), None)
    if start is None:
        if value is None:
            return text
        body = text.rstrip()
        gap = f"{eol}\n{eol}\n" if body else ""
        return f"{body}{gap}[{section}]{eol}\n{key} = {_render_scalar(value)}{eol}\n"
    last = start  # bölümün boş olmayan son satırı
    for i in range(start + 1, len(lines)):
        if lines[i].lstrip().startswith("["):
            break
        m = entry.fullmatch(lines[i])
        if m:
            if value is None:
                del lines[i]
            else:
                lines[i] = m.group(1) + _render_scalar(value) + m.group(3)
            return "\n".join(lines)
        if lines[i].strip():
            last = i
    if value is not None:
        if last == len(lines) - 1:
            lines[last] += eol
            lines.append("")
        lines.insert(last + 1, f"{key} = {_render_scalar(value)}{eol}")
    return "\n".join(lines)


# Yorumdan önceki kısım; tırnak içindeki `#` yorum başlatmaz
_CODE = re.compile(r"""(?:"(?:\\.|[^"\\])*"|'[^']*'|[^#"'])*""")


def _parse_text(text):
    data = {}
    section = data
    for raw in text.splitlines():
        line = _CODE.match(raw).group().strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = data
            for part in line[1:-1].strip().split("."):
                section = section.setdefault(part.strip(), {})
            continue
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key or not val or (not val.startswith(('"', "'")) and "=" in val):
            raise ValueError(f"invalid TOML assignment: {raw!r}")
        if val.startswith('"') and val.endswith('"'):
            val = val[1:-1].replace('\\"', '"')
        elif val.startswith("'") and val.endswith("'"):
            val = val[1:-1]
        elif val in ("true", "false"):
            val = val == "true"
        else:
            try:
                val = int(val)
            except ValueError:
                try:
                    val = float(val)
                except ValueError:
                    pass
        section[key] = val
    return data


def _render_scalar(val):
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        return '"' + val.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return None


def dumps(data, prefix=""):
    chunks = []
    scalars = {}
    subsections = {}
    for key, val in data.items():
        if isinstance(val, dict):
            subsections[key] = val
        else:
            rendered = _render_scalar(val)
            if rendered is not None:
                scalars[key] = rendered
    if scalars or not prefix:
        if prefix:
            chunks.append(f"[{prefix}]")
        for key, rendered in scalars.items():
            chunks.append(f"{key} = {rendered}")
        if chunks:
            chunks.append("")
    for key, val in subsections.items():
        path = f"{prefix}.{key}" if prefix else key
        chunks.append(dumps(val, path))
    return "\n".join(chunks).strip() + "\n"
