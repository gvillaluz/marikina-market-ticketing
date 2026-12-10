import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from predict import check_weights, classify, cut_note


class CutNoteTest(unittest.TestCase):
    def test_semicolon_cuts_and_whole_note_comes_first(self):
        self.assertEqual(cut_note('Walang ID ang tindero; nakaharang ang mga sako sa aisle.'), [
            'walang id ang tindero. nakaharang ang mga sako sa aisle.',
            'walang id ang tindero.',
            'nakaharang ang mga sako sa aisle.',
        ])

    def test_short_note_is_only_cleaned(self):
        self.assertEqual(cut_note('  Sobrang   DUMI ng puwesto '), ['sobrang dumi ng puwesto'])

    def test_decimal_is_not_cut(self):
        self.assertEqual(cut_note('1 kg binili pero 0.85 kg lang sa timbangan bayan'),
                         ['1 kg binili pero 0.85 kg lang sa timbangan bayan'])

    def test_short_forms_are_not_cut(self):
        self.assertEqual(cut_note('Delivery van parked on J.P. Rizal St. beside the gate'),
                         ['delivery van parked on j.p. rizal st. beside the gate'])

    def test_stall_number_is_hidden(self):
        self.assertEqual(cut_note('Stall C-22: walang ID'), ['[stall]: walang id'])

    def test_slash_tapos_new_line_numbers_and_in_addition_all_cut(self):
        notes = [
            'walang ID / naka-sando',
            'walang ID, tapos naka-sando',
            'walang ID\nnaka-sando',
            '(1) walang ID (2) naka-sando',
            'Walang ID. In addition, naka-sando',
        ]
        for note in notes:
            self.assertEqual(cut_note(note), ['walang id. naka-sando', 'walang id.', 'naka-sando'], note)


class CheckWeightsTest(unittest.TestCase):
    def test_less_than_sold_is_short(self):
        self.assertEqual(check_weights('1 kg ang binayaran pero 850 g lang sa timbangan bayan'), 'short')

    def test_same_or_more_is_not_short(self):
        self.assertEqual(check_weights('1 kg binili, 1000 g sa timbangan bayan'), 'not short')
        self.assertEqual(check_weights('2 kilos binili, 2.1 kg sa timbangan bayan'), 'not short')

    def test_decimal_kilo_equal_to_grams_is_not_short(self):
        self.assertEqual(check_weights('1005 g binili, 1.005 kg sa timbangan bayan'), 'not short')
        self.assertEqual(check_weights('2.007 kg binili, 2007 g sa timbangan bayan'), 'not short')

    def test_whole_and_half_kilo_is_one_and_a_half(self):
        self.assertEqual(check_weights('1 and 1/2 kilos binili, 1.5 kg sa timbangan bayan'), 'not short')
        self.assertEqual(check_weights('1 and 1/2 kilos binili, 1.2 kg sa timbangan bayan'), 'short')

    def test_whole_at_half_kilo_equal_to_grams_is_not_short(self):
        self.assertEqual(check_weights('1 at 1/2 kilo binili, 1500 g sa timbangan bayan'), 'not short')
        self.assertEqual(check_weights('1 at 1/2 kilo binili, 1200 g sa timbangan bayan'), 'short')

    def test_half_kilo_alone_is_500_grams(self):
        self.assertEqual(check_weights('1/2 kilo binili, 500 g sa timbangan bayan'), 'not short')

    def test_quarter_kilo_alone_is_250_grams(self):
        self.assertEqual(check_weights('1/4 kilo binili, 250 g sa timbangan bayan'), 'not short')

    def test_fraction_on_the_measured_side_is_read(self):
        self.assertEqual(check_weights('2 kg binili, 1 1/2 kg lang sa timbangan bayan'), 'short')
        self.assertEqual(check_weights('1.2 kg binili, 1 1/2 kg sa timbangan bayan'), 'not short')

    def test_volume_is_compared(self):
        self.assertEqual(check_weights('1 L ng mantika pero 950 ml lang nang sukatin'), 'short')

    def test_first_two_amounts_are_compared(self):
        note = 'sold as 2 kilos, came out at 1.82 kg on the standard scale; vendor scale read 2.00 kg'
        self.assertEqual(check_weights(note), 'short')
        note = 'sold as 2 kilos, came out at 1820 g on the standard scale; vendor scale read 2.00 kg'
        self.assertEqual(check_weights(note), 'short')

    def test_broken_reference_scale_or_unchecked_tare_is_unproven(self):
        self.assertEqual(check_weights('sira ang timbangan bayan, 1 kg binili 850 g'), 'unproven')
        self.assertEqual(check_weights('tare weight not checked, 1 kg vs 850 g on the reference scale'), 'unproven')

    def test_broken_vendor_scale_is_still_checked(self):
        note = 'sira ang timbangan ng tindero, 1 kg binili pero 850 g sa timbangan bayan'
        self.assertEqual(check_weights(note), 'short')

    def test_nothing_to_compare(self):
        self.assertEqual(check_weights('nakaharang ang 2 kg na sako'), '')
        self.assertEqual(check_weights('2 kg binili sa [stall], tinimbang sa timbangan bayan'), '')
        self.assertEqual(check_weights('2 kg na sako at 1 kg na kahon nakaharang sa daanan'), '')
        self.assertEqual(check_weights('1 kg sold, 900 ml measured on the scale'), '')


# These need the trained model, so run them from marikina-market-nlp/ after train_model.py.
@unittest.skipUnless(Path('models/recommendation-model').exists(), 'train the model first')
class ClassifyTest(unittest.TestCase):
    def test_short_weight_is_flagged(self):
        self.assertIn('WeightMeasures', classify(['1 kg binili, 850 g sa timbangan bayan'])[0])

    def test_correct_weight_is_not_flagged(self):
        self.assertNotIn('WeightMeasures', classify(['1 kg binili, 1000 g sa timbangan bayan'])[0])

    def test_broken_reference_scale_is_not_flagged(self):
        self.assertNotIn('WeightMeasures', classify(['sira ang timbangan bayan, 1 kg binili 850 g'])[0])

    def test_types_from_every_piece_are_kept(self):
        found = classify(['walang ID ang tindero; nakaharang ang mga sako sa aisle.'])[0]
        self.assertIn('Vendor Identification', found)
        self.assertIn('Obstruction', found)


if __name__ == '__main__':
    unittest.main()
