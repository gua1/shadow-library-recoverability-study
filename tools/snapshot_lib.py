"""Shared code for the offline tools. Standard library only; opens local files for reading, no network."""

import collections
import hashlib
import json
import pathlib
import re

HEADER = ["btih", "pack_offset", "info_len", "info_sha256", "source_type", "catalog", "group", "data_size"]
SOURCE_TYPES = ("original", "fetched-wrapper", "fetched-raw")
STATUSES = ("active", "obsolete", "out_of_catalog")
SUMMED = ("pack.bin", "manifest.tsv", "summary.json")
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
STRING_LENGTH = re.compile(rb"([0-9]+):")
BENCODED_INTEGER = re.compile(rb"i(-?)([0-9]+)e")
INTEGER = re.compile(r"0|[1-9][0-9]*")


class Bad(Exception):
    """An input that does not follow its format."""


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_bencode(buf):
    """(problem, canonical). The problem is None if buf is exactly one bencoded dictionary and nothing else, otherwise the
    reason. Canonical is false if a number has a leading zero or is -0, or a dictionary's keys do not ascend as raw bytes
    or one is repeated. That is no fault in a descriptor, whose info-hash is of its bytes as they are."""
    stack = []  # one [kind, expecting_key, last_key] per open container
    i, n, canonical = 0, len(buf), True
    if buf[:1] != b"d":
        return "not a dictionary", canonical

    def spelled_once(digits):
        return digits == b"0" or not digits.startswith(b"0")

    def string_end(i):
        m = STRING_LENGTH.match(buf, i)
        digits = m[1].lstrip(b"0") or b"0" if m else b""
        if not 0 < len(digits) <= 20 or m.end() + int(digits) > n:
            return None
        return m.end(), m.end() + int(digits), spelled_once(m[1])

    while i < n:
        c = buf[i:i + 1]
        if stack and stack[-1][0] == "d" and stack[-1][1] and c != b"e":
            span = string_end(i)
            if span is None:
                return "bad dictionary key", canonical
            key, i = buf[span[0]:span[1]], span[1]
            canonical = canonical and span[2] and (stack[-1][2] is None or key > stack[-1][2])
            stack[-1][1:] = False, key
            continue
        if c == b"e":
            if not stack or (stack[-1][0] == "d" and not stack[-1][1]):
                return "dictionary key without a value", canonical
            stack.pop()
            i += 1
        elif c in (b"d", b"l"):
            stack.append([c.decode(), True, None])
            i += 1
            continue
        elif c == b"i":
            m = BENCODED_INTEGER.match(buf, i)
            if m is None:
                return "bad integer", canonical
            canonical = canonical and spelled_once(m[2]) and m[0] != b"i-0e"
            i = m.end()
        else:
            span = string_end(i)
            if span is None:
                return "bad string", canonical
            i, canonical = span[1], canonical and span[2]
        if not stack:
            return None if i == n else "trailing bytes", canonical
        if stack[-1][0] == "d":
            stack[-1][1] = True
    return "unexpected end", canonical


def read_manifest(path):
    """Rows as dicts, in file order. Raises Bad on any departure from notes/snapshot-format.md."""
    lines = pathlib.Path(path).read_bytes().decode("utf-8").split("\n")
    if lines.pop() != "":
        raise Bad("manifest: no final newline")
    if not lines or lines[0].split("\t") != HEADER:
        raise Bad("manifest: wrong header")
    rows, offset, previous = [], 0, ""
    for number, line in enumerate(lines[1:], 2):
        f = line.split("\t")
        if len(f) != len(HEADER):
            raise Bad(f"manifest line {number}: {len(f)} fields")
        r = dict(zip(HEADER, f))
        if not HEX40.fullmatch(r["btih"]) or not HEX64.fullmatch(r["info_sha256"]):
            raise Bad(f"manifest line {number}: a hash is not lowercase hex of the right length")
        for k in ("pack_offset", "info_len", "data_size"):
            if not INTEGER.fullmatch(r[k]):
                raise Bad(f"manifest line {number}: {k} is not a whole number")
            r[k] = int(r[k])
        if r["source_type"] not in SOURCE_TYPES or r["catalog"] not in STATUSES:
            raise Bad(f"manifest line {number}: unknown source_type or catalog value")
        if r["catalog"] == "out_of_catalog" and (r["group"], r["data_size"]) != ("", 0):
            raise Bad(f"manifest line {number}: out_of_catalog with a group or a size")
        if r["btih"] <= previous:
            raise Bad(f"manifest line {number}: not in strictly ascending btih order")
        if r["pack_offset"] != offset or r["info_len"] == 0:
            raise Bad(f"manifest line {number}: slices are not back to back")
        previous, offset = r["btih"], offset + r["info_len"]
        rows.append(r)
    return rows


