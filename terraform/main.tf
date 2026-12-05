terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.6"
    }
  }
}

provider "docker" {}

variable "app_image" {
  description = "Local Docker image to deploy."
  type        = string
  default     = "task-tracker:assignment10"
}

resource "docker_network" "app" {
  name = "assignment10-network"
}

resource "docker_container" "app" {
  name  = "assignment10-task-tracker"
  image = var.app_image

  networks_advanced {
    name = docker_network.app.name
  }

  ports {
    internal = 8080
    external = 8082
    ip       = "127.0.0.1"
  }
}

output "application_url" {
  value = "http://localhost:8082"
}

output "container_name" {
  value = docker_container.app.name
}
