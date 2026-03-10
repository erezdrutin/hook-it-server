terraform {
  required_version = ">= 1.5"

  required_providers {
    postgresql = {
      source  = "cyrilgdn/postgresql"
      version = "~> 1.25"
    }
  }
}

provider "postgresql" {
  host     = var.database_host
  port     = var.database_port
  database = var.database_name
  username = var.database_user
  password = var.database_password
  sslmode  = "require"
}

# ---------------------------------------------------------------------------
# Store the hook_core API key in Vault
# ---------------------------------------------------------------------------

resource "postgresql_query" "vault_secret" {
  query = <<-SQL
    SELECT vault.create_secret(
      '${var.hook_core_api_key}',
      'hook_core_service_key',
      'API key for pg_net calls to hook_core task execution endpoint'
    );
  SQL

  lifecycle {
    ignore_changes = [query]
  }
}

# ---------------------------------------------------------------------------
# pg_cron job: call hook_core /entities/tasks/execute on schedule
# ---------------------------------------------------------------------------

resource "postgresql_query" "task_cron_job" {
  query = <<-SQL
    SELECT cron.schedule(
      'execute-pending-tasks',
      '${var.task_cron_schedule}',
      $$
      SELECT net.http_post(
        url    := '${var.hook_core_base_url}/entities/tasks/execute',
        headers := (
          SELECT jsonb_build_object(
            'Content-Type', 'application/json',
            'X-API-Key', decrypted_secret
          )
          FROM vault.decrypted_secrets
          WHERE name = 'hook_core_service_key'
          LIMIT 1
        ),
        body   := '{}'::jsonb
      );
      $$
    );
  SQL

  depends_on = [postgresql_query.vault_secret]
}
