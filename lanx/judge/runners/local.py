import pathlib
from lanx.judge.runners.models import RunLimits, RunResult, RunStatus
import subprocess
import sys
from time import perf_counter
from tempfile import TemporaryFile
from selectors import DefaultSelector, EVENT_READ
import os
import signal


def _stop_process_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class LocalRunner:
    def run(self, script_path: pathlib.Path, stdin: str, limits: RunLimits) -> RunResult:
        start = perf_counter()
        try:
            with TemporaryFile() as stdin_file:
                stdin_file.write(stdin.encode('utf-8'))
                stdin_file.seek(0)
                try:
                    process = subprocess.Popen([sys.executable, str(script_path)], stdin=stdin_file, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                except OSError:
                    return RunResult(status=RunStatus.SYSTEM_ERROR, exit_code=None, stdout='', stderr='', wall_time_ms=(perf_counter() - start) * 1000, peak_memory_kb=None, diagnostic='cannot run Python')
                with process:
                    with DefaultSelector() as selector:
                        selector.register(process.stdout, EVENT_READ, data='stdout')
                        selector.register(process.stderr, EVENT_READ, data='stderr')
                        buffers = {'stdout': bytearray(), 'stderr': bytearray()}
                        remaining_output = limits.max_output_bytes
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
                                        kept = chunk[:remaining_output]
                                        buffers[key.data].extend(kept)
                                        remaining_output -= len(kept)
                                        if len(kept) < len(chunk):
                                            _stop_process_group(process)
                                            process.wait()
                                            return RunResult(status=RunStatus.OUTPUT_LIMIT, exit_code=None, stdout=buffers['stdout'].decode('utf-8', errors='replace'), stderr=buffers['stderr'].decode('utf-8', errors='replace'), wall_time_ms=(perf_counter() - start) * 1000, peak_memory_kb=None, diagnostic='output limit exceeded')
                            time_left = max(0, deadline - perf_counter())
                            process.wait(timeout=time_left)
                            stdout = buffers['stdout']
                            stderr = buffers['stderr']
                        except subprocess.TimeoutExpired as error:
                            _stop_process_group(process)
                            error.output = bytes(buffers['stdout'])
                            error.stderr = bytes(buffers['stderr'])
                            raise
        except subprocess.TimeoutExpired as error:
            finish = perf_counter()
            wall_time_ms = (finish - start) * 1000
            return RunResult(status=RunStatus.TIMEOUT, exit_code=None, stdout=(error.stdout or b'').decode('utf-8', errors='replace'), stderr=(error.stderr or b'').decode('utf-8', errors='replace'), wall_time_ms=wall_time_ms, peak_memory_kb=None, diagnostic='time limit exceeded')
        finish = perf_counter()
        wall_time_ms = (finish - start) * 1000
        return RunResult(status=RunStatus.EXITED, exit_code=process.returncode, stdout=stdout.decode('utf-8', errors='replace'), stderr=stderr.decode('utf-8', errors='replace'), wall_time_ms=wall_time_ms, peak_memory_kb=None, diagnostic=None, stdout_bytes=bytes(stdout))
