import re
from difflib import SequenceMatcher
import pandas as pd
from validate_dataset import NEAR_COPY_SIMILARITY, looks_like_email_address, looks_like_phone_number, simplify, validate

rule_words = [
    'shall', 'must', 'should', 'may not', 'required', 'requires', 'req', 'posted requirement',
    'prohibited', 'allowed', 'policy', 'rule', 'at most', 'only with', 'need event approval',
    'kailangan', 'kailangang', 'dapat', 'bawal', 'ipinagbabawal', 'patakaran',
    'pwede lang', 'puwede lamang', 'maaari lamang',
]

sources = [
    {
        'file': 'data/violation.csv',
        'text_column': 'inspector_comment',
        'label_column': 'point_id',
        'label_type': 'code',
        'market': 'chicago',
        'language': 'en',
        'story_column': '',
    },
    {
        'file': 'data/synthetic/synthetic_train.csv',
        'text_column': 'description',
        'label_column': 'expected_codes',
        'label_type': 'category',
        'market': 'marikina',
        'language': 'from_row',
        'story_column': 'scenario_id',
    },
    {
        'file': 'data/extra/ph_market_notes.csv',
        'text_column': 'description',
        'label_column': 'category',
        'label_type': 'category',
        'market': 'external_ph',
        'language': 'from_row',
        'story_column': '',
    },
]

try:
    # 1. Read
    code_map = pd.read_csv('config/code_map.csv', dtype=str)
    remove_phrases = pd.read_csv('config/remove_phrases.csv', dtype=str)

    rows = []

    for source in sources:
        data = pd.read_csv(source['file'], dtype=str, keep_default_na=False)
        print(source['file'], len(data), 'notes read')

        if source['language'] != 'from_row':
            data['language'] = source['language']
        data['language'] = data['language'].replace('fil', 'tl')

        market_phrases = remove_phrases[remove_phrases['market'] == source['market']]
        phrases = set(market_phrases['phrase'])

        market_codes = code_map[code_map['market'] == source['market']]
        category_by_code = {}
        for code_index, code_row in market_codes.iterrows():
            category_by_code[code_row['code']] = code_row['category']

        texts = data[source['text_column']]
        labels = data[source['label_column']]
        languages = data['language']

        if source['story_column'] == '':
            stories = source['market'] + '-' + data.index.astype(str)
        else:
            stories = data[source['story_column']]

        for text, label, language, story in zip(texts, labels, languages, stories):

            # 2. Clean
            text = text.lower()
            text = ' '.join(text.split())

            text = re.sub(r'\b(stall |st\. )?[a-h]-\d{2}\b', '[stall]', text)

            text = text.replace(';', '.')
            text = text.replace(' / ', '. ')
            sentences = re.split(r'(?<=[.!?])\s+', text)

            kept_sentences = []
            for sentence in sentences:
                sentence = sentence.strip()

                if sentence == '':
                    continue
                if sentence in phrases:
                    continue
                if re.search(r'7-\d{2}-\d{3}', sentence):
                    continue
                if sentence.startswith('instructed') or sentence.startswith('instd'):
                    continue
                if looks_like_phone_number(sentence) or looks_like_email_address(sentence):
                    continue

                has_rule_word = False
                for word in rule_words:
                    if re.search(r'\b' + word + r'\b', sentence):
                        has_rule_word = True
                if has_rule_word:
                    continue

                kept_sentences.append(sentence)

            description = ' '.join(kept_sentences)

            # 3. Label
            if source['label_type'] == 'code':
                if label not in category_by_code:
                    continue
                category = category_by_code[label]
            else:
                if label == '':
                    category = 'NONE'
                else:
                    category = label

            rows.append({
                'description': description,
                'category': category,
                'market': source['market'],
                'language': language,
                'story': story,
            })

    notes = pd.DataFrame(rows)
    print(len(notes), 'notes after cleaning and labeling')

    # 4. Drop
    note_lengths = notes['description'].str.len()
    notes = notes[note_lengths >= 10]
    note_lengths = notes['description'].str.len()
    notes = notes[note_lengths <= 300]
    notes = notes.drop_duplicates(subset='description')
    print(len(notes), 'notes after dropping short, long and copied notes')

    # 5. Balance
    cleaned = notes
    balanced = []
    for category, group in notes.groupby('category'):
        # Real Philippine notes are few, so they are always kept and do not count toward the 300
        real_notes = group[group['market'] == 'external_ph']
        group = group[group['market'] != 'external_ph']
        if len(group) > 300:
            group = group.sample(n=300, random_state=1)
        balanced.append(group)
        balanced.append(real_notes)
    notes = pd.concat(balanced)

    exam = pd.read_csv('data/unseen_test.csv', dtype=str, keep_default_na=False)
    exam_texts = []
    for text in exam['description']:
        exam_texts.append(simplify(text))

    exam_like = []
    for index, text in zip(notes.index, notes['description']):
        text = simplify(text)
        for exam_text in exam_texts:
            matcher = SequenceMatcher(None, text, exam_text)
            if matcher.quick_ratio() < NEAR_COPY_SIMILARITY:
                continue
            if matcher.ratio() >= NEAR_COPY_SIMILARITY:
                exam_like.append(index)
                break
    notes = notes.drop(exam_like)
    print(len(exam_like), 'notes left out because they look like an exam note')

    # 6. Split
    quiz_stories = []
    for category, category_notes in notes.groupby('category'):
        category_stories = category_notes['story'].drop_duplicates()
        quiz_stories = quiz_stories + list(category_stories.sample(frac=0.15, random_state=1))
    tuning = notes[notes['story'].isin(quiz_stories)]
    training = notes[~notes['story'].isin(quiz_stories)]

    all_texts = []
    for text in notes['description']:
        all_texts.append(simplify(text))
    all_stories = list(notes['story'])

    look_alike_stories = set()
    for text, story in zip(tuning['description'], tuning['story']):
        text = simplify(text)
        for other_text, other_story in zip(all_texts, all_stories):
            if other_story == story:
                continue
            matcher = SequenceMatcher(None, other_text, text)
            # quick_ratio is never lower than ratio, so skipping on it changes no result, only saves time
            if matcher.quick_ratio() < NEAR_COPY_SIMILARITY:
                continue
            if matcher.ratio() >= NEAR_COPY_SIMILARITY:
                look_alike_stories.add(story)
                break

    moved = tuning[tuning['story'].isin(look_alike_stories)]
    training = pd.concat([training, moved])
    tuning = tuning[~tuning['story'].isin(look_alike_stories)]
    print(len(moved), 'look-alike notes moved from the quiz to training')

    # 7. Save
    training.drop(columns='story').to_csv('data/training_data.csv', index=False)
    print(len(training), 'notes saved to data/training_data.csv')
    print(training['category'].value_counts())

    tuning.drop(columns='story').to_csv('data/tuning_data.csv', index=False)
    print(len(tuning), 'notes saved to data/tuning_data.csv')

    unused = cleaned.drop(notes.index)
    unused.drop(columns='story').to_csv('data/unused_notes.csv', index=False)
    print(len(unused), 'notes not picked saved to data/unused_notes.csv')

    # 8. Check
    problems, training_rows, test_rows = validate('data/training_data.csv', 'data/unseen_test.csv')
    tuning_problems, tuning_rows, test_rows = validate('data/tuning_data.csv', 'data/unseen_test.csv')
    problems = problems + tuning_problems
    for problem in problems:
        print(problem)
    print(len(problems), 'problems found')

except Exception as e:
    print(e)
