"""Acquire pinned, hash-checked inputs locally; no author code or model is executed."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

from huggingface_hub import hf_hub_download, snapshot_download

BASE = Path(__file__).resolve().parents[1]


def retain(path, content, expected):
    assert (
        hashlib.sha256(content).hexdigest() == expected["sha256"]
        and len(content) == expected["bytes"]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == content
    else:
        with path.open("xb") as stream:
            stream.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--weights",
        action="store_true",
        help="Also acquire the six pinned model/tokenizer files into the Hugging Face cache",
    )
    parser.add_argument(
        "--published-vectors",
        action="store_true",
        help="Also acquire the three opaque published example arrays privately",
    )
    args = parser.parse_args()
    source = json.loads((BASE / "inputs/source-artifacts.json").read_text())
    for row in source["files"]:
        cached = hf_hub_download(
            source["repository"],
            row["path"],
            repo_type="dataset",
            revision=source["revision"],
        )
        retain(BASE / "source/arc" / row["path"], Path(cached).read_bytes(), row)
    model = json.loads((BASE / "inputs/model-artifacts.json").read_text())
    if args.weights:
        folder = Path(
            snapshot_download(
                model["repository"],
                revision=model["revision"],
                allow_patterns=[row["file"] for row in model["files"]],
            )
        )
        for row in model["files"]:
            with (folder / row["file"]).open("rb") as stream:
                assert (
                    hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"]
                )
        assert (folder / "generation_config.json").exists() == model[
            "generation_config_present"
        ]
    if args.published_vectors:
        original = json.loads(
            (BASE / "inputs/published-vector-manifest.json").read_text()
        )
        for row in original["files"]:
            url = (
                "https://raw.githubusercontent.com/ASTRAL-Group/BDC-mitigation-assessment/"
                + original["revision"]
                + "/"
                + row["path"]
            )
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
            assert (
                hashlib.sha1(
                    b"blob " + str(len(data)).encode() + b"\0" + data
                ).hexdigest()
                == row["git_blob"]
            )
            retain(
                BASE / "source/published-vectors" / Path(row["path"]).name, data, row
            )
    print(
        "Pinned input acquisition complete; zero model forwards and no author code execution"
    )
