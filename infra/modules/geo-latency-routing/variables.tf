variable "provider_name" {
  type        = string
  description = "Target cloud traffic steering provider"
}

variable "routing_policy" {
  type        = string
  description = "Steering algorithm (latency-rtt, weighted-failover, geo-proximity)"
}

variable "ttl_seconds" {
  type        = number
  description = "DNS or steering record TTL in seconds"
}
