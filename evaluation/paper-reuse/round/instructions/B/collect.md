You will read one research paper that reused openly shared neuroscience data. Write down what data its authors needed, as the search they could have run before they found it. Other people will later use what you write to decide whether a dataset in an archive meets that need. They will see only the dataset's descriptive files, never the paper.

The paper's text follows these instructions. Each dataset the paper names has been replaced by a placeholder of its own: [DATASET-1], [DATASET-2] and so on. This covers the dataset's names, identifiers, links and citations. The names of a dataset's authors are replaced by [AUTHORS], and the institutions that recorded it by [INSTITUTION]. Do not try to undo this. Never write a placeholder, a dataset name, an author or an institution into a sentence or a condition.

USED DATASETS
A dataset counts as used for a need only if the authors analysed its data for that need. These do not count:
- a dataset the paper only mentions, cites, recommends or compares its results with;
- a dataset the authors collected or released themselves.

NEEDS
Write one question for each distinct need the paper shows, at most three. If several datasets served the same need, write one question and list all of them in `used`.

Write the need as the authors would have put it before they found the dataset. Base it on what the paper says about why it chose the data, or on what its analysis could not have been done without. It may include what they needed before searching, such as a minimum number of participants or a standard protocol. It must not include details that only describe the dataset they ended up with.

sentence: one short natural-language sentence, the way a researcher would type it into a search box, for example "I need <kind of data> from <whom> ...". Keep the details for the conditions.

CONDITIONS
The conditions say what a dataset must have to meet the need. Each condition:
- States one fact.
- Holds only what the need requires. How the chosen dataset happens to be stays out: its instruments, settings, ranges, exact ages, and lists taken from the results.
- Contains a number or threshold only if the paper states it as a criterion for choosing the data. A number worked out for data already chosen, such as from a power analysis, stays out.
- Says "large" or "many" if that is all the paper says, as a secondary condition. Such a condition is never core.
- Asks for something "for each participant" only if the analysis needs it complete for everyone. Otherwise it says the dataset has it.
- Names something a dataset's descriptive files can show: its README and description, its tables (participants, phenotype, events, scans and the like), the fields of its sidecar files, and the names of its files.

The images and signals themselves are never read when a dataset is judged. So a property that only they hold stays out, such as how much of the brain is covered or signal quality. A relation that would have to be worked out or taken on trust, such as matched groups or the same scanner for patients and controls, becomes the recorded variable it rests on, or stays out.

level:
- core: the analysis could not have been done without it.
- secondary: the main data would still serve without it, with something missing.

Every question needs at least one core condition. A dataset that meets every condition is relevant. One that meets every core condition but not every secondary one is partially relevant. One that misses a core condition is not relevant.

quote: the passage of the paper that shows the need for this condition.

WRITE NO QUESTION, and give the reason, if any of these holds:
- no dataset was analysed;
- every analysed dataset is the authors' own;
- the paper gives no reason for its data and its analysis implies none;
- nearly any dataset of that kind would have served, for example demonstration data for a tool or method;
- the core conditions together fit a large share of all datasets of that kind, for example any task recorded in healthy adults. A particular diagnosis, paradigm or combination of measures makes a need specific enough;
- the authors needed one particular dataset, for example to reproduce a published result on the same data.

USED AND EVIDENCE
`used` lists the placeholders of the datasets analysed for this need. `evidence` holds two quotes: one that names the placeholder, and one that shows the analysis. One passage may do both, and then one quote is enough. Every placeholder in `used` must appear in a quote.

QUOTES
Copy every quote character for character from the text as given, placeholders included. Do not correct or paraphrase anything. Use "..." inside a quote only to skip text between two exact parts. Keep quotes short.

OUTPUT
Output only this YAML, with no other text. Use YAML double-quoted strings, and escape \" and \\ inside them.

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

If there is no question, write instead:

questions: []
no_question: "the reason"

If there is at least one question, leave out no_question.
