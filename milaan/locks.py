"""Locks shared by the whole process."""
import threading

PDF = threading.Lock()   # pdfium must not be used by two threads at once
