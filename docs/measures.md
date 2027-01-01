# Seven ways to compare the code

Written by `python -m tests.test_simpler table`. How many agents does each measure find, in all tests together? The last column says how many times as much code two modules of the same agent have in common in `parallel`: in the three open lists, in the first and in the second sealed list. Only the first line had pass marks. Pieces of 8 and 20 words were tried on the open lists before the sealed tests, the other lines during and after the last test. "All": modules of different agents have nothing in common. "Nothing": no two modules have.

| Agents found by | `parallel` | `queue` | `notes` | `base` | `solo` | times as much in `parallel` |
| --- | --- | --- | --- | --- | --- | --- |
| this measure: pieces of 12 words | 82 of 126 | 8 of 72 | 15 of 36 | 12 of 72 | 4 of 126 | 2.6, 2.6, 5.2 |
| the same with pieces of 8 words | 88 of 126 | 8 of 72 | 12 of 36 | 17 of 72 | 2.5 of 126 | 2.0, 1.9, 3.4 |
| the same with pieces of 20 words | 75.1 of 126 | 5.5 of 72 | 13.5 of 36 | 8.7 of 72 | 5.1 of 126 | 7.0, 4.9, 10.4 |
| only helpers that both modules import | 46.8 of 126 | 3.9 of 72 | 7.9 of 36 | 2.1 of 72 | 4.4 of 126 | all, nothing, all |
| same text: 50 words in a row | 27 of 126 | 5 of 72 | 7.3 of 36 | 5 of 72 | 4.4 of 126 | 34.0, 102.6, 12.1 |
| same text: 12 words in a row | 83.5 of 126 | 6 of 72 | 16 of 36 | 28 of 72 | 1.5 of 126 | 2.8, 3.7, 7.1 |
| same text: 12 words in a row, also in the files that a module imports | 105 of 126 | 6 of 72 | 18 of 36 | 25 of 72 | 2.1 of 126 | 3.7, 3.7, 14.9 |
| guessing | 4.5 | 2.6 | 1.3 | 2.6 | 4.5 | 1.0 |
