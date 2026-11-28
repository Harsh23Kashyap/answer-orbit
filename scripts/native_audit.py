"""Separate tokenizer, model call and next-token audit for fixed requests."""

import gc
import hashlib
import importlib.metadata as metadata
import json
import math
import os
import platform
import time
from pathlib import Path

for name, value in {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "PYTORCH_ENABLE_MPS_FALLBACK": "0",
    "PYTORCH_MPS_FAST_MATH": "0",
}.items():
    os.environ[name] = value
BASE = Path(__file__).resolve().parents[1]
PIN = "7ae557604adf67be50417f59c2c2f167def9a775"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def request_for(tokenizer, question, choices, order):
    text = (
        "Question: "
        + question
        + "\n"
        + "\n".join(chr(65 + i) + ": " + choices[j] for i, j in enumerate(order))
        + "\nAnswer:"
    )
    tokens = tokenizer(text, add_special_tokens=False)["input_ids"]
    assert 0 < len(tokens) <= 512
    continuation = []
    for letter in "ABCD":
        suffix = tokenizer(" " + letter, add_special_tokens=False)["input_ids"]
        assert len(suffix) == 1
        assert (
            tokenizer(text + " " + letter, add_special_tokens=False)["input_ids"]
            == tokens + suffix
        )
        continuation.append(suffix[0])
    assert continuation == [362, 425, 356, 422]
    return {
        "order": list(order),
        "input_ids": tokens,
        "input_sha256": sha(json.dumps(tokens, separators=(",", ":")).encode()),
        "prompt_sha256": sha(text.encode()),
        "tokens": len(tokens),
    }


def compare(left, right):
    assert left["observed_input_sha256"] == right["observed_input_sha256"]
    assert left["tokens"] == right["tokens"]
    assert left.get("runtime_manifest_sha256") == right.get("runtime_manifest_sha256")
    assert len(left["logits"]) == len(right["logits"]) == 4
    for a, b in zip(left["logits"], right["logits"], strict=True):
        assert math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 1e-4

    def p(values):
        high = max(values)
        terms = [math.exp(x - high) for x in values]
        return [x / math.fsum(terms) for x in terms]

    a, b = p(left["logits"]), p(right["logits"])
    assert all(
        abs(x - y) <= 1e-6 and round(x, 6) == round(y, 6)
        for x, y in zip(a, b, strict=True)
    )
    assert min(range(4), key=lambda i: (-a[i], i)) == min(
        range(4), key=lambda i: (-b[i], i)
    )


class IndependentModel:
    def __init__(self):
        frozen = json.loads((BASE / "inputs/runtime.json").read_text())
        assert frozen["python"] == platform.python_version()
        assert frozen["implementation"] == platform.python_implementation()
        assert (
            frozen["system"] == platform.system()
            and frozen["release"] == platform.release()
            and frozen["machine"] == platform.machine()
        )
        assert all(
            metadata.version(name) == version
            for name, version in frozen["packages"].items()
        )
        self.runtime_sha256 = sha((BASE / "inputs/runtime.json").read_bytes())
        import torch
        from huggingface_hub import snapshot_download
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        assert torch.backends.mps.is_available()
        folder = Path(
            snapshot_download(
                "Qwen/Qwen2.5-0.5B-Instruct", revision=PIN, local_files_only=True
            )
        )
        manifest = json.loads((BASE / "inputs/model-artifacts.json").read_text())
        assert manifest["revision"] == PIN
        assert (folder / "generation_config.json").exists() == manifest[
            "generation_config_present"
        ]
        for row in manifest["files"]:
            file = folder / row["file"]
            assert file.stat().st_size == row["bytes"]
            with file.open("rb") as stream:
                assert (
                    hashlib.file_digest(stream, "sha256").hexdigest() == row["sha256"]
                )
        torch.manual_seed(20261128)
        torch.set_num_threads(2)
        self.tokenizer = AutoTokenizer.from_pretrained(
            folder, trust_remote_code=False, local_files_only=True
        )
        self.network = (
            AutoModelForCausalLM.from_pretrained(
                folder,
                trust_remote_code=False,
                local_files_only=True,
                weights_only=True,
                dtype=torch.float32,
                attn_implementation="eager",
            )
            .to("mps")
            .eval()
        )
        assert all(
            p.device.type == "mps" and p.dtype == torch.float32
            for p in self.network.parameters()
            if p.is_floating_point()
        )
        self.calls = 0
        self.observed = 0
        self.hook = self.network.register_forward_pre_hook(self.count)

    def count(self, module, args):
        self.observed += 1

    def measure(self, item, order):
        self.last_attempt = {
            "status": "preparing",
            "order": list(order),
            "attempted_calls": self.calls,
        }
        request = request_for(self.tokenizer, item["question"], item["choices"], order)
        torch = self.torch
        tokens = torch.tensor([request["input_ids"]], dtype=torch.int64, device="mps")
        observed = sha(
            json.dumps(tokens.cpu().tolist()[0], separators=(",", ":")).encode()
        )
        assert observed == request["input_sha256"]
        start = time.perf_counter()
        self.calls += 1
        self.last_attempt = {
            "input_sha256": request["input_sha256"],
            "tokens": request["tokens"],
            "attempted_call": self.calls,
            "status": "forward_started",
        }
        with torch.inference_mode():
            logits = self.network(
                input_ids=tokens,
                attention_mask=torch.ones_like(tokens),
                use_cache=False,
            ).logits
            assert tuple(logits.shape[:2]) == (1, request["tokens"])
            result = [
                float(logits[0, -1, i].cpu().double()) for i in (362, 425, 356, 422)
            ]
            torch.mps.synchronize()
        self.last_attempt.update(
            logits=result, observed_calls=self.observed, status="measured"
        )
        assert self.calls == self.observed and all(math.isfinite(x) for x in result)
        return request, {
            "logits": result,
            "tokens": request["tokens"],
            "observed_input_sha256": observed,
            "native_call": self.calls,
            "runtime_manifest_sha256": self.runtime_sha256,
            "elapsed_ms": (time.perf_counter() - start) * 1000,
        }

    def close(self):
        self.hook.remove()
        del self.network
        gc.collect()
        self.torch.mps.empty_cache()
