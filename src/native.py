"""Pinned local next-token measurements; source scoring never generates an answer."""

import gc
import hashlib
import importlib.metadata as metadata
import json
import math
import os
import platform
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "0"
os.environ["PYTORCH_MPS_FAST_MATH"] = "0"

ROOT = Path(__file__).resolve().parents[1]
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
FILES = (
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "merges.txt",
    "vocab.json",
    "model.safetensors",
)
LABEL_IDS = [362, 425, 356, 422]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    from huggingface_hub import snapshot_download

    return Path(
        snapshot_download(
            "Qwen/Qwen2.5-0.5B-Instruct", revision=REVISION, local_files_only=True
        )
    )


def artifact_records(path):
    rows = []
    for name in FILES:
        file = path / name
        with file.open("rb") as stream:
            value = hashlib.file_digest(stream, "sha256").hexdigest()
        rows.append({"file": name, "bytes": file.stat().st_size, "sha256": value})
    optional = path / "generation_config.json"
    if optional.exists():
        rows.append(
            {
                "file": optional.name,
                "bytes": optional.stat().st_size,
                "sha256": digest(optional.read_bytes()),
            }
        )
    return {
        "revision": REVISION,
        "repository": "Qwen/Qwen2.5-0.5B-Instruct",
        "files": rows,
        "generation_config_present": optional.exists(),
        "scope": "Exact local loader/tokenizer artifacts before source outputs; direct forwards use no generation defaults.",
    }


class Model:
    def __init__(self):
        expected_runtime = json.loads((ROOT / "inputs/runtime.json").read_text())
        current_runtime = {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "packages": {
                name: metadata.version(name) for name in expected_runtime["packages"]
            },
        }
        if current_runtime != expected_runtime:
            raise ValueError("Frozen study runtime changed")
        self.runtime_sha256 = digest((ROOT / "inputs/runtime.json").read_bytes())
        import torch
        from transformers import AutoModelForCausalLM

        if not torch.backends.mps.is_available():
            raise RuntimeError("Pinned MPS device unavailable; no fallback")
        path = snapshot()
        expected = json.loads((ROOT / "inputs/model-artifacts.json").read_text())
        if artifact_records(path) != expected:
            raise ValueError("Pinned local model/tokenizer bytes changed")
        torch.manual_seed(20261128)
        torch.set_num_threads(2)
        self.torch = torch
        self.calls = 0
        self.observed_calls = 0
        self.model = (
            AutoModelForCausalLM.from_pretrained(
                path,
                local_files_only=True,
                trust_remote_code=False,
                weights_only=True,
                dtype=torch.float32,
                attn_implementation="eager",
            )
            .to("mps")
            .eval()
        )
        if any(
            p.dtype != torch.float32 or p.device.type != "mps"
            for p in self.model.parameters()
            if p.is_floating_point()
        ):
            raise ValueError("Incorrect native precision/device")
        self.hook = self.model.register_forward_pre_hook(self.observe)
        self.artifacts_sha256 = digest(
            (ROOT / "inputs/model-artifacts.json").read_bytes()
        )

    def observe(self, module, arguments):
        self.observed_calls += 1

    def score(self, request):
        values = request["input_ids"]
        if (
            not values
            or len(values) > 512
            or any(type(i) is not int or i < 0 for i in values)
        ):
            raise ValueError("Invalid native input IDs")
        packed = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode()
        if digest(packed) != request["input_sha256"] or request["tokens"] != len(
            values
        ):
            raise ValueError("Changed native request identity")
        torch = self.torch
        ids = torch.tensor([values], dtype=torch.long, device="mps")
        actual = ids.detach().cpu().tolist()[0]
        observed = digest(json.dumps(actual, separators=(",", ":")).encode())
        if observed != request["input_sha256"]:
            raise ValueError("Actual model input differs from prepared IDs")
        started = time.perf_counter()
        self.calls += 1
        self.last_attempt = {
            "input_sha256": observed,
            "tokens": len(values),
            "attempted_call": self.calls,
            "status": "forward_started",
        }
        with torch.inference_mode():
            output = self.model(
                input_ids=ids, attention_mask=torch.ones_like(ids), use_cache=False
            ).logits
            if output.shape[:2] != (1, len(values)):
                raise ValueError("Unexpected causal output shape")
            logits = output[0, -1, LABEL_IDS].detach().cpu().double().tolist()
            torch.mps.synchronize()
        self.last_attempt.update(
            logits=logits, observed_calls=self.observed_calls, status="measured"
        )
        if self.calls != self.observed_calls or not all(
            math.isfinite(v) for v in logits
        ):
            raise ValueError("Invalid native call count or finite logits")
        return {
            "logits": logits,
            "observed_input_sha256": observed,
            "tokens": len(values),
            "native_call": self.calls,
            "elapsed_ms": (time.perf_counter() - started) * 1000,
            "model_artifacts_sha256": self.artifacts_sha256,
            "runtime_manifest_sha256": self.runtime_sha256,
            "runtime": "float32 MPS/eager; singleton all-one mask; no cache",
        }

    def close(self):
        self.hook.remove()
        del self.model
        gc.collect()
        self.torch.mps.empty_cache()


if __name__ == "__main__":
    output = ROOT / "inputs/model-artifacts.json"
    with output.open("x") as stream:
        json.dump(artifact_records(snapshot()), stream, indent=2)
        stream.write("\n")
    print("Captured model artifacts; zero model forwards")
