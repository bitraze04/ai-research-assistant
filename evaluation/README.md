# Retrieval evaluation

Measures how often search finds the passage that answers a question, for each
search strategy. Run from the repository root (it uses `DATABASE_URL`; the
temporary account it creates is deleted afterwards):

    python scripts/evaluate_retrieval.py            # vector, keyword, hybrid
    python scripts/evaluate_retrieval.py --rerank   # also hybrid + reranking

- `corpus/`: excerpts from public-domain works: the United States
  Constitution, *The Art of War* (Giles translation, 1910), *On the Origin of
  Species* (1859) and *The Chemical History of a Candle* (1861).
- `questions.json`: each question has a phrase that only a correct passage
  contains, so the labels stay valid when chunk sizes change. `paraphrase`
  questions avoid the text's own wording; `keyword` questions use it.

**recall@k** is the share of questions with a correct passage in the top k.
**MRR** averages 1/rank of the first correct passage (1.0 = always first).

# Answer evaluation

Asks the assistant 30 questions the way a user would, and scores its answers.
It uses `DATABASE_URL` and your LLM settings, and **spends LLM tokens**:

    python scripts/evaluate_answers.py --limit 3        # a quick, cheap try
    python scripts/evaluate_answers.py                  # the rest
    python scripts/evaluate_answers.py --save-baseline  # and keep the scores to compare with
    python scripts/evaluate_answers.py --check-judge    # is the judge itself reliable?

If the provider's limit is reached, run the same command later to continue.
Only questions in both runs are compared with the baseline.
Answers and reasons are saved in `results/latest.json` (not committed).

`answer_cases.json` has three kinds of question: `document` (the corpus answers
it), `missing` (it doesn't, so the assistant should say so) and `calculation`.

| Check | Passes when | Decided by |
|---|---|---|
| `answered` | the assistant replied instead of failing with an error | code |
| `searched`, `used_calculator` | the right tool was used | code |
| `found_evidence` | a passage with the answer reached the model | code |
| `cited_source` | the right document is cited | code |
| `has_facts` | the answer contains the key facts | code |
| `correct` | it matches the reference answer | LLM judge |
| `grounded` | the passages support every claim (skipped if there were none) | LLM judge |
| `declined` | it says the documents don't contain the answer | LLM judge |

`judge_cases.json` holds answers graded by hand, to test the judge. By default
the judge is the same model as the assistant, which can make it lenient towards
its own answers; choose another with `--judge-model`.
