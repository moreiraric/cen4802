# Task Tracker

Author: Ricardo Moreira

## Description

The Task Tracker is a small Java web application. It allows users to view a list of tasks and add new tasks through a web browser.

## Tech Stack

- Java
- Spring Boot
- Maven
- Thymeleaf
- Git and GitHub

## How to Run

Run the `Main` class from IntelliJ IDEA or use Maven to start the Spring Boot application.

The application is available at:

http://localhost:8080

## Assignment 9 - Software Profiling

See [the profiling guide](profiling/README.md) for the reproducible Java Flight
Recorder workflow and workload. The evidence PDF is in `output/pdf/`.

## Assignment 10 - Infrastructure as Code

Terraform manages a Docker network and container for my Task Tracker app.
Requires Java 21, Maven, Terraform, and Docker Desktop running.

From the project folder, run:

```bash
mvn package
docker build -t task-tracker:assignment10 .
cd terraform
terraform init
terraform validate
terraform plan -out=deployment.tfplan
terraform apply deployment.tfplan
```

Open http://localhost:8082.

