# Judge-C task image. Build context: environments/judge_c_construction/app
#   docker build -f image/Dockerfile -t judge-c-construction:dev app
# No CMD starts the server. Task.setup starts uvicorn on 127.0.0.1 port 8000.
FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt \
    JUDGE_C_DB=/var/lib/judge-c/judge_c.db \
    JUDGE_C_API_LOG=/var/lib/judge-c/api_log.jsonl \
    JUDGE_C_WORKSPACE=/workspace \
    JUDGE_C_API=http://127.0.0.1:8000

# Versions match environments/judge_c_construction/uv.lock.
RUN pip install --no-cache-dir fastapi==0.163.1 uvicorn==0.54.0

COPY . /opt/judge_c_construction/app/

RUN useradd --create-home --shell /bin/sh agent \
    && mkdir -p /var/lib/judge-c /workspace \
    && chown agent:agent /workspace \
    && chmod 0755 /var/lib/judge-c \
    && find /opt/judge_c_construction -name '__pycache__' -prune -exec rm -rf {} +

WORKDIR /workspace
