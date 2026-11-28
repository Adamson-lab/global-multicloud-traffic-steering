package glb.steering

import rego.v1

default allow := false

allow if {
	input.provider in {"aws-global-accelerator", "azure-traffic-manager", "gcp-cloud-dns-glb"}
	input.routing_policy in {"latency-rtt", "weighted-failover", "geo-proximity"}
	input.weight >= 1
	input.weight <= 100
	input.ttl_seconds >= 5
	input.ttl_seconds <= 300
}
