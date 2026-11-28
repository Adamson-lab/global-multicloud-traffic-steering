from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from glbctl.cli import compile_routes, parse_route_yaml, run_validate, validate_route
from ledger.steering_chain import SteeringAuditChain
from scripts.doctor import run_doctor


class TestGlobalMulticloudSteering(unittest.TestCase):
    def test_validate_and_reject_invalid_routes(self) -> None:
        ok, errs = validate_route({
            "route_id": "rt-api-aws-01",
            "hostname": "api.edge.example.net",
            "provider": "aws-global-accelerator",
            "routing_policy": "latency-rtt",
            "weight": 50,
            "ttl_seconds": 30,
            "owner_team": "edge-traffic-aws",
        })
        self.assertTrue(ok, errs)

        bad_ok, bad_errs = validate_route({
            "route_id": "rt-bad",
            "hostname": "invalidhost",
            "provider": "unknown-cloud",
            "routing_policy": "unknown-policy",
            "weight": 250,
            "ttl_seconds": 1,
            "owner_team": "edge",
        })
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 4)

    def test_compile_and_steering_chain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "routes").mkdir()
            (root / "routes" / "sample.yaml").write_text(
                "route_id: rt-sample-01\n"
                "hostname: app.edge.example.net\n"
                "provider: azure-traffic-manager\n"
                "routing_policy: weighted-failover\n"
                "weight: 40\n"
                "ttl_seconds: 20\n"
                "owner_team: edge-az\n",
                encoding="utf-8",
            )
            summary = compile_routes(root)
            self.assertEqual(summary["compiled_count"], 1)
            self.assertTrue(summary["chain_valid"])
            out_path = root / summary["routes"][0]["output"]
            self.assertTrue(out_path.exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_chain_tamper_detection(self) -> None:
        parsed = parse_route_yaml("active: true\nweight: 50\nhost: edge.example.net\n")
        self.assertEqual(parsed, {"active": True, "weight": 50, "host": "edge.example.net"})

        chain = SteeringAuditChain()
        chain.append("init", {"route": "r1"})
        chain.append("update", {"route": "r2"})
        self.assertTrue(chain.verify()[0])

        # Mutate first record hash to verify chain integrity detection.
        chain._items[0] = chain._items[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            event="init",
            payload_json='{"route":"r1"}',
            entry_hash="0" * 64,
        )
        ok, _ = chain.verify()
        self.assertFalse(ok)

    def test_bench_route_validation(self) -> None:
        sample = {
            "route_id": "rt-api-aws-01",
            "hostname": "api.edge.example.net",
            "provider": "aws-global-accelerator",
            "routing_policy": "latency-rtt",
            "weight": 50,
            "ttl_seconds": 30,
            "owner_team": "edge-traffic-aws",
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_route(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_route ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
