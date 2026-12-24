"""Readings of pages -> papers with proved figures. No model is used here; the same input always gives the same output.
view.py     one page: tables with every look in its box, lines of writing, labels with their values
sort.py     which pages belong together, what kind of paper it is, who wrote it
rows.py     tables -> rows of named figures
prove.py    sums on the paper, percentages, and the same thing said on a second paper
"""
from .papers import assemble

__all__ = ["assemble"]