def read_json(path):
    """A result file. Raises Bad if an object gives a key twice, which Python would settle by dropping the first."""
    def once(pairs):
        if len(dict(pairs)) != len(pairs):
            raise Bad(f"{pathlib.Path(path).name}: a key is given twice among {', '.join(k for k, _ in pairs)[:200]}")
        return dict(pairs)
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"), object_pairs_hook=once)


def read_tsv(path):
    """(columns, rows as dicts of text). Raises Bad on a line with too few or too many fields, or a cut last line."""
    lines = pathlib.Path(path).read_bytes().decode("utf-8").split("\n")
    if lines.pop() != "" or not lines:
        raise Bad(f"{pathlib.Path(path).name}: no final newline")
    header, *rows = [line.split("\t") for line in lines]
    for number, f in enumerate(rows, 2):
        if len(f) != len(header):
            raise Bad(f"{pathlib.Path(path).name} line {number}: {len(f)} fields, not {len(header)}")
    return header, [dict(zip(header, f)) for f in rows]


def schema_problems(value, schema, where=""):
    """What in value does not fit a JSON Schema that uses only the keywords in schemas/snapshot-summary-v1.schema.json."""
    kind = {"object": dict, "string": str, "integer": int}[schema.get("type", "string")]
    if type(value) is not kind:
        return [f"{where or 'it'} is not of type {schema.get('type', 'string')}"]
    if kind is int:
        return [f"{where} is under {schema['minimum']}"] if value < schema["minimum"] else []
    if kind is str:
        pattern = schema.get("pattern", "")
        fits = re.fullmatch(pattern.removeprefix("^").removesuffix("$"), value, re.ASCII) if pattern else True
        return [] if fits else [f"{where} does not have the right form"]
    known, others = schema.get("properties", {}), schema.get("additionalProperties", True)
    out = [f"{where}.{k} is missing".lstrip(".") for k in schema.get("required", ()) if k not in value]
    for k, v in value.items():
        name = f"{where}.{k}".lstrip(".")
        if k not in schema.get("propertyNames", {}).get("enum", [k]) or (k not in known and others is False):
            out.append(f"{name} is unknown")
        elif k in known or others is not True:
            out += schema_problems(v, known.get(k, others), name)
    return out


def read_catalog(path):
    """btih -> {status, group, size}, from the upstream JSON or from this repository's torrents.tsv."""
    path = pathlib.Path(path)
    out = {}
    if path.suffix == ".json":
        entries = [(r["btih"], "obsolete" if r["obsolete"] else "active", r["group_name"], r["data_size"])
                   for r in json.loads(path.read_text(encoding="utf-8"))]
    else:
        entries = [(r["btih"], r["catalog_status"], r["collection"], int(r["catalog_bytes"])) for r in read_tsv(path)[1]]
    for btih, status, group, size in entries:
        if not HEX40.fullmatch(btih) or status not in ("active", "obsolete"):
            raise Bad("catalog: bad btih or status")
        if btih in out:
            raise Bad("catalog: an info-hash appears twice")
        out[btih] = {"status": status, "group": group, "size": size}
    return out


def recount(catalog, held):
    """Coverage of a set of info-hashes against a catalog, in summary.json's field names."""
    groups = collections.defaultdict(lambda: {"active": 0, "bytes": 0, "held": 0, "held_bytes": 0})
    for btih, c in catalog.items():
        if c["status"] == "active":
            g = groups[c["group"]]
            g["active"] += 1
            g["bytes"] += c["size"]
            if btih in held:
                g["held"] += 1
                g["held_bytes"] += c["size"]
    total = {k: sum(g[k] for g in groups.values()) for k in ("active", "bytes", "held", "held_bytes")}
    return {
        "active_ids": total["active"], "active_bytes": total["bytes"],
        "obsolete_ids": sum(c["status"] == "obsolete" for c in catalog.values()),
        "active_held": total["held"], "active_held_bytes": total["held_bytes"],
        "active_missing": total["active"] - total["held"],
        "active_missing_bytes": total["bytes"] - total["held_bytes"],
        "obsolete_held": sum(c["status"] == "obsolete" and b in held for b, c in catalog.items()),
        "by_group": dict(groups),
    }
