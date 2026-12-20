variable "env_name" {
  description = "Environment name (staging or production)"
  type        = string
  default     = "staging"
}

variable "image" {
  description = "Signed application image, referenced by digest"
  type        = string
}

variable "app_port" {
  description = "Port exposed on the host"
  type        = number
  default     = 5000
}

variable "db_name" {
  type    = string
  default = "notes"
}

variable "db_user" {
  type    = string
  default = "notes_user"
}

variable "db_password" {
  description = "Database password (never committed, passed at deploy time)"
  type        = string
  sensitive   = true
}
