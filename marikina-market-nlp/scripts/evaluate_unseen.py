import hashlib
import json
import subprocess
import time
from pathlib import Path
import pandas as pd
from predict import check_weights, classify

try:
    # 1. Read the sealed exam. It must be the exact file fingerprinted in sources_manifest.md
    exam_bytes = Path('data/unseen_test.csv').read_bytes()
    if hashlib.sha256(exam_bytes).hexdigest() != '709bae5c1a40cd5af6d18b065e447c50dd17670ffb54e188ac8920f49d37e2f2':
        raise Exception('data/unseen_test.csv changed since it was sealed')
    exam = pd.read_csv('data/unseen_test.csv', dtype=str, keep_default_na=False)

    # The exam is taken once: a second run stops here
    results = Path('data/exam_results')
    if results.exists():
        raise Exception('The exam was already taken: ' + str(results) + ' exists')
    results.mkdir()

    # 2. Old model: frozen-final-v4 takes the exam with its own grading tool and its own Python
    records = []
    for description, category in zip(exam['description'], exam['category']):
        if category == 'CLEAN':
            records.append({'description': description, 'expected_decision': 'clear', 'expected_codes': []})
        elif category == 'UNSURE':
            records.append({'description': description, 'expected_decision': 'abstain', 'expected_codes': None})
        else:
            records.append({'description': description, 'expected_decision': 'accept', 'expected_codes': category.split('|')})
    batch_path = (results / 'old_model_batch.json').resolve()
    batch_path.write_text(json.dumps({'records': records}, ensure_ascii=False, indent=2), encoding='utf-8')

    old_folder = Path('../description-model/New Training Model').resolve()
    old_answers_path = (results / 'old_model_answers.json').resolve()
    print('Old model is taking the exam...')
    started = time.time()
    finished = subprocess.run(
        [str(old_folder / '.venv/Scripts/python.exe'), '-B', 'evaluation/frozen-final-v4/evaluate.py',
         '--batch', str(batch_path), '--output', str(old_answers_path)],
        cwd=old_folder,
        capture_output=True,
        text=True,
    )
    if finished.returncode != 0:
        raise Exception('The old model failed: ' + finished.stderr[-2000:])
    old_seconds = time.time() - started

    old_found = []
    for decision in json.loads(old_answers_path.read_text(encoding='utf-8'))['decisions']:
        old_found.append(set(decision['predicted_codes']))

    # 3. New model: the same classify the daily job will call
    print('New model is taking the exam...')
    started = time.time()
    new_found = classify(list(exam['description']))
    new_seconds = time.time() - started

    answers = exam.copy()
    answers['old model'] = ['|'.join(sorted(found)) for found in old_found]
    answers['new model'] = ['|'.join(sorted(found)) for found in new_found]
    answers.to_csv(results / 'answers.csv', index=False)

    # 4. Score both models the same way
    lines = []
    scores = {}
    for name, found in [['old', old_found], ['new', new_found]]:
        correct_flags = 0
        wrong_flags = 0
        expected_count = 0
        clean_alarms = 0
        unsure_alarms = 0
        for number in exam.index:
            category = exam['category'][number]
            if category == 'CLEAN' or category == 'UNSURE':
                expected = set()
            else:
                expected = set(category.split('|'))
            correct_flags = correct_flags + len(found[number] & expected)
            wrong_flags = wrong_flags + len(found[number] - expected)
            expected_count = expected_count + len(expected)
            if category == 'CLEAN' and len(found[number]) > 0:
                clean_alarms = clean_alarms + 1
            if category == 'UNSURE' and len(found[number]) > 0:
                unsure_alarms = unsure_alarms + 1

        precision = 0
        if correct_flags + wrong_flags > 0:
            precision = correct_flags / (correct_flags + wrong_flags)
        scores[name] = {'precision': precision, 'recall': correct_flags / expected_count, 'false alarm notes': clean_alarms + unsure_alarms}
        lines.append(name + ' model: ' + str(correct_flags) + ' right flags, ' + str(wrong_flags) + ' wrong flags, '
                     + str(correct_flags) + ' of ' + str(expected_count) + ' problems caught, '
                     + str(clean_alarms) + ' CLEAN and ' + str(unsure_alarms) + ' UNSURE notes flagged')

    # Problems caught per group, counting only notes that have a problem
    has_problem = ~exam['category'].isin(['CLEAN', 'UNSURE'])
    short = exam['description'].str.split().str.len() <= 5
    groups = [['all notes', has_problem]]
    for market in sorted(exam['market'].unique()):
        groups.append(['market ' + market, has_problem & (exam['market'] == market)])
    for language in sorted(exam['language'].unique()):
        groups.append(['language ' + language, has_problem & (exam['language'] == language)])
    groups.append(['short notes (5 words or less)', has_problem & short])

    group_rows = []
    new_wins_everywhere = True
    for group_name, in_group in groups:
        row = {'group': group_name, 'notes': int(in_group.sum())}
        for name, found in [['old', old_found], ['new', new_found]]:
            caught = 0
            expected_count = 0
            for number in exam.index[in_group]:
                expected = set(exam['category'][number].split('|'))
                caught = caught + len(found[number] & expected)
                expected_count = expected_count + len(expected)
            row[name + ' recall'] = round(caught / expected_count, 3)
        if row['new recall'] <= row['old recall']:
            new_wins_everywhere = False
        group_rows.append(row)

    # Weight notes: notes with two amounts the weight checker compares
    weight_notes = 0
    weight_right = 0
    for number in exam.index:
        if check_weights(exam['description'][number]) == '':
            continue
        weight_notes = weight_notes + 1
        expected = 'WeightMeasures' in exam['category'][number].split('|')
        if expected == ('WeightMeasures' in new_found[number]):
            weight_right = weight_right + 1

    lines.append('')
    lines.append('Problems caught (recall) per group:')
    lines.append(pd.DataFrame(group_rows).to_string(index=False))
    lines.append('')
    for name in ['old', 'new']:
        lines.append(name + ' model: precision ' + str(round(scores[name]['precision'], 3))
                     + ', recall ' + str(round(scores[name]['recall'], 3))
                     + ', false alarm notes ' + str(scores[name]['false alarm notes']) + ' of ' + str(int((~has_problem).sum())))
    lines.append('Weight notes right (new model): ' + str(weight_right) + ' of ' + str(weight_notes))
    lines.append('Time: old model ' + str(round(old_seconds)) + ' s, new model ' + str(round(new_seconds)) + ' s')

    # 5. The four pass checks (lines agreed before the exam)
    checks = [
        ['1. New model catches more problems overall and in every group', new_wins_everywhere],
        ['2. New model precision at least 0.90 and at most 4 false alarm notes',
         scores['new']['precision'] >= 0.90 and scores['new']['false alarm notes'] <= 4],
        ['3. Every weight note right', weight_right == weight_notes],
        ['4. New model under 30 minutes (memory is measured outside this script)', new_seconds < 1800],
    ]
    lines.append('')
    for check, passed in checks:
        if passed:
            lines.append('PASS  ' + check)
        else:
            lines.append('FAIL  ' + check)

    report = '\n'.join(lines)
    print(report)
    (results / 'report.txt').write_text(report + '\n', encoding='utf-8')

except Exception as e:
    print(e)
