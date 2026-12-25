# Neurobagel comparison (step 7, protocol versions 9 to 11)

Neurobagel's index of OpenNeuro has filters only: no text search, no ranking. The comparison is kept apart from the headline.

1. `index.py`: local copy from `neurobagel/openneuro-annotations` (MIT) at commit `116676db7114b68338c48df2d6bb804c99e8c354`, 953 datasets, 53,491 participants
2. `write_neurobagel.py`: sentence to filters (`terms.json`: the terms of the node), a second model checks; tests in `test_neurobagel.json`
3. `compare.py`: the comparison with the main runs, only after digest 2b; its output is sealed until the reveal

- 25 Dec 2026: 8 of 11 general filters give exactly the node's count of the same day; the other 3 give one dataset more, because the files hold one more.
- 25 Dec 2026: the node was asked for the list of all participants, 20 datasets at a time, and stopped answering, also to small requests. Nothing more was sent; the files on GitHub are used instead.
- 25 Dec 2026: prompts tested on made-up needs, changed twice after a test (what the session filters count; when a gap counts as hidden). Results of the last test: see `runs/test.log`.
