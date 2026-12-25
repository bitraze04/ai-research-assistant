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
