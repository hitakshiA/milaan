"""The work of others is named with its full terms, and the lists of hashes belong to the files that are here."""
import hashlib, json, re
from pathlib import Path

R = Path(__file__).parents[2]; WEB = R / "web"; KEYS = R / "results/city/keys"
KIT = {"affectui": "Copyright (c) 2026 Florian Höller (adfects)", "motion-primitives": "Copyright (c) 2024 ibelick", "cult-ui": "Copyright (c) 2023 Jordan-Gilliam", "react-bits": "Copyright (c) 2026 David Haz", "animate-ui": "Copyright (c) 2025 Elliot Sutton"}
sha = lambda b: hashlib.sha256(b).hexdigest()


def test_every_copied_component_is_listed_and_has_its_full_licence():
    said, full = (WEB / "src/kit/NOTICE.md").read_text(), (WEB / "public/licences.txt").read_text(); parts = full.split("=" * 100)
    for folder in (d for d in (WEB / "src/kit").iterdir() if d.is_dir()):
        for f in folder.glob("*.tsx"): assert f.name in said, f"{folder.name}/{f.name} is not in web/src/kit/NOTICE.md"
        terms = next((p for p in parts if KIT[folder.name] in p), ""); assert "Permission is hereby granted" in terms and 'THE SOFTWARE IS PROVIDED "AS IS"' in terms, f"no licence of {folder.name} in web/public/licences.txt"
        assert ("Commons Clause Restriction" in terms) == (folder.name in ("react-bits", "animate-ui"))


def test_every_package_and_font_of_the_screens_is_in_the_licence_file():
    full = (WEB / "public/licences.txt").read_text(); names = json.loads((WEB / "package.json").read_text())["dependencies"]
    fonts = [n.split("/")[1].replace("-", " ").title() for n in names if n.startswith("@fontsource")]
    assert not [n for n in [*names, "tailwindcss"] if not n.startswith("@fontsource") and f"\n{n}\n    Copyright" not in full] and not [f for f in fonts if not re.search(rf"\n{f} \(.*\)\n    Copyright", full)]
    assert "SIL OPEN FONT LICENSE Version 1.1" in full and "PERMISSION & CONDITIONS" in full


def test_the_keys_are_the_files_their_hashes_belong_to():
    listed = {(l := line.split("  ", 1))[1]: l[0] for line in (KEYS / "SHA256SUMS").read_text().splitlines()}; here = {str(f.relative_to(KEYS)): sha(f.read_bytes()) for d in KEYS.iterdir() if d.is_dir() for f in d.iterdir() if not f.name.startswith(".")}
    assert {k: v for k, v in listed.items() if "/" in k} == here
    text = (R / "docs/DATA.md").read_text(); files = lambda s: sorted((KEYS / s).glob("[!.]*.txt"), key=lambda f: f.name)
    assert sha(b"".join(f.read_bytes() for f in files("second"))) in text      # noted before the second scoring: cat *.txt | sha256sum
    assert sha("".join(f"{sha(f.read_bytes())}  {f.name}\n" for f in files("third")).encode()) in text      # noted before the third: sha256sum *.txt | sha256sum


def test_the_text_names_the_seeds_of_the_draws():
    seeds = set(re.findall(r"\b202612\d\d\b", (R / "results/city/draw.py").read_text())); assert len(seeds) == 3 and all(s in (R / "docs/DATA.md").read_text() for s in seeds)


def test_every_reference_of_the_paper_has_an_address():
    t = (R / "docs/paper/refs.tex").read_text(); items = t.split("\\bibitem")[1:]
    assert len(items) > 20 and not [i[:60] for i in items if "\\href" not in i and "\\url" not in i] and "cloudfront" not in t
