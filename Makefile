.PHONY: install test demo
install:
	pip install -r requirements.txt
test:
	python -m pytest
demo:
	bash scripts/demo.sh
