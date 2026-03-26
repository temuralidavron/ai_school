FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system django && adduser --system --ingroup django django

COPY requirements.txt /app/requirements.txt

RUN python -m pip install --upgrade pip && \
    pip install -r /app/requirements.txt

COPY . /app

RUN mkdir -p /app/staticfiles /app/media && \
    chmod +x /app/docker/scripts/entrypoint.sh && \
    chown -R django:django /app

USER django

ENTRYPOINT ["/app/docker/scripts/entrypoint.sh"]

