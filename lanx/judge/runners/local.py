import pathlib
from lanx.judge.runners.models import RunLimits, RunResult, RunStatus
import subprocess
import sys
from time import perf_counter
from tempfile import TemporaryFile
from selectors import DefaultSelector, EVENT_READ
import os

class LocalRunner:
    def run(self, script_path: pathlib.Path, stdin: str, limits: RunLimits) -> RunResult:
        start = perf_counter()
        try:
            with TemporaryFile() as stdin_file:
                stdin_file.write(stdin.encode('utf-8'))
                stdin_file.seek(0)
                with subprocess.Popen([sys.executable, str(script_path)], stdin=stdin_file, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                    with DefaultSelector() as selector:
                        selector.register(process.stdout, EVENT_READ, data='stdout')
                        selector.register(process.stderr, EVENT_READ, data='stderr')
                        buffers = {'stdout': bytearray(), 'stderr': bytearray()}
                        deadline = start + limits.timeout_seconds
                        try:
                            while selector.get_map():
                                time_left = deadline - perf_counter()
                                if time_left <= 0:
                                    raise subprocess.TimeoutExpired(process.args, limits.timeout_seconds)
                                ready = selector.select(time_left)
                                for key, _ in ready:
                                    chunk = os.read(key.fd, 4096)
                                    if chunk == b'':
                                        selector.unregister(key.fileobj)
                                    else:
                                        buffers[key.data].extend(chunk)
                            time_left = max(0, deadline - perf_counter())
                            process.wait(timeout=time_left)
                            stdout = buffers['stdout']
                            stderr = buffers['stderr']
                        except subprocess.TimeoutExpired as error:
                            process.kill()
                            error.output = bytes(buffers['stdout'])
                            error.stderr = bytes(buffers['stderr'])
                            raise
        except subprocess.TimeoutExpired as error:
            finish = perf_counter()
            wall_time_ms = (finish - start) * 1000
            return RunResult(status=RunStatus.TIMEOUT, exit_code=None, stdout=(error.stdout or b'').decode('utf-8', errors='replace'), stderr=(error.stderr or b'').decode('utf-8', errors='replace'), wall_time_ms=wall_time_ms, peak_memory_kb=None, diagnostic='time limit exceed')
        finish = perf_counter()
        wall_time_ms = (finish - start) * 1000
        return RunResult(status=RunStatus.EXITED, exit_code=process.returncode, stdout=stdout.decode('utf-8', errors='replace'), stderr=stderr.decode('utf-8', errors='replace'), wall_time_ms=wall_time_ms, peak_memory_kb=None, diagnostic=None)
