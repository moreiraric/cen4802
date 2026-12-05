"""Profile an isolated local Task Tracker; uses only Python's standard library.

Run after `mvn test package`. Results and recordings go to ignored tmp/profiling.
The runner owns its Java process and changes only its in-memory test tasks.
"""
import collections
import http.client
import json
import os
from pathlib import Path
import statistics
import subprocess
import time
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tmp/profiling'
OUT.mkdir(parents=True, exist_ok=True)
JDK = Path(subprocess.check_output(['/usr/libexec/java_home'], text=True).strip()) if os.name == 'posix' and Path('/usr/libexec/java_home').exists() else Path(os.environ['JAVA_HOME'])
PORT = int(os.environ.get('PROFILE_PORT', '18082'))
connection = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)

def request(method, path, data=None):
    body = urllib.parse.urlencode(data) if data else None
    connection.request(method, path, body, {'Content-Type': 'application/x-www-form-urlencoded'})
    response = connection.getresponse()
    payload = response.read()
    status = response.status
    if status != (200 if method == 'GET' else 302):
        raise RuntimeError(f'{method} {path}: HTTP {status}')
    return payload

def command(*args):
    result = subprocess.check_output([str(JDK / 'bin/jcmd'), str(app.pid), *args], text=True)
    print(result, flush=True)
    return result

def analyze(path):
    raw = subprocess.check_output([str(JDK / 'bin/jfr'), 'print', '--json', '--stack-depth', '64', '--events', 'jdk.ExecutionSample,jdk.ObjectAllocationSample,jdk.GarbageCollection,jdk.ThreadPark,jdk.JavaMonitorEnter', str(path)])
    events = json.loads(raw)['recording']['events']
    counts = collections.Counter(e['type'] for e in events)
    cpu = collections.Counter()
    allocations = collections.Counter()
    render_cpu = 0
    render_bytes = 0
    request_cpu = 0
    request_bytes = 0
    for event in events:
        v = event['values']
        frames = (v.get('stackTrace') or {}).get('frames', [])
        names = [f["method"]["type"]["name"].replace('/', '.') + '.' + f["method"]["name"] for f in frames]
        rendering = any('org.thymeleaf.' in n for n in names)
        thread = v.get('sampledThread') or v.get('eventThread') or {}
        is_request = thread.get('javaName', '').startswith('http-nio-') and '-exec-' in thread.get('javaName', '')
        if event['type'] == 'jdk.ExecutionSample':
            if names:
                cpu[names[0]] += 1
            render_cpu += int(rendering)
            request_cpu += int(is_request)
        if event['type'] == 'jdk.ObjectAllocationSample':
            weight = v['weight']
            allocations[v['objectClass']['name']] += weight
            render_bytes += weight if rendering else 0
            request_bytes += weight if is_request else 0
    return {'event_counts': dict(counts), 'top_cpu_leaf_samples': cpu.most_common(10), 'top_allocation_classes_estimated_bytes': allocations.most_common(10), 'thymeleaf_cpu_stack_samples': render_cpu, 'thymeleaf_allocation_estimated_bytes': render_bytes, 'request_cpu_samples': request_cpu, 'request_allocation_estimated_bytes': request_bytes}

log = (OUT / 'application.log').open('w')
app = subprocess.Popen([str(JDK/'bin/java'), '-jar', str(ROOT/'target/cen4802-1.0-SNAPSHOT.jar'), f'--server.port={PORT}'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
results = {'jdk': str(JDK), 'pid': app.pid, 'port': PORT, 'java_command': f'java -jar target/cen4802-1.0-SNAPSHOT.jar --server.port={PORT}', 'runs': []}
try:
    for _ in range(120):
        try:
            request('GET', '/')
            break
        except OSError:
            connection.close()
            if app.poll() is not None:
                raise RuntimeError('Application exited; see application.log')
            time.sleep(.25)
    else:
        raise RuntimeError('Application did not become ready')
    results['vm_command_line'] = command('VM.command_line')
    for label, task_count in [('small', 3), ('large', 500), ('repeat-small', 3)]:
        request('POST', '/clear')
        for index in range(task_count):
            request('POST', '/add', {'description': f'Profiling task {index+1}: review assignment evidence'})
        for _ in range(100):
            request('GET', '/')
        recording = OUT / f'{label}.jfr'
        command('JFR.start', f'name={label}', 'settings=profile', f'filename={recording}')
        active = command('JFR.check')
        latencies = []
        start = time.perf_counter()
        response_bytes = 0
        while time.perf_counter() - start < 20:
            before = time.perf_counter()
            payload = request('GET', '/')
            latencies.append((time.perf_counter()-before)*1000)
            response_bytes = len(payload)
        elapsed = time.perf_counter()-start
        command('JFR.stop', f'name={label}')
        entry = {'label': label, 'tasks': task_count, 'requests': len(latencies), 'elapsed_s': elapsed, 'requests_per_s': len(latencies)/elapsed, 'mean_ms': statistics.mean(latencies), 'p95_ms': sorted(latencies)[int(.95*(len(latencies)-1))], 'response_bytes': response_bytes, 'active_recording': active, **analyze(recording)}
        results['runs'].append(entry)
        (OUT/'results.json').write_text(json.dumps(results, indent=2))
        print(json.dumps(entry, indent=2), flush=True)
finally:
    app.terminate()
    app.wait(timeout=30)
    log.close()
