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

## Final Project — Integrated DevOps Workflow

The final project extends the existing Task Tracker with two capabilities:
automated performance testing in continuous integration and Kubernetes release
rollback. All commands below are run from the repository root unless noted.

### 1. Build and test

```bash
mvn clean verify
```

Maven compiles the application, runs the tests, and packages the executable JAR.
GitHub Actions automatically runs the same build when changes are pushed or a
pull request is opened. The workflow builds a Docker image tagged with the commit
SHA, runs the performance test, and publishes the JAR and Docker image only if
the checks succeed. The performance report and container logs are uploaded even
when the performance check fails.

### 2. Build the two release images

```bash
docker build --build-arg APP_VERSION=2 -t task-tracker:demo-v2 .
docker build --build-arg APP_VERSION=3 -t task-tracker:demo-v3 .
```

Both images contain the packaged application. The visible release version is
configured through an environment variable so the active release can be verified
in the browser. These local images are built from the same source as the CI build.

### 3. Provision a local deployment with Terraform

```bash
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -var="app_image=task-tracker:demo-v2" -out=final.tfplan
terraform -chdir=terraform apply final.tfplan
```

Open http://localhost:8082. Terraform creates the Docker network and application
container using the image built above. The deployment is bound to localhost.

### 4. Performance testing, monitoring, and logging

```bash
python3 scripts/performance_test.py --port 8082
docker stats --no-stream assignment10-task-tracker
docker logs --tail 20 assignment10-task-tracker
```

The performance test uses five concurrent clients performing 200 requests in
total. It checks HTTP success and application content, measures average response
time and the 95th percentile, and fails if any requests fail or the p95 exceeds
750 ms. This is a small, repeatable regression check rather than a production
capacity benchmark. The report is saved to `tmp/performance.json`.

The `docker stats` command shows CPU, memory, network I/O, disk I/O, and process
counts. Omit `--no-stream` to watch live changes while interacting with the
application in the browser. Application logs show events for viewing, adding,
completing, and clearing tasks. These measurements complement the Java Flight
Recorder profiling workflow described in [profiling/README.md](profiling/README.md).

### 5. Deploy with Kubernetes and roll back a release

Start the local Kubernetes cluster in Docker Desktop. Use the local images
built in step 2.

```bash
kubectl config current-context
kubectl apply -f k8s/
kubectl rollout status deployment/task-tracker --timeout=120s
kubectl get pods -l app=task-tracker
kubectl exec deployment/task-tracker -- printenv APP_VERSION
```

The expected version is `2`. To open the application, run this command in a
separate terminal and visit http://localhost:8080:

```bash
kubectl port-forward service/task-tracker 8080:8080
```

Next, update the deployment to release 3:

```bash
kubectl set image deployment/task-tracker task-tracker=task-tracker:demo-v3
kubectl rollout status deployment/task-tracker --timeout=120s
kubectl rollout history deployment/task-tracker
kubectl exec deployment/task-tracker -- printenv APP_VERSION
```

Kubernetes starts a new pod and waits for its readiness probe before removing
the old pod. The expected version is now `3`. To simulate recovering from an
unwanted release, revert to the previous deployment:

```bash
kubectl rollout undo deployment/task-tracker
kubectl rollout status deployment/task-tracker --timeout=120s
kubectl rollout history deployment/task-tracker
kubectl exec deployment/task-tracker -- printenv APP_VERSION
kubectl get pods -l app=task-tracker
```

The expected version is `2` again. If the port-forward stops after a rollout,
restart it to view the newly running pod in the browser. The rollback restores
the previous deployment configuration and container image; it does not restore
data. Task Tracker stores its tasks in memory, so tasks reset when a new pod
starts.

The Terraform and Kubernetes deployments are separate local deployment examples
using the same application image. Their different host ports allow both to be
demonstrated without a port conflict.
