PYTHON ?= python

.PHONY: stage1
stage1:
	$(PYTHON) work/src/run_stage1.py

.PHONY: stage1p5
stage1p5:
	$(PYTHON) work/src/run_stage1p5.py

.PHONY: stage2
stage2:
	$(PYTHON) work/src/run_stage2.py

.PHONY: stage2p5
stage2p5:
	$(PYTHON) work/src/run_stage2p5.py

.PHONY: stage3
stage3:
	$(PYTHON) work/tests/test_stage3_metrics.py
	$(PYTHON) work/src/run_stage3.py
	$(PYTHON) work/src/stage3_smoke.py full
	$(PYTHON) work/src/stage3_matched.py
	$(PYTHON) work/src/stage3_wine_f1.py run
	$(PYTHON) work/src/stage3_wine_contrast.py
	$(PYTHON) work/src/stage3_wine_figures.py
