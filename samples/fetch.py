"""Gets the real sample papers from the public server of the city of Bengaluru, one request a second. No login is needed.
usage: python samples/fetch.py [sample id]        The city's server mostly answers only inside India.
We do not hand out the original pages: they belong to the city, and no licence to copy them is given. Copies with personal details covered are in school-bill/. Every file is compared with the hash we worked with."""
import hashlib, json, ssl, sys, time, urllib.parse, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent


def main(only: str | None) -> int:
    bad = 0; c = ssl.create_default_context(cadata=(HERE / "bbmp-chain.pem").read_text()); c.load_default_certs()      # the server leaves out one certificate of its chain; checking stays on
    o = urllib.request.build_opener(urllib.request.HTTPSHandler(context=c)); o.addheaders = [("User-Agent", "Mozilla/5.0 (document reading research; 1 request a second)")]
    for s in json.loads((HERE / "samples.json").read_text()):
        if only and s["id"] != only:
            continue
        for f in s["files"]:
            t = (HERE / f["path"]).resolve()
            if "url" not in f or t.exists():
                continue
            t.parent.mkdir(parents=True, exist_ok=True); time.sleep(1)
            try:
                d = o.open(urllib.parse.quote(f["url"], safe=":/%"), timeout=20).read()      # seconds without a word from the server, not for the whole file
            except Exception as e:
                print(f"{f['name']}: the city's server did not answer ({e!r:.120}). Stopped here; run it again from a connection in India."); return 1
            if hashlib.sha256(d).hexdigest() != f["sha256"]:
                bad += 1; print(f"{f['name']}: this is not the paper we know (it may have been replaced). Not saved."); continue
            t.write_bytes(d); print(f"{f['name']}: {len(d) / 1e6:.1f} MB")
        print(s["name"], "ready" if all((HERE / f["path"]).exists() for f in s["files"]) else "not complete")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
