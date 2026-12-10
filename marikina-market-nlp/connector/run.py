"""One recommendation run.

Reads every warning and ticket issued in the last 30 days, runs the recommendation model
(marikina-market-nlp) on each description, and saves the findings and section recommendations
in one transaction. Warnings and tickets are only read. If anything fails, nothing is saved.

Settings come from the environment:
  PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD   the standard PostgreSQL settings.

Run it from a folder that holds models/recommendation-model and config/taxonomy.csv, with
predict.py importable (in the package they sit next to this file):  python -B run.py
"""

import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json

import psycopg

from predict import classify
from recommendations import summarize_sections

WINDOW = timedelta(days=30)
MODEL_VERSION = "multilingual-e5-small run 3"


def load_model():
    """Check that the model file is the one its manifest names, then read the categories."""
    with open("models/recommendation-model/manifest.json", encoding="utf-8") as file:
        expected = json.load(file)["models/recommendation-model/model.safetensors"]
    with open("models/recommendation-model/model.safetensors", "rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != expected:
        raise ValueError("The model file does not match its manifest")

    with open("config/taxonomy.csv", encoding="utf-8", newline="") as file:
        taxonomy = {row["code"]: row for row in csv.DictReader(file)}
    return MODEL_VERSION, classify, taxonomy


def read_records(conn, window_start, window_end):
    rows = conn.execute(
        """SELECT id, market_section_id, type, description, issued_at FROM tickets
           WHERE issued_at >= %s AND issued_at <= %s ORDER BY id""",
        (window_start, window_end)).fetchall()
    return [{"id": row[0], "section_id": row[1], "type": row[2], "description": row[3], "issued_at": row[4]}
            for row in rows]


def save(conn, run, findings, cards):
    with conn.transaction():
        run_id = conn.execute(
            """INSERT INTO recommendation_runs
               (started_at, finished_at, window_start, window_end, model_version, record_count)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (run["started_at"], datetime.now(timezone.utc), run["window_start"], run["window_end"],
             run["model_version"], run["record_count"])).fetchone()[0]
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO recommendation_findings (recommendation_run_id, ticket_id, category_code) VALUES (%s, %s, %s)",
                [(run_id, record_id, code) for record_id, codes in findings.items() for code in sorted(codes)])
            cursor.executemany(
                """INSERT INTO section_recommendations
                   (recommendation_run_id, market_section_id, category_code, category_name_english,
                    category_name_filipino, recommended_action, category_record_count, section_record_count,
                    risk_score, risk_level, pattern_confidence, peak_start_hour, hourly_counts, last_flagged_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                [(run_id, card["section_id"], card["category_code"], card["category_name_english"],
                  card["category_name_filipino"], card["recommended_action"], card["category_record_count"],
                  card["section_record_count"], card["risk_score"], card["risk_level"],
                  card["pattern_confidence"], card["peak_start_hour"], card["hourly_counts"],
                  card["last_flagged_at"]) for card in cards])
    return run_id


def main():
    started_at = datetime.now(timezone.utc)
    window_start = started_at - WINDOW
    model_version, classify, taxonomy = load_model()
    with psycopg.connect() as conn:
        records = read_records(conn, window_start, started_at)
        conn.commit()
        descriptions = [record["description"] for record in records]
        found = classify(descriptions) if descriptions else []
        findings = {record["id"]: codes for record, codes in zip(records, found, strict=True) if codes}
        cards = summarize_sections(records, findings, taxonomy)
        run = {"started_at": started_at, "window_start": window_start, "window_end": started_at,
               "model_version": model_version, "record_count": len(records)}
        run_id = save(conn, run, findings, cards)
    print(f"Run {run_id}: {len(records)} records, {len(findings)} with findings, "
          f"{len(cards)} section recommendations.")


if __name__ == "__main__":
    main()
