import re
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

join_words = ['in addition', 'bukod dito', 'dagdag pa', 'separately']
short_forms = ['st.', 'no.', 'sec.', 'ave.', 'blk.', 'dr.', 'mr.', 'mrs.', 'ms.']

units = {
    'kg': ['mass', 1000],
    'kilo': ['mass', 1000],
    'kilos': ['mass', 1000],
    'kilogram': ['mass', 1000],
    'kilograms': ['mass', 1000],
    'g': ['mass', 1],
    'gram': ['mass', 1],
    'grams': ['mass', 1],
    'gramo': ['mass', 1],
    'l': ['volume', 1000],
    'liter': ['volume', 1000],
    'liters': ['volume', 1000],
    'litro': ['volume', 1000],
    'ml': ['volume', 1],
}
weighing_words = ['timbang', 'tinimbang', 'weigh', 'scale', 'measured', 'sukat']
reference_scale = r'(timbangan bayan|timbangan ng bayan|reference scale|standard scale)'
broken = r'(sira|broken|faulty|depektibo|not calibrated|uncalibrated|hindi calibrated)'


def cut_note(note):
    # Returns the whole cleaned note first, then its pieces when it has more than one.
    text = ''
    for line in note.lower().splitlines():
        line = line.strip()
        if line == '':
            continue
        if text != '' and not text.endswith(('.', '!', '?', ';')):
            text = text + '.'
        text = text + ' ' + line

    text = text.replace(';', '.')
    text = text.replace(' / ', '. ')
    text = re.sub(r'\s*\(\d+\)', '. ', text)
    text = re.sub(r',? tapos ', '. ', text)
    for words in join_words:
        text = re.sub(r',?\s*\b' + words + r'[,:]', '. ', text)

    # Cutting can leave '. .' or '..' behind: make it one '.'
    text = re.sub(r'\.[\s.]*\.', '. ', text)
    text = ' '.join(text.split())
    text = text.lstrip('. ')
    text = re.sub(r'\b(stall |st\. )?[a-h]-\d{2}\b', '[stall]', text)

    pieces = []
    for sentence in re.split(r'(?<=[.!?])\s+', text):
        if pieces != []:
            last_word = pieces[-1].split()[-1]
            if last_word in short_forms or re.fullmatch(r'([a-z]\.)+', last_word):
                pieces[-1] = pieces[-1] + ' ' + sentence
                continue
        pieces.append(sentence)

    if len(pieces) < 2:
        return [text]
    return [text] + pieces


def check_weights(note):
    # Returns 'unproven', 'short', 'not short', or '' when there is nothing to compare.
    text = ' '.join(note.lower().split())

    if re.search(reference_scale + r'.{0,30}' + broken, text) or re.search(broken + r'.{0,30}' + reference_scale, text):
        return 'unproven'
    if re.search(r'(tare|net weight|drained weight)[^.;]{0,20}\b(not|hindi|di)\b', text):
        return 'unproven'

    # shortcut: lengths (m, cm) are not compared because aisle notes often give distances; add them if cloth or rope notes need it.
    # An amount is a number ('1.5'), a number and a fraction ('1 and 1/2', '1 at 1/2', '1 1/2') or a fraction ('1/2')
    amounts = re.findall(r'(?:(\d+(?:\.\d+)?)\s+(?:(?:and|at)\s+)?)?(\d+(?:\.\d+)?)(?:/([1-9]\d*))?\s*(kilograms?|kilos?|kg|grams?|gramo|g|liters?|litro|ml|l)\b', text)
    if len(amounts) < 2:
        return ''

    has_weighing_word = False
    for word in weighing_words:
        if word in text:
            has_weighing_word = True
    if not has_weighing_word:
        return ''

    # The first amount is what was sold, the second is what was measured.
    values = []
    for whole, number, bottom, unit in amounts[:2]:
        value = float(number)
        # The whole number only counts in front of a fraction, so '1 1/2' is 1.5 but '5 2 kg' stays 2
        if bottom:
            value = value / float(bottom)
            if whole:
                value = value + float(whole)
        values.append(value)

    sold_kind, sold_factor = units[amounts[0][3]]
    measured_kind, measured_factor = units[amounts[1][3]]
    if sold_kind != measured_kind:
        return ''

    sold = round(values[0] * sold_factor, 3)
    measured = round(values[1] * measured_factor, 3)
    if measured < sold:
        return 'short'
    return 'not short'


def classify(descriptions):
    # Returns one set of types per note. A type counts when the model is at least 90% sure (picked from the practice quiz).
    tokenizer = AutoTokenizer.from_pretrained('models/recommendation-model')
    model = AutoModelForSequenceClassification.from_pretrained('models/recommendation-model')
    model.eval()

    found = []
    pieces = []
    owners = []
    for number, description in enumerate(descriptions):
        found.append(set())
        for piece in cut_note(description):
            pieces.append(piece)
            owners.append(number)

    for start in range(0, len(pieces), 64):
        tokens = tokenizer(pieces[start:start + 64], padding=True, truncation=True, max_length=128, return_tensors='pt')
        with torch.no_grad():
            scores = torch.sigmoid(model(**tokens).logits)
        for row, piece_scores in enumerate(scores):
            for column, score in enumerate(piece_scores):
                if score >= 0.9:
                    found[owners[start + row]].add(model.config.id2label[column])

    for number, description in enumerate(descriptions):
        weights = check_weights(description)
        if weights == 'short':
            found[number].add('WeightMeasures')
        if weights == 'not short' or weights == 'unproven':
            found[number].discard('WeightMeasures')
    return found
