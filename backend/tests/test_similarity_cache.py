from app.ml.similarity import Index, cached_index


def test_empty_vocabulary_returns_zero_scores():
    index = Index([("the", "and")])
    assert index.scores("placeholder").tolist() == [0.0]


def test_cache_reuses_only_identical_documents():
    documents = [("example issue", "description")]
    assert cached_index(documents) is cached_index(documents)
    assert cached_index(documents) is not cached_index([("changed issue", "description")])
