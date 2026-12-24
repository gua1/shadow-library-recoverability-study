"""Check results/claims.csv: recompute each published number that has a result file.

    python3 tools/check_claims.py [REPOSITORY_ROOT] [--list STATUS]

Four checks:
  1. every quote in the register appears in its document and contains the published number;
  2. every row marked "checked" gives exactly the published number when its calculation is run, and
     every row marked "mismatch" does not;
  3. every number in the documents the register covers belongs to a row. An ordinal (95th) counts as one. Names such
     as R2 and SHA-256 do not, and of numbers joined by a hyphen or a slash (3-6) only the first is seen;
  4. a number has the mark † right after it if its row is marked "no-file", and only then.
Prints the count of rows by status. --list prints the rows with one status. Exit 0: all hold and no row
is marked "mismatch". 1: something does not hold, or a known mismatch is still on a page. 2: usage, or a file that cannot be read. The register's columns are explained
in results/README.md. Reads files only; a calculation can use only the operations named below.
"""

import ast
import csv
import functools
import json
import operator
import pathlib
import re
import statistics
import sys

import snapshot_lib as lib

DOCUMENTS = ("README.md", "cases/case-1/measurements.md", "cases/case-1/torrents.md", "cases/case-1/catalog/README.md",
             "cases/case-1/background.md", "cases/case-1/related-efforts.md", "notes/procedure.md", "notes/cross-checking.md", "results/README.md")
STATUSES = ("checked", "mismatch", "no-file", "documented", "setting")
COLUMNS = ["claim_id", "document", "section", "quote", "position", "published", "status", "inputs", "calculation", "rounding", "note"]
MARK = "\u2020"  # follows a number that no result file here supports

NUMBER = re.compile(r"\d{4}-\d\d-\d\d(?: \d\d:\d\d(?::\d\d)?)?|(?<![\w.:])\d\d:\d\d(?![\w:])|(?<![\w.,/-])[+-]?\d+(?:,\d{3})*(?:\.\d+)*(?=(?:st|nd|rd|th)\b|(?!\w))")
# Link targets, inline code, snapshot names, list and heading numbers, and names such as "case 1" are not claims.
NOT_CLAIMS = re.compile(r"\]\([^)]*\)|`[^`]*`|\b[RS]\d-\d{8}T\d{4}Z|^(?:\s*|#+ )\d+\. |\b(?:[Cc]ase|[Ss]teps?|BEP|CC0|International|Attribution|version) \d+(?:\.\d+)?\b")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}
TIME = {"date": slice(10), "minute": slice(16), "second": slice(19), "clock": slice(11, 16)}


def only(*values):
    """The one value all of them have."""
    values = values[0] if len(values) == 1 and isinstance(values[0], list) else values
    if len(set(values)) != 1:
        raise lib.Bad(f"not all the same: {sorted(set(values))}")
    return values[0]


CALLS = {"only": only, "median": statistics.median, "min": min, "max": max, "sum": sum, "len": len, "round": round}


def numbers(line):
    """(number, start) for each number in a line of Markdown that is not inside a link target, code or a name."""
    masked = NOT_CLAIMS.sub(lambda m: "\0" * len(m.group(0)), line)
    return [(m.group(0), m.start()) for m in NUMBER.finditer(masked)]


@functools.lru_cache(maxsize=None)
def load(path):
    if path.suffix == ".json":
        return lib.read_json(path)
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t" if path.suffix == ".tsv" else ","))


def as_number(text):
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def select(root, reference):
    """The value a reference names. FILE#bytes is the file's size. FILE#/a/0/b walks into JSON; a * step takes every
    item, and a final =TEXT keeps the values equal to it. In a CSV or TSV: FILE#count, get:COL (one row), sum:COL,
    list:COL or distinct:COL, with an optional [COL=VALUE&COL!=VALUE]."""
    name, selector = reference.split("#", 1)
    data = None if selector == "bytes" else load(root / name)
    if selector == "bytes":
        return (root / name).stat().st_size
    if selector.startswith("/"):
        pointer, _, wanted = selector[1:].partition("=")
        found = [data]
        for key in pointer.split("/"):
            found = [v for d in found for v in (d if key == "*" else [d[int(key)] if isinstance(d, list) else d[key]])]
        return [v for v in found if v == wanted] if wanted else found if "*" in pointer else found[0]
    m = re.fullmatch(r"(count|get|sum|list|distinct)(?::(\w+))?(?:\[(.*)\])?", selector)
    if not m:
        raise lib.Bad(f"selector {selector!r}")
    kind, column, where = m.groups()
    rows = data
    for test in where.split("&") if where else []:
        c, negated, v = re.fullmatch(r"(\w+)(!?)=(.*)", test).groups()
        rows = [r for r in rows if (r[c] != v) == bool(negated)]
    if kind == "count":
        return len(rows)
    values = [as_number(r[column]) for r in rows]
    if kind == "get":
        if len(values) != 1:
            raise lib.Bad(f"{reference}: {len(values)} rows, not one")
        return values[0]
    return {"sum": sum, "list": list, "distinct": lambda v: len(set(v))}[kind](values)


