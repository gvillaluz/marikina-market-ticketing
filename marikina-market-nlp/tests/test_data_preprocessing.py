import csv
import random
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

script = Path(__file__).resolve().parent.parent / 'scripts' / 'data_preprocessing.py'

code_map = [
    ['market', 'code', 'category'],
    ['chicago', '33', 'Sanitation'],
    ['chicago', '10', 'Utilities'],
    ['chicago', '70', 'Market Rules'],
]

remove_phrases = [
    ['market', 'phrase'],
    ['chicago', 'violation corrected.'],
]

chicago = [
    ['inspector_comment', 'point_id'],
    ['Observed mouse droppings in storage room. Instructed to clean. The floors shall be kept clean.', '33'],
    ['Observed mouse droppings in storage room.', '33'],
    ['Found grease on the hood filters.', '18'],
    ['VIOLATION CORRECTED.', '33'],
    ['Food handler course, call 773 908 8421 to enroll. Ice scoop stored in bin.', '33'],
    ['Ceiling tiles have holes. See 7-38-005.', '33'],
    ['Dirty.', '33'],
]
for number in range(301):
    chicago.append([f'Leaking pipe number {number} under the sink.', '10'])

# Each made-up word below makes a note unlike every other note.
letters = random.Random(1)


def make_word():
    word = ''
    for letter_number in range(40):
        word = word + letters.choice(string.ascii_lowercase)
    return word


for number in range(20):
    word = make_word()
    chicago.append([word + ' dog kept inside the stall.', '70'])

synthetic = [
    ['description', 'expected_codes', 'expected_decision', 'language', 'scenario_id'],
    ['Stall C-22: nagtitinda nang walang ID; kailangang may sariling ID ang bawat tindero.', 'Vendor Identification', 'accept', 'fil', 'SYN-A'],
    ['St. H-18. Walang nakitang problema sa puwesto.', '', 'clear', 'fil', 'SYN-B'],
    ['Nagbenta ng beer ang tindero sa Stall B-05 / bawal ang alak sa palengke.', 'Liquor', 'accept', 'taglish', 'SYN-C'],
]

# 20 Public Order stories, each written three times (one per language).
story_words = []
for number in range(20):
    word = make_word()
    story_words.append(word)
    synthetic.append([word + ' nagkagulo sa palengke.', 'Public Order', 'accept', 'fil', f'SYN-P-{number}'])
    synthetic.append([word + ' there was a brawl.', 'Public Order', 'accept', 'en', f'SYN-P-{number}'])
    synthetic.append([word + ' may gulo sa market.', 'Public Order', 'accept', 'taglish', f'SYN-P-{number}'])

# 4 Traffic stories whose English versions all look alike, so the one picked for the quiz must move back whole.
for number in range(4):
    synthetic.append([make_word() + ' nakaparada ang van.', 'Traffic', 'accept', 'fil', f'SYN-T-{number}'])
    synthetic.append([f'Delivery van parked in the loading zone near gate {number}.', 'Traffic', 'accept', 'en', f'SYN-T-{number}'])
    synthetic.append([make_word() + ' naka-park yung van.', 'Traffic', 'accept', 'taglish', f'SYN-T-{number}'])

real_notes = [
    ['description', 'category', 'market', 'language'],
    ['Leaking pipe number 500 under the sink, said a shopper.', 'Utilities', 'external_ph', 'en'],
    ['Leaking pipe number 501 under the sink, said a shopper.', 'Utilities', 'external_ph', 'en'],
]

unseen_test = [
    ['description', 'category', 'market', 'language'],
    ['no hot water at the hand sink in the meat section.', 'Utilities', 'chicago', 'en'],
    ['baka walang permit yung bagong pwesto sa likod', 'UNSURE', 'marikina', 'taglish'],
]


