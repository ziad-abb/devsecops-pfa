resource "docker_network" "app" {
  name = "${var.env_name}-net"
}

resource "docker_volume" "db_data" {
  name = "${var.env_name}-db-data"
}

resource "docker_image" "postgres" {
  name         = "postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325"
  keep_locally = true
}

resource "docker_image" "web" {
  name = var.image
}

resource "docker_container" "db" {
  name    = "${var.env_name}-db"
  image   = docker_image.postgres.image_id
  restart = "unless-stopped"

  env = [
    "POSTGRES_DB=${var.db_name}",
    "POSTGRES_USER=${var.db_user}",
    "POSTGRES_PASSWORD=${var.db_password}",
  ]

  networks_advanced {
    name = docker_network.app.name
  }

  volumes {
    volume_name    = docker_volume.db_data.name
    container_path = "/var/lib/postgresql/data"
  }

  healthcheck {
    test     = ["CMD-SHELL", "pg_isready -U ${var.db_user} -d ${var.db_name}"]
    interval = "5s"
    timeout  = "3s"
    retries  = 10
  }

  # Terraform waits until the database is healthy before continuing
  wait         = true
  wait_timeout = 90
}

resource "docker_container" "web" {
  name    = "${var.env_name}-web"
  image   = docker_image.web.image_id
  restart = "unless-stopped"

  env = [
    "DB_HOST=${docker_container.db.name}",
    "DB_NAME=${var.db_name}",
    "DB_USER=${var.db_user}",
    "DB_PASSWORD=${var.db_password}",
  ]

  networks_advanced {
    name = docker_network.app.name
  }

  ports {
    internal = 5000
    external = var.app_port
  }

  # Container hardening
  read_only     = true
  tmpfs         = { "/tmp" = "rw,noexec,nosuid,size=64m" }
  security_opts = ["no-new-privileges:true"]

  capabilities {
    drop = ["ALL"]
  }

  depends_on = [docker_container.db]
}
