"""Beim Imagebau nur versionierte, vorab bekannte Gewichte beziehen."""
import hashlib
import platform
import urllib.request
from pathlib import Path

COMMIT="e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
URL="https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/"+COMMIT+"/"
FILES={
    "tokenizer.json":"2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
    **({"onnx/model_qint8_arm64.onnx":"783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672"} if platform.machine()=="aarch64" else {"onnx/model_quint8_avx2.onnx":"98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f"})
}
for file,digest in FILES.items():
    dest=Path("/opt/embedding", "model.onnx" if file.startswith("onnx/") else file)
    dest.parent.mkdir(exist_ok=True)
    with urllib.request.urlopen(URL+file,timeout=80) as stream,dest.open("wb") as output:
        while part:=stream.read(1024*1024):output.write(part)
    if hashlib.file_digest(dest.open("rb"),"sha256").hexdigest()!=digest:raise ValueError("Modell-Prüfsumme falsch")
    print(dest,dest.stat().st_size)
