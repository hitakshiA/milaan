"""What Milaan costs an office a month, hours without work included. usage: python results/cost.py
Measured by us: the seconds for one bill file of 43 pages, and the time a stopped machine needs until it reads. Prices: the list prices of Amazon for a rented machine with this card, taken from its price service on 25 December 2026.
"kept on": one machine for everything, running through all office hours whether there is work or not. This is what ./milaan.sh setup makes, and what we measured.
"in one go": the reader has a machine of its own, which is started once a working day, reads what has come in and is stopped again; a small machine without a card shows the screens in office hours. deploy/aws is laid out like this. The times are measured, the arrangement as a whole has not been run."""
from __future__ import annotations
import json

RUPEES = 92.906                                               # for a dollar: reference rate of the Reserve Bank of India, 23 December 2026
PAGES, START = 43, 210                                        # pages of the file; seconds from a stopped machine to the first page read
CARDS = {"L4, 24 GB, reader in 4 bits": {"seconds": 2806, "Mumbai": 1.1739, "Virginia": .9776}, "RTX PRO 6000, 96 GB, reader in 8 bits": {"seconds": 340, "Mumbai": 5.49303, "Virginia": 3.36312}, "RTX PRO 6000, 96 GB, reader in 16 bits": {"seconds": 442, "Mumbai": 5.49303, "Virginia": 3.36312}}
DAYS, HOURS, DISK = 26, 9, 100 * .0912                        # working days a month, office hours a day, dollars a month for 100 GB of disk in Mumbai (the reader and the papers stay on it while the machine is stopped)
SCREENS = {"Mumbai": .0448, "Virginia": .0416}                 # dollars an hour for a small machine without a card, t3.medium
BILLS = (20, 100, 300)


def office(place: str = "Mumbai") -> dict:
    """{card: {bills a month: {way: rupees a month, rupees a bill, share of the paid hours in which the card reads}}}. None: the card can't read that many in its hours."""
    out = {}
    for name, c in CARDS.items():
        for n in BILLS:
            work = n * c["seconds"] / 3600; ways = {"kept on": DAYS * HOURS, "in one go": work + min(DAYS, n) * START / 3600}
            for w, h in ways.items():
                month = (h * c[place] + DISK + (DAYS * HOURS * SCREENS[place] if w == "in one go" else 0)) * RUPEES; out.setdefault(name, {}).setdefault(str(n), {})[w] = None if work > DAYS * HOURS else {"hours": round(h, 1), "rupees_a_month": round(month), "rupees_a_bill": round(month / n), "busy": round(work / h, 3)}
    return out


def page(place: str = "Mumbai") -> dict:
    """Rupees for 1,000 pages when the card is never idle: the lower limit, which no office reaches."""
    return {n: round(1000 / PAGES * c["seconds"] / 3600 * c[place] * RUPEES) for n, c in CARDS.items()}


if __name__ == "__main__": print(json.dumps({"office": {p: office(p) for p in ("Mumbai", "Virginia")}, "never_idle_1000_pages": {p: page(p) for p in ("Mumbai", "Virginia")}}, indent=1))
