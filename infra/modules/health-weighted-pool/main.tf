output "pool_binding" {
  value = "${var.route_id}:${var.hostname}:weight=${var.weight}"
}
