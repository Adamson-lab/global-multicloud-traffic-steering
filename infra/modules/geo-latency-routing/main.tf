output "steering_binding" {
  value = "${var.provider_name}:${var.routing_policy}:ttl=${var.ttl_seconds}"
}
