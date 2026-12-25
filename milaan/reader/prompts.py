"""The instructions Patram gets. A release names them by their hash."""
PAGE = "Extract all text from this page."
CELL = ("Read the handwritten number in the middle of this cell exactly as it is written, digit by digit, even if it looks like a mistake. "
        "Write ? for a digit that cannot be seen. If there is no number, reply EMPTY.")
UPSIDE_DOWN = "Is this page upside down? Answer yes or no."
PRIVATE = "Is this a picture of a bank cheque, a bank passbook or an identity card such as a PAN card, Aadhaar card, voter card, driving licence or passport? Answer yes or no."
POINT = "Point to {}."
BY_HAND = "Is this number written by hand? Answer yes or no."
FACTS = ('List every labelled detail of this document as JSON: {"document": "", "details": [{"label": "", "value": ""}]}. Copy labels and values exactly as they are printed or written. '
         'If a value can not be read, write "unclear". Leave out the rows of tables.')
