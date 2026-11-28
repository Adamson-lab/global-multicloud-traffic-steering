# Unit Test Strategy

Covers `validate_route`, `parse_route_yaml`, `compile_routes`, `SteeringAuditChain`, and `run_doctor` in `tests/test_glbctl.py`.

## Operational Notes

- Source manifests live under `routes/*.yaml` and follow `schema/traffic_route.schema.json`.
- Default thresholds are defined in `config/steering_defaults.json`.
- Run `PYTHONPATH=src python3 -m glbctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after modifying route definitions.
