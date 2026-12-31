"""Fetch only the encoder assets. Never overwrite another model silently."""
import hashlib
import os
import shutil
import tempfile
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/"
FILES = {
    "model.safetensors": "eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
}

def check(path, expected):
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != expected:
            raise ValueError(f"{path.name} differs from the tested revision. See guide/setup.md.")

def main():
    folder = Path(os.environ.get("STUDY_MODELS", Path(__file__).resolve().parent / "models"))
    folder.mkdir(exist_ok=True, parents=True)
    for name, expected in FILES.items():
        dest = folder / name
        if not dest.exists():
            print("Fetching", name, flush=True)
            with tempfile.TemporaryDirectory(dir=folder) as work:
                part = Path(work) / name
                with urllib.request.urlopen(BASE + name, timeout=90) as response, part.open("wb") as out:
                    shutil.copyfileobj(response, out)
                check(part, expected)
                part.replace(dest)
        check(dest, expected)
        print("Verified", name)

if __name__ == "__main__":
    main()
