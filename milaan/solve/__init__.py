"""The solver: works out what is WRITTEN on the paper from many imperfect readings, using the paper's own sums as witnesses.
figures.py  readings of one box -> likely figures, with an honest share for "none of these"
rows.py     one row: number x length x breadth x depth = quantity, and the ways a clerk gets it wrong
chain.py    rows -> page total -> carried forward -> next page, all solved together
accept.py   which figures may be used without a person, the named proof for each, and what to ask next
"""
