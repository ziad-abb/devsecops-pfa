terraform {
  required_version = ">= 1.6"

  # Local state; production passes a persistent path with -backend-config
  backend "local" {}

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}
