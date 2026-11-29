FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY backend ./backend
COPY crucible_sdk ./crucible_sdk
COPY sandbox ./sandbox
COPY evals ./evals
COPY cli ./cli
COPY configs ./configs

RUN uv sync --frozen --no-dev

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "crucible_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
