FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
RUN addgroup --system campus && adduser --system --ingroup campus campus

COPY pyproject.toml ./
RUN pip install .
COPY . .
RUN chmod +x /app/entrypoint.sh && chown -R campus:campus /app

USER campus
EXPOSE 8000
ENTRYPOINT ["/app/entrypoint.sh"]

