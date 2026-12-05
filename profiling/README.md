# Assignment 9: Task Tracker profiling

This assignment continues the existing Java 21 / Spring Boot / Thymeleaf Task
Tracker. Application behavior and deployment configuration are unchanged.
Profiling runs locally against the executable JAR rather than Kubernetes, which
allows JFR and jcmd from the installed JDK to inspect the exact Java process.

## Reproduce

Requirements: JDK 21 (including java, jcmd, jfr), Maven, and Python 3.
On macOS the script discovers the JDK using `/usr/libexec/java_home`.
On other systems set `JAVA_HOME` to the JDK installation directory.

```sh
mvn test package
python3 profiling/run_profile.py > tmp/profiling-run.log 2>&1
```

The runner starts its own app on port 18082 (override with PROFILE_PORT), waits
for HTTP readiness, and records its PID and VM command line. It only changes
in-memory tasks in that new process. It stops the process when finished.
Do not use this workload against a shared application with real task data.

Each phase clears and seeds the list, warms up with 100 page requests, starts
JFR with `settings=profile`, checks the running recording, then issues serial
GET / requests for 20 seconds. POST /add creates the seed tasks, and POST /clear
resets them outside each measured recording. There are three phases: 3 tasks,
500 tasks, then 3 tasks again. The last phase checks whether the observed
large-list behavior recedes after reducing the list. HTTP response codes are
validated; POST redirects are not followed. One HTTP connection is reused
(the server may periodically close it). There are no concurrent list writes.

## Outputs and interpretation

`tmp/profiling/results.json` contains timings and aggregated JFR measurements.
`tmp/profiling/*.jfr` contains the raw recordings. These large temporary files
are excluded from Git. Selected evidence is retained under `profiling/evidence/`.

The analysis uses jdk.ExecutionSample and jdk.ObjectAllocationSample, with
stack depth 64 in the exported view. Allocation weights estimate allocated
bytes; they are not retained heap sizes or exact per-object counts. Stack
matching counts samples that contain any `org.thymeleaf` frame. CPU counts
are sample counts, not measured method durations. Request-thread estimates
match `http-nio-...-exec-...` thread names. Whole-recording event counts may
include background/JIT work. Normalize allocation estimates by completed
requests when comparing unequal-throughput runs.

To examine recordings directly (replace the PID/path):

```sh
"$JAVA_HOME/bin/jcmd" PID VM.command_line
"$JAVA_HOME/bin/jcmd" PID JFR.start name=manual settings=profile filename=manual.jfr
"$JAVA_HOME/bin/jcmd" PID JFR.check
"$JAVA_HOME/bin/jcmd" PID JFR.stop name=manual
"$JAVA_HOME/bin/jfr" summary tmp/profiling/large.jfr
"$JAVA_HOME/bin/jfr" print --events jdk.ExecutionSample --stack-depth 64 tmp/profiling/large.jfr
```

Single-client timings include HTTP transfer and Python client overhead. They
are descriptive measurements on this machine, not production capacity claims.
The runs are sequential and not randomized; JIT, GC, scheduling, logging, and
JFR overhead can influence results. No optimization is implemented or claimed
as proven. The report proposes a measured follow-up for pagination.

## Submission

Submit the evidence PDF and the project ZIP in `output/`. The ZIP includes Java
source, unit tests, pom.xml, resources, Docker/Kubernetes/CI configuration,
README, this runner, and selected evidence. It excludes target, caches, raw
recordings, logs, IDE files, and profiler installations. Alternatively provide
an accessible repository URL plus the exact submitted commit in Canvas.

Acknowledgement: Existing Task Tracker code comes from Ricardo Moreira's prior
CEN 4802 assignments. OpenAI Codex assisted with the profiling script, data
analysis, and evidence document for Assignment 9. Measurements were collected
from actual local Java Flight Recorder sessions.
