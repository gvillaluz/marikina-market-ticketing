"""Checks training_data.csv and unseen_test.csv before training (Gate 1 in training-pipeline.md).

How to run it (from the marikina-market-nlp folder):
    python scripts/validate_dataset.py data/training_data.csv data/unseen_test.csv

It prints how many rows there are per violation type, market and language,
then every problem it found, written as  file:line: reason.
It ends with exit code 1 if it found any problem, and 0 if it found none.
"""
import csv
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

# The 29 official violation types are read from this file.
TAXONOMY_FILE = Path(__file__).parent.parent / "config" / "taxonomy.csv"

# Every dataset file must start with exactly this header row.
HEADER = ["description", "category", "market", "language"]

ALLOWED_LANGUAGES = ["en", "tl", "taglish"]

# Labels that mean "no violation". The training file uses NONE.
# The test file splits it into CLEAN (stall checked, all fine) and UNSURE (rumor or guess).
NO_VIOLATION_IN_TRAINING = ["NONE"]
NO_VIOLATION_IN_TEST = ["CLEAN", "UNSURE"]

# Ordinance wording that must not be pasted into a note.
RULEBOOK_PHRASES = ["; kailangang", "; bawal", "vendors must", "vendors are required", "ipinagbabawal ng ordinansa"]

# How alike two notes are, from 0 (nothing alike) to 1 (identical).
# A test note at least this alike to a training note counts as a light rewording of it.
NEAR_COPY_SIMILARITY = 0.85


def read_violation_types():
    violation_types = []
    with open(TAXONOMY_FILE, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            violation_types.append(row["code"])
    return violation_types


def looks_like_phone_number(description):
    # Take out the characters people put between the digits of a phone number.
    text = description
    for character in [" ", "-", ".", "(", ")", "+"]:
        text = text.replace(character, "")
    # Ten or more digits in a row is a phone number (0917 123 4567, (914) 555-0123).
    # shortcut: a list of bare numbers with no units between them ("1000 900 850") is also flagged; a person reads every flagged row anyway.
    return re.search(r"\d{10}", text) is not None


def looks_like_email_address(description):
    # Something, then @, then something with a dot in it: juan.cruz@example.com
    return re.search(r"\S+@\S+\.\S+", description) is not None


def check_category(category, no_violation_labels, violation_types):
    """Return the problems with one category cell, such as "Vendor Identification|DressCode"."""
    codes = category.split("|")

    # NONE, CLEAN and UNSURE must stand alone: a note cannot be both clean and a violation.
    if len(codes) > 1:
        for code in codes:
            if code in no_violation_labels:
                labels = "/".join(no_violation_labels)
                return [f"category '{category}' cannot join {labels} with other codes"]

    problems = []
    for code in codes:
        if code not in violation_types and code not in no_violation_labels:
            problems.append(f"unknown category '{code}'")
    return problems


def check_file(path, no_violation_labels, violation_types):
    """Check every row of one file. Return its problems and its rows."""
    name = Path(path).name
    problems = []
    rows = []

    # utf-8-sig also accepts the invisible mark Excel puts at the start of saved CSV files.
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)

        header = next(reader, [])
        if header != HEADER:
            problems.append(f"{name}:1: header must be exactly {','.join(HEADER)}")
            return problems, rows

        for cells in reader:
            line = reader.line_num
            if cells == []:
                continue  # an empty line

            if len(cells) != 4:
                problems.append(f"{name}:{line}: must have exactly 4 columns")
                continue

            row = {
                "line": line,
                "description": cells[0].strip(),
                "category": cells[1].strip(),
                "market": cells[2].strip(),
                "language": cells[3].strip(),
            }

            for column in HEADER:
                if row[column] == "":
                    problems.append(f"{name}:{line}: blank {column}")

            if row["language"] != "" and row["language"] not in ALLOWED_LANGUAGES:
                problems.append(f"{name}:{line}: language '{row['language']}' must be en, tl or taglish")

            if row["category"] != "":
                for problem in check_category(row["category"], no_violation_labels, violation_types):
                    problems.append(f"{name}:{line}: {problem}")

            for phrase in RULEBOOK_PHRASES:
                if phrase in row["description"].lower():
                    problems.append(f"{name}:{line}: rulebook text '{phrase.strip('; ')}'")

            if looks_like_phone_number(row["description"]):
                problems.append(f"{name}:{line}: looks like a phone number")

            if looks_like_email_address(row["description"]):
                problems.append(f"{name}:{line}: looks like an email address")

            if row["description"] != "":
                rows.append(row)

    markets = []
    for row in rows:
        if row["market"] != "" and row["market"] not in markets:
            markets.append(row["market"])
    if len(markets) < 2:
        problems.append(f"{name}: needs at least 2 markets, found {len(markets)}")

    return problems, rows


def simplify(text):
    """Lower case, with punctuation turned into single spaces, so small differences don't hide a copy."""
    text = text.lower()
    text = re.sub(r"\W+", " ", text)
    return text.strip()


def find_copies(training_rows, test_rows, training_name, test_name):
    """Compare every test note with every training note."""
    problems = []
    for test_row in test_rows:
        test_text = simplify(test_row["description"])

        for training_row in training_rows:
            training_text = simplify(training_row["description"])
            where = f"{test_name}:{test_row['line']}"
            copied_from = f"{training_name}:{training_row['line']}"

            if test_text == training_text:
                problems.append(f"{where}: copy of {copied_from}")
                continue

            similarity = SequenceMatcher(None, training_text, test_text).ratio()
            if similarity >= NEAR_COPY_SIMILARITY:
                problems.append(f"{where}: near-copy of {copied_from}")
    return problems


def validate(training_path, test_path):
    """Check both files and compare them. Return the problems and the rows of each file."""
    violation_types = read_violation_types()
    training_problems, training_rows = check_file(training_path, NO_VIOLATION_IN_TRAINING, violation_types)
    test_problems, test_rows = check_file(test_path, NO_VIOLATION_IN_TEST, violation_types)
    copy_problems = find_copies(training_rows, test_rows, Path(training_path).name, Path(test_path).name)
    problems = training_problems + test_problems + copy_problems
    return problems, training_rows, test_rows


def count(rows, column):
    counts = {}
    for row in rows:
        value = row[column]
        counts[value] = counts.get(value, 0) + 1
    return counts


def print_counts(name, rows, category_labels):
    print()
    print(f"{name}: {len(rows)} rows")

    print("  by category:")
    for label in category_labels:
        number = 0
        for row in rows:
            if label in row["category"].split("|"):
                number += 1
        print(f"    {number:5d}  {label}")

    for column in ["market", "language"]:
        print(f"  by {column}:")
        counts = count(rows, column)
        for value in sorted(counts):
            print(f"    {counts[value]:5d}  {value}")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    training_path = sys.argv[1]
    test_path = sys.argv[2]

    problems, training_rows, test_rows = validate(training_path, test_path)

    violation_types = read_violation_types()
    print_counts(Path(training_path).name, training_rows, violation_types + NO_VIOLATION_IN_TRAINING)
    print_counts(Path(test_path).name, test_rows, violation_types + NO_VIOLATION_IN_TEST)

    print()
    for problem in problems:
        print(problem)

    if problems:
        print(f"{len(problems)} problem(s) found")
        sys.exit(1)
    print("No problems found")


if __name__ == "__main__":
    main()
