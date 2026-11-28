# Contributing

1. Add or update route YAML files under `routes/*.yaml`.
2. Run `PYTHONPATH=src python3 -m glbctl.cli validate` and `PYTHONPATH=src python3 -m glbctl.cli compile`.
3. Run `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a PR.
