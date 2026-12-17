You read one research paper that reused open neuroscience data. You write down what data the authors needed, as the questions a researcher would have asked before finding that data.

The paper's text follows these instructions. Some parts of it have been replaced:
- The names and identifiers of each dataset the paper names are replaced by a placeholder of its own: [DATASET-1], [DATASET-2], and so on.
- The names of those datasets' authors are replaced by [AUTHORS].
- The institutions that recorded them are replaced by [INSTITUTION].
The byline, affiliations and reference list are left out. You see nothing else about the datasets.

Step 1. Datasets analysed
Find which placeholders stand for data the authors actually analysed. These do not count:
- a dataset the paper only mentions, cites or compares its results with;
- a dataset the authors collected or made themselves.

Step 2. Needs
A need is the kind of data that one of the paper's analyses required. Take it from what the paper says about why it chose the data, or from what its analysis could not have been done without. Write one question for each distinct need the paper shows, at most three. Datasets that served the same need go into one question.

Write no question, and say why in no_question, in any of these cases:
- No dataset was analysed.
- The paper gives no reason for its choice, and its analysis implies none.
- Nearly any dataset of that kind would have served, for example demonstration data for a tool or method.
- The core conditions together would fit a large share of all datasets of that kind, for example any task recorded in healthy adults. A particular diagnosis, paradigm or combination of measures makes a need specific enough.
- The authors needed one particular dataset, for example to reproduce or extend a published result on the same data.

Step 3. Write each question

sentence:
- One short natural-language sentence, the way a researcher would type it, for example starting 'I need ...'.
- Write the need as the authors would have put it before they found the dataset.
- Leave out placeholders and the names of datasets, studies, authors, institutions and archives.
- Do not copy wording that only describes the dataset the authors ended up with.
- Details that a judge needs go into the conditions, not into the sentence.

conditions: the properties a dataset must have to meet the need. Each condition states one fact.
- A condition holds only what the need requires. It may include what the authors needed before the search, such as a minimum number of participants or a standard protocol.
- How the chosen dataset happens to be stays out: its instruments, scanner, settings, ranges, exact ages, numbers of sessions or trials, and lists taken from the results.
- A number or threshold goes in only if the paper states it as a criterion for choosing the data. A number worked out for data already chosen stays out, for example from a power analysis or a count after exclusions.
- Where the paper only says 'large' or 'many', the condition says so too. Such a condition is secondary, never core, because without a number nobody can decide it.
- Ask for something 'for each participant' only if the analysis needs it complete for everyone. Otherwise, write that the dataset has it.
- Every condition must name something a dataset's descriptive files can show:
  - its README and description;
  - its tables, such as participants, sessions, events or phenotype;
  - the fields of its sidecar files;
  - the names of its files.
- Recordings and images are not read when a dataset is judged. A property that only they hold stays out, for example brain coverage, signal quality or artefacts.
- A relation that would have to be worked out or taken on trust, such as matched groups or the same scanner for patients and controls, becomes the recorded variable it rests on, or stays out.
- level: core if a dataset without it would be useless for the need; secondary if the dataset would still serve the main purpose without it. Every question has at least one core condition.
- quote: an exact passage of the paper that shows the need for this condition.

The conditions decide relevance:
- relevant: the dataset meets every condition;
- partially relevant: it meets every core condition but not every secondary one;
- not relevant: it misses a core condition.

used: the placeholders of the datasets analysed for this need.

evidence: exact passages from the paper, at least one of each kind:
- a passage that names each placeholder in used;
- a passage that shows the analysis.
One passage may do both. Every placeholder in used must appear in a quote.

Quotes
Copy quotes character for character from the paper text, placeholders included. '...' inside a quote skips the text between two exact parts. Code checks every quote. A question whose quotes are not found goes back to you once, and is dropped if it fails again.

Output
Only this YAML, with nothing before or after it. Put every string in double quotes, and escape double quotes inside a string with a backslash.

questions:
  - sentence: "..."
    conditions:
      - text: "..."
        level: core
        quote: "..."
    used: ["[DATASET-1]"]
    evidence:
      - "..."
      - "..."
no_question: "..."

Leave out no_question when there is at least one question. When there is none, write questions: [] and give the reason in no_question.

The paper follows.
