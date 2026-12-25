"""Where Patram answers. A port, host:port or a whole address: "8000", "127.0.0.1:8000", "http://patram:8000"."""


def chat(at: str | int) -> str:
    t = str(at).rstrip("/"); return (t if "//" in t else "http://" + (t if ":" in t else f"127.0.0.1:{t}")) + "/v1/chat/completions"
