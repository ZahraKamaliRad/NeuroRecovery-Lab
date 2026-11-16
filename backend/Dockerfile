FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o Acquire::Retries=5 -o Acquire::https::Timeout=30 update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /app/backend/requirements.txt
# The app embeds on CPU. Install PyTorch's CPU wheel first so pip does not fetch
# the much larger default PyPI build for Linux, then resolve the remaining stack.
RUN --mount=type=cache,id=pip-torch-cpu-v2,target=/root/.cache/pip \
    pip install --timeout 600 --retries 5 --no-deps torch --index-url https://download.pytorch.org/whl/cpu
RUN --mount=type=cache,id=pip-python-deps-v3,target=/root/.cache/pip \
    pip install --timeout 600 --retries 10 -r /app/backend/requirements.txt
COPY backend /app/backend
COPY docs /app/docs
COPY frontend /app/frontend
COPY data/papers /app/data/papers
EXPOSE 8000
CMD ["sh", "-c", "python -m alembic -c backend/alembic.ini upgrade head && uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
