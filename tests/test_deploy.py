"""What the installer hands to the server has to be something the server knows: it refuses to start on a setting with an unknown name."""
import re
from pathlib import Path

from milaan.settings import Settings

COMPOSE = (Path(__file__).resolve().parents[1] / "deploy" / "compose.yaml").read_text()


def test_the_server_knows_every_setting_that_the_containers_get():
    shared = COMPOSE.split("environment: &env\n")[1].split("\n  volumes:")[0]; more = [l for l in COMPOSE.splitlines() if "*env" in l]        # what all of them get, and what one of them gets on top
    names = set(re.findall(r"(?m)^\s+(MILAAN_[A-Z0-9_]+):", shared)) | set(re.findall(r"[{,]\s*(MILAAN_[A-Z0-9_]+):", "\n".join(more)))
    assert len(names) > 10
    Settings.from_env({n: "" for n in names})                    # SystemExit names the ones it does not know


def test_other_weights_start_the_reader_and_the_server_anew():
    """Docker sees only what stands in the file: without this line the old reader runs on with weights that are no longer on the disk."""
    assert len(re.findall(r"WEIGHTS_ID: \"?\$\{WEIGHTS_ID:-\}", COMPOSE)) == 2