def evaluate(expression, names):
    def walk(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.Name) and n.id in names:
            return names[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](walk(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALLS and not n.keywords:
            return CALLS[n.func.id](*map(walk, n.args))
        raise lib.Bad(f"calculation {expression!r}")
    return walk(ast.parse(expression, mode="eval").body)


def show(value, rounding):
    if rounding == "text":
        return str(value)
    if rounding == "name":  # the minute in a snapshot's name
        y, mo, d, h, mi = re.fullmatch(r"[A-Z]\d+-(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)Z", value).groups()
        return f"{y}-{mo}-{d} {h}:{mi}"
    if rounding in TIME:  # parts of an ISO time
        return str(value).replace("T", " ")[TIME[rounding]]
    return f"{value:,.{int(rounding)}f}"


def compute(root, row):
    inputs = dict(part.split("=", 1) for part in row["inputs"].split("; "))
    return show(evaluate(row["calculation"], {k: select(root, v) for k, v in inputs.items()}), row["rounding"])


def check(root):
    problems, covered = [], {d: set() for d in DOCUMENTS}
    with open(root / "results" / "claims.csv", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        read = list(reader)
    if reader.fieldnames != COLUMNS:
        return [], [f"claims.csv: its columns are not {', '.join(COLUMNS)}"]
    rows = [r for r in read if len(r) == len(COLUMNS) and None not in r.values() and re.fullmatch(r"[1-9]\d*", r["position"])]
    problems += [f"claims.csv: a row is cut short, too long or has no position: {r['claim_id']}" for r in read if r not in rows]
    for r in rows:
        where = f"{r['claim_id']} ({r['document']})"
        if r["status"] not in STATUSES or r["document"] not in DOCUMENTS:
            problems.append(f"{where}: unknown status or document")
            continue
        lines = (root / r["document"]).read_text(encoding="utf-8").split("\n")
        seen = covered[r["document"]]
        hits = [(i, line.index(r["quote"])) for i, line in enumerate(lines) if r["quote"] in line]
        at = int(r["position"])
        if not hits:
            problems.append(f"{where}: quote not found")
        for i, start in hits:
            inside = [(t, s) for t, s in numbers(lines[i]) if start <= s < start + len(r["quote"])]
            if len(inside) < at or inside[at - 1][0] != r["published"]:
                problems.append(f"{where}: number {at} of the quote is not {r['published']}")
            else:
                seen.add((i, inside[at - 1][1]))
                marked = lines[i].startswith(MARK, inside[at - 1][1] + len(r["published"]))
                if marked != (r["status"] == "no-file"):
                    problems.append(f"{where}: {r['published']} is marked {r['status']} and {'has' if marked else 'lacks'} {MARK} on the page")
        if r["status"] in ("checked", "mismatch"):
            try:
                got = compute(root, r)
            except (lib.Bad, LookupError, ValueError, TypeError, AttributeError, ArithmeticError, SyntaxError, statistics.StatisticsError) as e:
                problems.append(f"{where}: cannot compute: {type(e).__name__}: {e}")
                continue
            if (got == r["published"].lstrip("+")) != (r["status"] == "checked"):
                problems.append(f"{where}: published {r['published']}, computed {got}, marked {r['status']}")
        elif r["inputs"] or r["calculation"]:
            problems.append(f"{where}: {r['status']} rows take no input")
    for document, seen in covered.items():
        for i, line in enumerate((root / document).read_text(encoding="utf-8").split("\n")):
            for text, start in numbers(line):
                if (i, start) not in seen:
                    problems.append(f"{document} line {i + 1}: {text} is not in the register: ...{line[max(0, start - 30):start + 30]}...")
    return rows, problems


def main():
    args = sys.argv[1:]
    status = None
    if "--list" in args:
        at = args.index("--list")
        status = args[at + 1] if at + 1 < len(args) else ""
        args = args[:at] + args[at + 2:]
    if status not in (None, *STATUSES) or len(args) > 1 or any(a.startswith("-") for a in args):
        print(__doc__, file=sys.stderr)
        return 2
    root = pathlib.Path(args[0]) if args else pathlib.Path(__file__).resolve().parent.parent
    try:
        rows, problems = check(root)
    except OSError as e:
        print(f"cannot read: {e}", file=sys.stderr)
        return 2
    for s in sorted({r["status"] for r in rows}):
        print(f"{s}: {sum(r['status'] == s for r in rows)}")
    for r in rows:
        if r["status"] == status:
            print(f"  {r['claim_id']} {r['document']}: {r['published']} in \"{r['quote'][:90]}\" {r['note']}")
    for p in problems:
        print("PROBLEM", p)
    known = sum(r["status"] == "mismatch" for r in rows)
    print(f"problems: {len(problems)}; known mismatches still on a page: {known}")
    return 1 if problems or known else 0


if __name__ == "__main__":
    sys.exit(main())
