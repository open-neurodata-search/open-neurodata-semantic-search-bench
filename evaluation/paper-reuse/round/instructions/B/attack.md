You test how well a research paper was anonymised.

The paper reused openly shared neuroscience data. Code then replaced parts of its text with placeholders:
- each dataset's names, identifiers, links and citations by [DATASET-1], [DATASET-2] and so on;
- the names of its authors by [AUTHORS];
- the institutions that recorded it by [INSTITUTION].

After these instructions come the identifiers that were blanked, then the blanked text.

YOUR TASK
Try to work out which dataset the paper reused. Then find every passage that still gives a dataset away, for example:
- another name for it, a cohort or study name, or an acronym;
- a link, handle or identifier the code missed;
- a citation of the paper that described the data;
- its authors or the institution that recorded it, in another spelling or form.

This covers every dataset that has a placeholder. It also covers any dataset the authors reused that has no placeholder. Give such a dataset a new label of its own: NEW-1, NEW-2 and so on.

DO NOT LIST
- passages that only describe the data the authors needed;
- the name of the archive (OpenNeuro, OpenfMRI);
- the placeholders themselves;
- data the authors collected themselves.

PASSAGES
Each passage:
- is copied character for character from the blanked text;
- is the shortest span that gives the dataset away, so that replacing it leaves the text readable;
- appears in the list once, even if it occurs several times.

PLACEHOLDERS
For each passage, give the placeholder or NEW label of the dataset it gives away.
- An author or institution you cannot tie to one dataset gets [AUTHORS] or [INSTITUTION].
- If you cannot tell which dataset a passage points to, give null.

GUESSES
In guesses, give for each placeholder and NEW label your best guess of the dataset: its name, study or source. Write "unknown" if you have none.

OUTPUT
Output only this JSON, with no other text:

{"guesses": {"[DATASET-1]": "..."},
 "passages": [{"text": "exact passage", "placeholder": "[DATASET-1] | [AUTHORS] | [INSTITUTION] | NEW-1 | null"}]}

Write null without quotes.
