terraform {
  required_version = ">= 1.6.0"
}

module "pool" {
  source   = "../../modules/health-weighted-pool"
  route_id = "rt-api-aws-01"
  hostname = "api.edge.example.net"
  weight   = 50
}

module "policy" {
  source         = "../../modules/geo-latency-routing"
  provider_name  = "aws-global-accelerator"
  routing_policy = "latency-rtt"
  ttl_seconds    = 30
}

output "global_steering_summary" {
  value = "${module.pool.pool_binding} | ${module.policy.steering_binding}"
}
