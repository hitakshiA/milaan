"""Writes src/types.ts from ../milaan/types.py. Reads the file as text, so it needs nothing installed.
Decimal becomes string (money and quantities are never floats). Run: npm run types"""
import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent.parent / "milaan" / "types.py"
OUT = HERE.parent / "src" / "types.ts"
BASIC = {"str": "string", "float": "number", "int": "number", "bool": "boolean", "Decimal": "string", "None": "null", "dict": "Record<string, unknown>"}

text = SRC.read_text()
lines = text.splitlines()


def ts(node: ast.expr) -> str:
    if isinstance(node, ast.Constant) and node.value is None:
        return "null"
    if isinstance(node, ast.Name):
        return BASIC.get(node.id, node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return f"{ts(node.left)} | {ts(node.right)}"
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        if node.value.id == "list":
            inner = ts(node.slice)
            return f"({inner})[]" if "|" in inner else f"{inner}[]"
        if node.value.id == "dict" and isinstance(node.slice, ast.Tuple):
            return f"Record<{ts(node.slice.elts[0])}, {ts(node.slice.elts[1])}>"
    raise SystemExit(f"gen_types.py does not know this type: {ast.dump(node)}")


def note(lineno: int) -> str:
    line = lines[lineno - 1]
    return f" // {line.split('#', 1)[1].strip()}" if "#" in line else ""


out = ["// Written by scripts/gen_types.py from milaan/types.py. Do not edit by hand.",
       "// Decimal values travel as strings.", ""]
for cls in ast.parse(text).body:
    if not isinstance(cls, ast.ClassDef):
        continue
    base = cls.bases[0].id if cls.bases and isinstance(cls.bases[0], ast.Name) else ""
    doc = ast.get_docstring(cls)
    if doc:
        out.append(f"/** {' '.join(doc.split())} */")
    if base == "StrEnum":
        values = [s for s in cls.body if isinstance(s, ast.Assign)]
        out.append(f"export type {cls.name} =")
        out += [f'  | "{v.value.value}"{note(v.lineno)}' for v in values]
        out += [";", ""]
    elif base == "BaseModel":
        out.append(f"export interface {cls.name} {{")
        out += [f"  {s.target.id}: {ts(s.annotation)};{note(s.lineno)}" for s in cls.body if isinstance(s, ast.AnnAssign)]
        out += ["}", ""]
OUT.write_text("\n".join(out))
print("wrote", OUT)
