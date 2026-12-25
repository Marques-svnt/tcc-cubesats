# Regenerates every macro file from truth.json, then runs the document-sync tests.
# truth.json itself is not rebuilt here: `python -m scripts.build_truth_json` needs the finished C18/FEA artifacts.
PY := .venv/bin/python
EXPORTS := export_fuv_macros export_artigo_I_artifacts export_eaai_artifacts export_springer_brief_artifacts

.PHONY: check exports eaai-submission lint test
exports:
	for m in $(EXPORTS); do $(PY) -m scripts.$$m || exit 1; done

lint:
	ruff check src tests
	ruff format --check src tests

test:
	.venv/bin/pytest -q

check: exports
	.venv/bin/pytest tests/test_truth_json.py tests/test_fuv_macros.py tests/test_artigo_I_artifacts.py \
		tests/test_eaai_artifacts.py tests/test_springer_brief_artifacts.py -q

# Title page, anonymous manuscript and highlights of the EAAI submission (sources: Entregas-finais/.../03-Engineering-Applications-of-AI-Elsevier/main.tex)
eaai-submission:
	$(PY) -m scripts.build_eaai_submission
