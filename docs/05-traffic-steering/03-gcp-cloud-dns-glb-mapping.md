# GCP Cloud DNS and Load Balancing Mapping

Maps `gcp-cloud-dns-glb` route manifests to compiled `.tfvars.json` files in `generated/gcp-cloud-dns-glb/`.

## Operational Notes

- Source manifests live under `routes/*.yaml` and follow `schema/traffic_route.schema.json`.
- Default thresholds are defined in `config/steering_defaults.json`.
- Run `PYTHONPATH=src python3 -m glbctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after modifying route definitions.
