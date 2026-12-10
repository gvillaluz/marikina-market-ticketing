# The model package: one recommendation run (connector/run.py), then it stops.
# The model is git-ignored, so it comes in as a second build folder named "model":
#   docker build -t marikina-market-model --build-context model="<project>/marikina-market-nlp/models/recommendation-model" marikina-market-nlp
# Database settings (PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD, PGSSLMODE) are given when it runs, never built in.
FROM python:3.12.10-slim-bookworm
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-lock.txt .
RUN pip install --no-cache-dir --no-deps --disable-pip-version-check --extra-index-url https://download.pytorch.org/whl/cpu -r requirements-lock.txt
COPY --from=model . models/recommendation-model
COPY config/taxonomy.csv config/
COPY scripts/predict.py connector/ ./
RUN useradd --create-home --uid 1000 model
USER model
CMD ["python", "-B", "run.py"]
