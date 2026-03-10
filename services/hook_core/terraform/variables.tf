variable "database_host" {
  description = "Supabase database host (direct connection, not pooler)"
  type        = string
}

variable "database_port" {
  description = "Supabase database port (5432 for direct connection)"
  type        = number
  default     = 5432
}

variable "database_name" {
  description = "Database name"
  type        = string
  default     = "postgres"
}

variable "database_user" {
  description = "Database superuser (postgres)"
  type        = string
  default     = "postgres"
}

variable "database_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}

variable "hook_core_base_url" {
  description = "Publicly accessible base URL of the hook_core service"
  type        = string
}

variable "hook_core_api_key" {
  description = "API key for authenticating pg_net requests to hook_core (must match VALID_API_KEYS)"
  type        = string
  sensitive   = true
}

variable "task_cron_schedule" {
  description = "Cron expression for the task execution schedule"
  type        = string
  default     = "0 9-18 * * 1-5"
}
