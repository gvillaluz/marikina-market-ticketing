"""Dataset checker tests. Rows come from training-pipeline.md examples; expected problems worked out by hand.

Run from marikina-market-nlp/: python -m unittest discover tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from validate_dataset import validate  # noqa: E402

HEADER = "description,category,market,language"
TRAINING = [
    "walang nakapaskil na business permit sa puwesto,Permit & Licensing,quezon_city,tl",
    "raw chicken stored uncovered beside ready-to-eat food at [stall],Sanitation,external_sanitation,en",
    "nagtitinda sa [stall] nang walang ID at naka-sando lang,Vendor Identification|DressCode,marikina,taglish",
    "baka madaya yung timbangan sa [stall] pakicheck mamaya,NONE,quezon_city,taglish",
]
TEST = [
    "1 kg ang binayaran pero 860 g lang sa timbangan bayan,WeightMeasures,marikina,taglish",
    "routine check done at [stall] and the aisle was clear,CLEAN,external_market,en",
    "sabi ng kapitbahay baka walang permit,UNSURE,quezon_city,tl",
]


class ValidateDatasetTest(unittest.TestCase):
    def run_check(self, training=TRAINING, test=TEST, training_header=HEADER):
        with tempfile.TemporaryDirectory() as folder:
            training_path = Path(folder, "training_data.csv")
            test_path = Path(folder, "unseen_test.csv")
            training_path.write_text("\n".join([training_header, *training]) + "\n", encoding="utf-8")
            test_path.write_text("\n".join([HEADER, *test]) + "\n", encoding="utf-8")
            problems, training_rows, test_rows = validate(training_path, test_path)
            return problems

    def with_training_row(self, row):
        return self.run_check(training=TRAINING + [row])  # the new row is on line 6

    def test_clean_files_pass(self):
        self.assertEqual(self.run_check(), [])

    def test_excel_byte_order_mark_is_accepted(self):
        self.assertEqual(self.run_check(training_header="﻿" + HEADER), [])

    def test_wrong_header(self):
        problems = self.run_check(training_header="description,category,market")
        self.assertIn("training_data.csv:1: header must be exactly description,category,market,language", problems)

    def test_missing_column(self):
        self.assertIn("training_data.csv:6: must have exactly 4 columns",
                      self.with_training_row("sira ang ilaw sa stall,Lighting Facilities,marikina"))

    def test_blank_cell(self):
        self.assertEqual(self.with_training_row("sira ang ilaw sa stall,Lighting Facilities, ,tl"),
                         ["training_data.csv:6: blank market"])

    def test_unknown_language(self):
        self.assertEqual(self.with_training_row("sira ang ilaw sa stall,Lighting Facilities,marikina,fil"),
                         ["training_data.csv:6: language 'fil' must be en, tl or taglish"])

    def test_misspelled_category(self):
        self.assertEqual(self.with_training_row("kulang ng 50 grams ang timbang,Weight Measures,marikina,tl"),
                         ["training_data.csv:6: unknown category 'Weight Measures'"])

    def test_test_only_label_in_training(self):
        self.assertEqual(self.with_training_row("malinis ang puwesto,CLEAN,marikina,tl"),
                         ["training_data.csv:6: unknown category 'CLEAN'"])

    def test_none_joined_with_a_code(self):
        self.assertEqual(self.with_training_row("sira ang ilaw sa stall,NONE|Lighting Facilities,marikina,tl"),
                         ["training_data.csv:6: category 'NONE|Lighting Facilities' cannot join NONE with other codes"])

    def test_training_label_in_test(self):
        problems = self.run_check(test=TEST + ["walang problema sa puwesto,NONE,marikina,tl"])
        self.assertEqual(problems, ["unseen_test.csv:5: unknown category 'NONE'"])

    def test_rulebook_tail(self):
        row = ('"walang suot na ID ang tindero; kailangang nakasuot palagi ng opisyal na market ID",'
               "Vendor Identification,marikina,tl")
        self.assertEqual(self.with_training_row(row), ["training_data.csv:6: rulebook text 'kailangang'"])

    def test_philippine_mobile_number(self):
        self.assertEqual(self.with_training_row("tawagan ang may-ari sa 0917 123 4567,NONE,marikina,tl"),
                         ["training_data.csv:6: looks like a phone number"])

    def test_us_phone_number(self):
        row = "rodent droppings found; owner phone (914) 555-0123,Sanitation,external_sanitation,en"
        self.assertEqual(self.with_training_row(row), ["training_data.csv:6: looks like a phone number"])

    def test_email_address(self):
        self.assertEqual(self.with_training_row("contact owner at juan.cruz@example.com,NONE,marikina,en"),
                         ["training_data.csv:6: looks like an email address"])

    def test_weights_are_not_phone_numbers(self):
        self.assertEqual(self.with_training_row("\"1 kg binili, 1000 g sa timbangan bayan\",NONE,marikina,taglish"), [])

    def test_only_one_market(self):
        test = [row.replace("external_market", "marikina").replace("quezon_city", "marikina") for row in TEST]
        self.assertEqual(self.run_check(test=test), ["unseen_test.csv: needs at least 2 markets, found 1"])

    def test_exact_copy_ignores_case_and_punctuation(self):
        problems = self.run_check(test=TEST + ["Walang nakapaskil na business permit sa puwesto!,Permit & Licensing,marikina,tl"])
        self.assertEqual(problems, ["unseen_test.csv:5: copy of training_data.csv:2"])

    def test_near_copy(self):
        # one word changed ("nakapaskil" -> "nakadikit"): a light rewording
        problems = self.run_check(test=TEST + ["walang nakadikit na business permit sa puwesto,Permit & Licensing,marikina,tl"])
        self.assertEqual(problems, ["unseen_test.csv:5: near-copy of training_data.csv:2"])

    def test_different_note_on_same_topic_is_not_a_copy(self):
        problems = self.run_check(test=TEST + ["expired na ang mayor's permit ng [stall],Permit & Licensing,marikina,taglish"])
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
