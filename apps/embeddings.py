"""CPU-Inferenz auf lokal im Image vorhandenen Modellgewichten."""

from hmac import compare_digest
from pathlib import Path
from threading import Lock
from typing import Annotated

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from tokenizers import Tokenizer

app = FastAPI(docs_url=None, redoc_url=None)
LOCK = Lock()
options = ort.SessionOptions()
options.intra_op_num_threads = 1
options.inter_op_num_threads = 1
session = ort.InferenceSession(
    "/opt/embedding/model.onnx",
    sess_options=options,
    providers=["CPUExecutionProvider"],
)
tokenizer = Tokenizer.from_file("/opt/embedding/tokenizer.json").compile()
KEY = Path("/run/secrets/vector_key").read_text().strip()


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texts: list[Annotated[str, Field(max_length=2048)]] = Field(
        min_length=1, max_length=16
    )


def encode(text):
    ids = tokenizer.encode(text).ids
    if len(ids) > 128:
        ids = ids[:127] + [ids[-1]]
    tokens = np.asarray([ids], dtype=np.int64)
    encoded = session.run(
        None,
        {
            "input_ids": tokens,
            "attention_mask": np.ones_like(tokens),
            "token_type_ids": np.zeros_like(tokens),
        },
    )[0]
    vector = encoded[0].mean(axis=0)
    return (vector / np.maximum(np.linalg.norm(vector), 1e-9)).tolist()


@app.get("/ready")
def ready():
    return {"ready": True}


@app.post("/encode")
def batch(req: Request, items: Batch):
    if not compare_digest(req.headers.get("authorization", ""), "Bearer " + KEY):
        raise HTTPException(403)
    with LOCK:
        return [encode(text) for text in items.texts]
