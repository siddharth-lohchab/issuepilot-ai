# Interview notes

## 30-second summary

IssuePilot imports a GitHub repository's issues, classifies them with a model trained on 1,500 labelled issues, estimates priority with explainable rules, ranks potential duplicates and answers questions from resolved issues with citations.

## Questions to expect

**What is TF-IDF?** It weighs a word highly when it is frequent in one document and rare across documents.

**Why Logistic Regression?** It had the best cross-validation macro-F1 (0.770 against 0.757 for Linear SVM) and gives probabilities. The gap is within one fold's standard deviation, so call it a narrow win.

**Why macro-F1?** It averages F1 over classes equally.

**How did you avoid leakage?** The model was chosen on training folds only, and test rows matching training text were removed. The vectorizer is inside the pipeline, so each fold fits its own vocabulary.

**Biggest weakness?** On an unseen repository macro-F1 falls to 0.46 to 0.67. The model partly learns project-specific words and issue templates.

**Is priority machine learning?** No. There is no trustworthy label, so inventing one would give meaningless accuracy.

**What is cosine similarity?** The angle between two text vectors. TF-IDF matches wording; sentence embeddings also match meaning.

**What is RAG?** Retrieve relevant documents first, then have the model answer from them. It reduces invented answers but does not prevent them.

**What would you do next?** Label duplicate pairs and measure precision at k, try sentence embeddings and a transformer classifier, and compare them on the same splits.

## Files to read first

1. `ml/train.py`
2. `backend/app/services/sync.py`
3. `backend/app/ml/similarity.py`
4. `backend/app/services/assistant.py`
5. `backend/app/api/routes.py`
