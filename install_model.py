"""Optional Windows x64 setup. Only download on explicit invocation."""
from hashlib import file_digest
from pathlib import Path
from urllib.request import urlopen
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent / ".local-model"
BUILD = "b13735"
REV = "91cad51170dc346986eccefdc2dd33a9da36ead9"
MODEL_SHA = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
BIN_SHA = "00c6c040dd4937e81dd1a0c9960a2e7c26d6b72eb80c0c69d4c42e1f679c21fc"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def fetch(name, url, sha):
    target = ROOT / name
    if target.exists() and digest(target) == sha:
        return target
    print("Downloading", name, flush=True)
    partial = target.with_suffix(".part")
    with urlopen(url, timeout=180) as response, partial.open("wb") as f:
        shutil.copyfileobj(response, f)
    if digest(partial) != sha:
        raise ValueError("Download checksum mismatch for " + name)
    partial.replace(target)
    return target


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    archive = fetch("runtime.zip", "https://github.com/ggml-org/llama.cpp/releases/download/"
                    f"{BUILD}/llama-{BUILD}-bin-win-cpu-x64.zip", BIN_SHA)
    with zipfile.ZipFile(archive) as package:
        package.extractall(ROOT / "bin")
    fetch("qwen.gguf", "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/"
          f"resolve/{REV}/qwen2.5-1.5b-instruct-q4_k_m.gguf", MODEL_SHA)
    print("Verified. Restart TrustMesh to use local Qwen.")
