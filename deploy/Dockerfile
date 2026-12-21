FROM mcr.microsoft.com/playwright/python@sha256:3bf4f79ee1a783259b966e0b6f5ec2275c50090afdcb08b12bb4cc03d53396d0
RUN pip install --no-cache-dir uv==0.9.27
COPY requirements.lock /requirements.lock
RUN --mount=type=cache,target=/root/.cache/uv uv pip install --system --require-hashes -r /requirements.lock
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/src
WORKDIR /src
