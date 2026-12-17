# File formats of the round's agents

The instruction-writing agent gets this file (PROTOCOL.md, Independent instructions and tools). It says
what each agent receives and returns, so that code can read it. It does not say how to decide anything.

## Output of the instruction-writing agent

One JSON object and nothing else:

    {"collect": "...", "judge": "...", "attack": "..."}

Each value is the complete text of one prompt: (a) `collect`, (b) `judge`, (c) `attack`. Code appends the
input after the prompt, as described below. Every prompt must ask for the output format given here.

## (a) collect

Input: the blanked text of one paper. No tools. Output: only this YAML.

    questions:
      - sentence: "the need in one short natural-language sentence"
        conditions:
          - text: "one property a dataset must have"
            level: core | secondary
            quote: "exact quote from the paper that shows the need for it"
        used: ["[DATASET-1]"]
        evidence:
          - "exact quote that names [DATASET-1]"
          - "exact quote that shows the analysis"
    no_question: "reason, if there is no question"

At most three questions. A dataset that meets every condition is relevant; one that meets every core
condition but not every secondary one is partially relevant; one that misses a core condition is not
relevant. Every question has at least one core condition. Quotes are copied character for character;
"..." inside a quote skips text between two exact parts. A placeholder in `used` must appear in a quote.

## (b) judge

Input: the sentence, the numbered conditions (core ones first), and the card of one dataset. Tools, for
this dataset only, through Bash:

    python3 LOOKUP query "SQL"         read-only SQL on table meta(dataset, source, path, field, value, n_files)
    python3 LOOKUP list [path prefix]  file paths; files whose content was not fetched are marked [not fetched]
    python3 LOOKUP read PATH           content of a fetched file

The prompt writes the word LOOKUP where the tool's path goes; code fills it in. Output: only this JSON.

    {"conditions": [{"condition": 1, "answer": "met | not_met | cant_tell | skipped",
                     "evidence": "file and field or line", "why": "one sentence"}]}

Conditions are answered in order. After a condition marked `(stop if not met)` that is `not_met`, the rest
are `skipped`. Conditions without the mark never stop the judge.
Code derives the dataset's label from the answers.

## (c) attack

Input: the identifiers that were blanked, and the blanked text of one paper. No tools. Output: only this JSON.

    {"guesses": {"[DATASET-1]": "..."},
     "passages": [{"text": "exact passage", "placeholder": "[DATASET-1] | [AUTHORS] | [INSTITUTION] | NEW-1 | null"}]}
