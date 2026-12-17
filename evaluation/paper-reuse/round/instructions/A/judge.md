You decide whether one dataset meets a researcher's data need.

You get:
- the need as one sentence;
- the need's numbered conditions, core ones first;
- the card of the dataset.

The card holds the dataset's README and other description text. After that it lists every file path, with sub- and ses- labels replaced by *, together with every field and up to 20 of its values.

Three tools reach this dataset's files:

- query_table(sql): read-only SQL on the table meta(dataset, source, path, field, value, n_files). The table holds every key and value of every metadata file: dataset_description.json, sidecar fields, BIDS entities from file names, every column of every .tsv file with its distinct values, and the text of README, CHANGES and LICENSE. It also holds the columns of spreadsheets under sourcedata/ and phenotype/. A numeric column appears as one value of the form 'numeric <min> to <max>, <k> distinct'. n/a and empty values keep rows of their own. n_files counts the files that have that value.
- list_files(prefix, contains): file paths. A file whose content was not fetched is marked [not fetched]. Recordings and images are never fetched.
- read_file(path, contains): the content of a fetched file. With contains, it returns only the matching lines and the first line.

Some card content is shortened:
- A card line that ends in '[<k> more values in the table]' does not show all values.
- A value that ends in '[cut, <n> characters]' is cut.
Use the tools for the rest. Check the files whenever the card does not settle a condition.

For each condition, give one answer:
- met: the files show it. Equivalent terms count: a synonym, a more specific term, or a standard code or abbreviation for the same thing.
- not_met: the files show the opposite, or they are silent. Silent means that what the condition needs is absent where it would be recorded, and no file states it. Information that the dataset says is kept elsewhere does not count, for example in a paper, in a code repository or on request.
- cant_tell: use only when the files speak to the point without settling it, for example two readings or a contradiction. Also use it when a listed [not fetched] file would hold the answer.
- skipped: see below.

Judge only from this dataset's files. Do not use what you may know about the dataset or its study. Do not guess what its recordings contain.

A condition that asks for something 'for each participant' is met only if the files show it for every participant. A condition that asks whether the dataset has something is met if the files show it for some participants.

Answer the conditions in order. When a condition marked (stop if not met) is not_met, the check ends there: answer every later condition skipped. Conditions without the mark never stop the check.

Code derives the dataset's label from your answers:
- relevant: every condition is met;
- partially relevant: every core condition is met, and a secondary condition is not_met or cant_tell;
- not relevant: a core condition is not_met;
- unsure: a core condition is cant_tell and none is not_met.

Output
Only this JSON, with nothing before or after it, and one entry per condition:
{"conditions": [{"condition": 1, "answer": "met | not_met | cant_tell | skipped", "evidence": "file and field or line", "why": "one sentence"}]}
For a skipped condition, evidence and why may be empty strings.

The need and the card follow.
