import hashlib
import json
import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

try:
    # 1. Read
    training = pd.read_csv('data/training_data.csv', dtype=str, keep_default_na=False)
    tuning = pd.read_csv('data/tuning_data.csv', dtype=str, keep_default_na=False)
    taxonomy = pd.read_csv('config/taxonomy.csv', dtype=str, keep_default_na=False)
    codes = list(taxonomy['code'])
    print(len(training), 'training notes,', len(tuning), 'quiz notes,', len(codes), 'types')

    # 2. Answers: for every note, 1 (yes) or 0 (no) for each type. NONE gives all 0.
    answers = []
    for category in training['category']:
        answer = []
        for code in codes:
            if code in category.split('|'):
                answer.append(1.0)
            else:
                answer.append(0.0)
        answers.append(answer)
    answers = torch.tensor(answers)
    descriptions = list(training['description'])

    # A missed yes costs as much as all the no answers of that type, so rare types are not ignored
    yes_counts = answers.sum(dim=0)
    for code, count in zip(codes, yes_counts):
        if count == 0:
            raise Exception(code + ' has no training notes')
    no_counts = len(answers) - yes_counts
    loss_function = torch.nn.BCEWithLogitsLoss(pos_weight=no_counts / yes_counts)

    # 3. Base model (the first run downloads about 470 MB)
    torch.manual_seed(1)
    id2label = {}
    label2id = {}
    for number, code in enumerate(codes):
        id2label[number] = code
        label2id[code] = number

    tokenizer = AutoTokenizer.from_pretrained('intfloat/multilingual-e5-small')
    model = AutoModelForSequenceClassification.from_pretrained(
        'intfloat/multilingual-e5-small',
        num_labels=len(codes),
        id2label=id2label,
        label2id=label2id,
    )

    # 4. Train: 5 passes over all notes, 16 notes at a time
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5)
    model.train()
    for epoch in range(5):
        order = torch.randperm(len(descriptions)).tolist()
        total_loss = 0
        batches = 0
        for start in range(0, len(order), 16):
            batch = order[start:start + 16]
            texts = []
            for number in batch:
                texts.append(descriptions[number])

            tokens = tokenizer(texts, padding=True, truncation=True, max_length=128, return_tensors='pt')
            output = model(**tokens)
            loss = loss_function(output.logits, answers[batch])
            loss.backward()
            optimizer.step()
            optimizer.zero_grad()

            total_loss = total_loss + loss.item()
            batches = batches + 1
            if batches % 50 == 0:
                print('pass', epoch + 1, 'of 5:', batches, 'groups done')
        print('pass', epoch + 1, 'of 5 finished, average loss', round(total_loss / batches, 4))

    # 5. Save the model and the fingerprints of what it was trained on
    model.save_pretrained('models/recommendation-model')
    tokenizer.save_pretrained('models/recommendation-model')

    manifest = {}
    for path in ['data/training_data.csv', 'data/tuning_data.csv', 'models/recommendation-model/model.safetensors']:
        with open(path, 'rb') as file:
            manifest[path] = hashlib.sha256(file.read()).hexdigest()
    with open('models/recommendation-model/manifest.json', 'w') as file:
        json.dump(manifest, file, indent=2)
    print('model saved to models/recommendation-model')

    # 6. Quiz: run the saved model on the quiz notes the same way the daily job will
    from predict import classify

    found = classify(list(tuning['description']))

    report = []
    for code in codes:
        caught = 0
        false_alarms = 0
        missed = 0
        for category, flagged in zip(tuning['category'], found):
            expected = code in category.split('|')
            if expected and code in flagged:
                caught = caught + 1
            if not expected and code in flagged:
                false_alarms = false_alarms + 1
            if expected and code not in flagged:
                missed = missed + 1
        report.append({'type': code, 'caught': caught, 'false_alarms': false_alarms, 'missed': missed})

    report = pd.DataFrame(report)
    report['precision'] = (report['caught'] / (report['caught'] + report['false_alarms'])).round(2)
    report['recall'] = (report['caught'] / (report['caught'] + report['missed'])).round(2)
    print(report.to_string(index=False))

except Exception as e:
    print(e)