def write_csv(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as file:
        csv.writer(file).writerows(rows)


def run_pipeline(folder, exam):
    Path(folder, 'config').mkdir()
    Path(folder, 'data', 'synthetic').mkdir(parents=True)
    Path(folder, 'data', 'extra').mkdir()
    write_csv(Path(folder, 'config', 'code_map.csv'), code_map)
    write_csv(Path(folder, 'config', 'remove_phrases.csv'), remove_phrases)
    write_csv(Path(folder, 'data', 'violation.csv'), chicago)
    write_csv(Path(folder, 'data', 'synthetic', 'synthetic_train.csv'), synthetic)
    write_csv(Path(folder, 'data', 'extra', 'ph_market_notes.csv'), real_notes)
    write_csv(Path(folder, 'data', 'unseen_test.csv'), exam)
    result = subprocess.run([sys.executable, str(script)], cwd=folder, capture_output=True, text=True)
    return result.stdout


class RunPipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            cls.output = run_pipeline(folder, unseen_test)

            with open(Path(folder, 'data', 'training_data.csv'), encoding='utf-8', newline='') as file:
                cls.header = next(csv.reader(file))
            with open(Path(folder, 'data', 'training_data.csv'), encoding='utf-8', newline='') as file:
                cls.rows = list(csv.DictReader(file))
            with open(Path(folder, 'data', 'unused_notes.csv'), encoding='utf-8', newline='') as file:
                cls.unused_rows = list(csv.DictReader(file))
            with open(Path(folder, 'data', 'tuning_data.csv'), encoding='utf-8', newline='') as file:
                cls.tuning_rows = list(csv.DictReader(file))

        cls.descriptions = []
        for row in cls.rows:
            cls.descriptions.append(row['description'])

    def find(self, description):
        for row in self.rows:
            if row['description'] == description:
                return row
        self.fail(f'note not saved: {description}')

    def test_header(self):
        self.assertEqual(self.header, ['description', 'category', 'market', 'language'])

    def test_instruction_and_rule_sentences_are_removed(self):
        row = self.find('observed mouse droppings in storage room.')
        self.assertEqual(row['category'], 'Sanitation')
        self.assertEqual(row['market'], 'chicago')
        self.assertEqual(row['language'], 'en')

    def test_law_code_sentence_is_removed(self):
        self.find('ceiling tiles have holes.')

    def test_phone_number_sentence_is_removed(self):
        self.find('ice scoop stored in bin.')

    def test_copies_are_saved_once(self):
        self.assertEqual(self.descriptions.count('observed mouse droppings in storage room.'), 1)

    def test_listed_phrase_unmapped_code_and_too_short_notes_are_dropped(self):
        for description in self.descriptions:
            self.assertNotIn('corrected', description)
            self.assertNotIn('grease', description)
            self.assertNotEqual(description, 'dirty.')

    def test_stall_number_is_hidden_and_fil_becomes_tl(self):
        row = self.find('[stall]: nagtitinda nang walang id.')
        self.assertEqual(row['category'], 'Vendor Identification')
        self.assertEqual(row['market'], 'marikina')
        self.assertEqual(row['language'], 'tl')

    def test_empty_type_becomes_none(self):
        row = self.find('[stall]. walang nakitang problema sa puwesto.')
        self.assertEqual(row['category'], 'NONE')

    def test_rule_after_slash_is_removed(self):
        row = self.find('nagbenta ng beer ang tindero sa [stall].')
        self.assertEqual(row['category'], 'Liquor')
        self.assertEqual(row['language'], 'taglish')

    def test_each_type_is_capped_at_300(self):
        utilities = 0
        for row in self.rows:
            if row['category'] == 'Utilities' and row['market'] == 'chicago':
                utilities += 1
        self.assertEqual(utilities, 300)

    def test_real_notes_are_kept_past_the_300_limit(self):
        for number in [500, 501]:
            row = self.find(f'leaking pipe number {number} under the sink, said a shopper.')
            self.assertEqual(row['category'], 'Utilities')
            self.assertEqual(row['market'], 'external_ph')
            self.assertEqual(row['language'], 'en')
        utilities = 0
        for row in self.rows:
            if row['category'] == 'Utilities':
                utilities += 1
        self.assertEqual(utilities, 302)

    def test_nothing_else_is_saved(self):
        self.assertEqual(len(self.rows) + len(self.tuning_rows), 400)

    def test_quiz_holds_15_percent_of_stories(self):
        public_order = 0
        market_rules = 0
        for row in self.tuning_rows:
            self.assertNotIn(row['description'], self.descriptions)
            if row['category'] == 'Public Order':
                public_order += 1
            if row['category'] == 'Market Rules':
                market_rules += 1
        self.assertEqual(public_order, 9)
        self.assertEqual(market_rules, 3)
        self.assertEqual(len(self.tuning_rows), 12)

    def test_story_versions_stay_together(self):
        for word in story_words:
            in_quiz = 0
            for row in self.tuning_rows:
                if row['description'].startswith(word):
                    in_quiz += 1
            self.assertIn(in_quiz, [0, 3])

    def test_look_alike_quiz_notes_are_moved_to_training(self):
        self.assertIn('48 look-alike notes moved from the quiz to training', self.output)
        for row in self.tuning_rows:
            self.assertNotEqual(row['category'], 'Utilities')
            self.assertNotEqual(row['category'], 'Traffic')

    def test_notes_not_picked_are_saved_separately(self):
        self.assertEqual(len(self.unused_rows), 1)
        self.assertEqual(self.unused_rows[0]['category'], 'Utilities')
        self.assertNotIn(self.unused_rows[0]['description'], self.descriptions)


    def test_check_finds_no_problems(self):
        self.assertIn('0 problems found', self.output)

    def test_nothing_is_left_out_when_no_note_looks_like_the_exam(self):
        self.assertIn('0 notes left out because they look like an exam note', self.output)

    def test_note_copied_into_the_exam_is_left_out(self):
        exam = unseen_test + [['Observed mouse droppings in storage room.', 'Sanitation', 'chicago', 'en']]
        with tempfile.TemporaryDirectory() as folder:
            output = run_pipeline(folder, exam)
        self.assertIn('1 notes left out because they look like an exam note', output)
        self.assertIn('0 problems found', output)

    def test_note_almost_copied_into_the_exam_is_left_out(self):
        exam = unseen_test + [['Observed mouse droppings in the storage room.', 'Sanitation', 'chicago', 'en']]
        with tempfile.TemporaryDirectory() as folder:
            output = run_pipeline(folder, exam)
        self.assertIn('1 notes left out because they look like an exam note', output)
        self.assertIn('0 problems found', output)

    def test_quiz_note_copied_into_the_exam_is_left_out(self):
        for row in self.tuning_rows:
            if row['category'] == 'Market Rules':
                quiz_note = row['description']
        exam = unseen_test + [[quiz_note, 'Market Rules', 'chicago', 'en']]
        with tempfile.TemporaryDirectory() as folder:
            output = run_pipeline(folder, exam)
        self.assertIn('1 notes left out because they look like an exam note', output)
        self.assertIn('0 problems found', output)


if __name__ == '__main__':
    unittest.main()
