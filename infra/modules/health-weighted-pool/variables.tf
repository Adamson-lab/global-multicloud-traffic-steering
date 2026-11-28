variable "route_id" {
  type        = string
  description = "Traffic steering route identifier"
}

variable "hostname" {
  type        = string
  description = "Public DNS or anycast hostname"
}

variable "weight" {
  type        = number
  description = "Relative traffic weight (1..100)"
}
