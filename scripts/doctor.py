import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "steering_defaults.json"
    schema_path = root / "schema" / "traffic_route.schema.json"
    routes_dir = root / "routes"

    if not cfg_path.exists():
        failures.append("x missing config/steering_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("max_weight_total") != 100:
                failures.append("x max_weight_total must equal 100 in config/steering_defaults.json")
        except Exception as exc:
            failures.append(f"x invalid json in config/steering_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/traffic_route.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/traffic_route.schema.json: {exc}")

    route_files = sorted(routes_dir.glob("*.yaml")) if routes_dir.exists() else []
    if not route_files:
        failures.append("x no route YAML files found in routes/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok steering config, route schema, and {len(route_files)} route files verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
