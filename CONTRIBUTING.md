# Contributing

1. Fork and create a branch.
2. Run `python -m pytest -q` in `backend/` and `npm test && npm run build` in `frontend/`.
3. Add tests for new behaviour.
4. Never commit `.env`, tokens, datasets or model files.
5. Report model changes with cross-validation and test scores from `ml/train.py`.
