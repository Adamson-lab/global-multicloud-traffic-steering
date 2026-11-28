import argparse
import json
from pathlib import Path
import sys
from typing import Any

from ledger.steering_chain import SteeringAuditChain

ALLOWED_PROVIDERS = {
    "aws-global-accelerator",
    "azure-traffic-manager",
    "gcp-cloud-dns-glb",
}
ALLOWED_POLICIES = {
    "latency-rtt",
    "weighted-failover",
    "geo-proximity",
}
REQUIRED_FIELDS = {
    "route_id",
    "hostname",
    "provider",
    "routing_policy",
    "weight",
    "ttl_seconds",
    "owner_team",
}


def parse_route_yaml(text: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            out[key] = True
        elif val.lower() == "false":
            out[key] = False
        else:
            try:
                out[key] = int(val)
            except ValueError:
                out[key] = val
    return out


def validate_route(route: dict[str, Any]) -> tuple[bool, list[str]]:
    errs: list[str] = []
    missing = sorted(REQUIRED_FIELDS - set(route.keys()))
    if missing:
        errs.append(f"missing required fields: {', '.join(missing)}")
        return False, errs

    extra = sorted(set(route.keys()) - REQUIRED_FIELDS)
    if extra:
        errs.append(f"unexpected fields: {', '.join(extra)}")

    rid = str(route["route_id"])
    if len(rid) < 3:
        errs.append("route_id must be at least 3 characters")

    host = str(route["hostname"])
    if "." not in host or len(host) < 4:
        errs.append("hostname must be a valid DNS name")

    provider = str(route["provider"])
    if provider not in ALLOWED_PROVIDERS:
        errs.append(f"unsupported provider: {provider}")

    policy = str(route["routing_policy"])
    if policy not in ALLOWED_POLICIES:
        errs.append(f"unsupported routing_policy: {policy}")

    weight = route["weight"]
    if type(weight) is not int or weight < 1 or weight > 100:
        errs.append("weight must be an integer between 1 and 100")

    # Keep TTL bounded between 5s and 300s so stale steering weights do not linger during outages.
    ttl = route["ttl_seconds"]
    if type(ttl) is not int or ttl < 5 or ttl > 300:
        errs.append("ttl_seconds must be an integer between 5 and 300")

    return (len(errs) == 0), errs


def load_routes(routes_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    loaded: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(routes_dir.glob("*.yaml")):
        loaded.append((p.stem, parse_route_yaml(p.read_text(encoding="utf-8"))))
    return loaded


def compile_routes(root: Path) -> dict[str, Any]:
    routes_dir = root / "routes"
    gen_dir = root / "generated"
    chain = SteeringAuditChain()
    compiled: list[dict[str, Any]] = []

    for name, route in load_routes(routes_dir):
        ok, errs = validate_route(route)
        if not ok:
            raise ValueError(f"route {name} failed validation: {'; '.join(errs)}")
        provider = route["provider"]
        subdir = {
            "aws-global-accelerator": "aws-global-accelerator",
            "azure-traffic-manager": "azure-traffic-manager",
            "gcp-cloud-dns-glb": "gcp-cloud-dns-glb",
        }[provider]
        target = gen_dir / subdir
        target.mkdir(parents=True, exist_ok=True)
        out_file = target / f"{name}.tfvars.json"
        payload = {
            "route_id": route["route_id"],
            "hostname": route["hostname"],
            "provider": route["provider"],
            "routing_policy": route["routing_policy"],
            "weight": route["weight"],
            "ttl_seconds": route["ttl_seconds"],
            "owner_team": route["owner_team"],
        }
        out_file.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        entry = chain.append("compiled_route", payload)
        compiled.append({
            "name": name,
            "output": str(out_file.relative_to(root)),
            "hash": entry.entry_hash,
        })

    chain_ok, _ = chain.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "routes": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_routes(root / "routes")
    if not items:
        print("x no route manifests found in routes/")
        return 1
    failed = 0
    for name, route in items:
        ok, errs = validate_route(route)
        if ok:
            print(f"ok {name}: {route['hostname']} -> {route['provider']} (weight={route['weight']})")
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="glbctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_routes(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
