# Reading times

One bill file of 43 pages (the school bill, `docs/DATA.md`), read from scratch on 25 December 2026. `results/cost.py` takes its times from these files.

| Files | Card | Reader | Machine |
|---|---|---|---|
| `rtx6000.16bit` | RTX PRO 6000, 96 GB | our copy, 16 bits | Amazon g7e.2xlarge |
| `rtx6000.8bit` | the same | our copy, 8 bits | the same |
| `rtx6000.both.1`, `rtx6000.both.2` | the same | the published copy and ours, 16 bits each, two runs | the same |
| `l4.4bit` | NVIDIA L4, 24 GB | our copy, 4 bits | Amazon g6.2xlarge |

- `.log` is what the run printed: preparing the pages, reading them, checking the bill, and the score against the answer key. The score is the one of that day's code.
- `.pages.jsonl` has one line per page. `at` is the number of seconds from the start until the page was finished, so the largest one is the time for the file. `looks` is the number of readings used, `new` the number of requests sent, `seconds` the time in which the page was in work beside other pages.
- `rtx6000.8bit.answers.json` holds the seconds of 98 questions to two bills of 26 and 29 pages, asked on 26 December 2026 with `results/bench/answers.py`.
- `.gpu.csv` was written about every two seconds: share of the time the card was busy, watts, and on the L4 the memory in use (MiB).

Until 26 December we gave 2,806 s for the L4. That left out the 169 s for preparing the pages, which the times of the other cards include.
