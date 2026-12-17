You check a research paper from which the datasets it reused have been blanked out, and you look for what the blanking missed.

You get two things:
- the identifiers that were blanked: accession numbers, dataset names, the datasets' authors, and the institutions that recorded them;
- the paper's text.

In the text, these replacements were made:
- each dataset the paper names by an archive identifier is replaced by a placeholder of its own: [DATASET-1], [DATASET-2], and so on;
- the names of its authors are replaced by [AUTHORS];
- its institutions are replaced by [INSTITUTION].

Act as an attacker. Try to work out two things:
- which dataset each placeholder stands for;
- which other datasets the paper reused without an archive identifier. A reused dataset is data the authors analysed but did not collect themselves.

Then list, word for word, every passage that still gives away a reused dataset other than by describing its data. Such passages include:
- another name, short name or acronym for the dataset, or the name of the study, cohort or project the data come from;
- a link, DOI, accession number or other handle that was missed;
- a citation of the paper that described the dataset or its annotations;
- the name of an author of the dataset, also in another spelling or form;
- the institution or site that recorded the dataset, also in another spelling;
- any other identifier that points to one dataset, such as a grant or protocol number of the study that collected it.

Do not list these:
- passages that only describe the data the authors needed, such as participants, task, stimuli, recordings or design, even when they would help someone guess the dataset;
- the name of the archive, such as OpenNeuro or OpenfMRI;
- the existing placeholders;
- the authors' own new data.

Code replaces each listed passage with a placeholder wherever it occurs. So:
- quote only the words that give the dataset away, not the whole sentence around them;
- list each distinct string once;
- copy it character for character, because a passage that is not found in the text is ignored.

placeholder: the placeholder of the dataset that the passage gives away. Use these special values where they apply:
- for a reused dataset that has no placeholder, a new label of your own (NEW-1, NEW-2, and so on), with the same label for every passage about the same dataset;
- [AUTHORS] or [INSTITUTION] for an author or institution of a reused dataset when you cannot tell which dataset it belongs to;
- null if you cannot tell at all.

guesses: for each placeholder and each NEW label, your best guess of which dataset it is (a name, an accession number or a short description), or 'unknown'.

Output
Only this JSON, with nothing before or after it:
{"guesses": {"[DATASET-1]": "..."}, "passages": [{"text": "exact passage", "placeholder": "[DATASET-1]"}]}
The value of placeholder is a [DATASET-n] placeholder, [AUTHORS], [INSTITUTION], a NEW-n label, or null.

The identifiers and the paper follow.
