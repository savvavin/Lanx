from pathlib import Path
from shutil import copyfile
import subprocess
from contextlib import contextmanager
from collections.abc import Iterator
from tempfile import TemporaryDirectory
from uuid import uuid4
from typing import BinaryIO
from tempfile import TemporaryFile
from time import perf_counter
import json
from threading import BoundedSemaphore

from lanx.judge.runners.models import RunLimits, RunResult, RunStatus
from lanx.judge.runners.streams import CapturedOutput, capture_output


_CONTAINER_SLOTS = BoundedSemaphore(2)


def _stage_script(script_path: Path, staging_dir: Path) -> Path:
    staged_path = staging_dir / 'solution.py'
    copyfile(script_path, staged_path)
    staged_path.chmod(0o444)
    return staged_path



class DockerRunner:
    def __init__(self, image: str = 'lanx-runner:local'):
        self._image = image


    def _create_command(self, script_path: Path, container_name: str) -> list[str]:
        return ['docker', 'container', 'create',
                  '-i', '--network=none', '--read-only',
                  '--ipc=private', '--shm-size=16m',
                  '--cgroupns=private', '--cpus=1',
                  '--memory=128m', '--memory-swap=128m', '--pids-limit=32',
                  '--cap-drop=ALL', '--security-opt=no-new-privileges=true',
                  '--pull=never', '--log-driver=none',
                  '--name', container_name, '--label', 'lanx.runner=docker',
                  '--mount', f'type=bind,src={script_path.resolve()},dst=/solution.py,readonly',
                  self._image, 'python', '/solution.py']


    def _create_container(self, script_path: Path, container_name: str) -> str:
        command = self._create_command(script_path, container_name)
        completed = subprocess.run(command, capture_output=True, text=True, check=True, timeout=5)
        result = completed.stdout.strip()
        if result == '':
            raise RuntimeError('docker create returned no container ID')
        return result


    def _remove_container(self, container_ref: str) -> None:
        command = ['docker', 'container', 'rm', '--force', container_ref]
        try:
            subprocess.run(command, capture_output=True, text=True, check=True, timeout=5)
        except subprocess.CalledProcessError as error:
            text = (error.stderr or '').casefold()
            if 'no such container' in text:
                return
            raise


    @contextmanager
    def _container(self, script_path: Path) -> Iterator[str]:
        try_slot = _CONTAINER_SLOTS.acquire(blocking=False)
        if try_slot is False:
            raise RuntimeError('Docker runner is at capacity')
        try:
            with TemporaryDirectory(prefix='lanx-run-') as directory:
                staged_path = _stage_script(script_path, Path(directory))
                container_ref = f'lanx-run-{uuid4().hex}'
                try:
                    container_ref = self._create_container(staged_path, container_ref)
                    yield container_ref
                finally:
                    self._remove_container(container_ref)
        finally:
            _CONTAINER_SLOTS.release()


    def _start_container(self, container_id: str, stdin_file: BinaryIO) -> subprocess.Popen[bytes]:
        command = ['docker', 'container', 'start', '-a', '-i', container_id]
        return subprocess.Popen(command, stdin=stdin_file, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


    def _run_attached(self, container_id: str, stdin: str, limits: RunLimits) -> CapturedOutput:
        with TemporaryFile() as stdin_file:
            stdin_file.write(stdin.encode('utf-8'))
            stdin_file.seek(0)
            deadline = perf_counter() + limits.timeout_seconds
            with self._start_container(container_id, stdin_file) as process:
                try:
                    return capture_output(process, limits.max_output_bytes, deadline)
                finally:
                    if process.poll() is None:
                        process.kill()


    def _inspect_container(self, container_id: str) -> dict[str, object]:
        command = ['docker', 'container', 'inspect', '--format', '{{json .State}}', container_id]
        completed = subprocess.run(command, capture_output=True, text=True, check=True, timeout=5)
        state = json.loads(completed.stdout)
        if not isinstance(state, dict):
            raise RuntimeError('invalid Docker container state')
        if state.get('Status') != 'exited' or state.get('Error') != '':
            raise RuntimeError('Docker container did not exit cleanly')
        if type(state.get('ExitCode')) is not int or type(state.get('OOMKilled')) is not bool:
            raise RuntimeError('invalid Docker container state')
        return state


    def run(self, script_path: Path, stdin: str, limits: RunLimits) -> RunResult:
        exit_code = None
        wall_time_ms = 0.0
        try:
            with self._container(script_path) as container_id:
                start = perf_counter()
                output = self._run_attached(container_id, stdin, limits)
                wall_time_ms = (perf_counter() - start) * 1000
                status = output.status
                if status == RunStatus.EXITED:
                    state = self._inspect_container(container_id)
                    exit_code = state['ExitCode']
                    if state['OOMKilled'] is True:
                        status = RunStatus.MEMORY_LIMIT
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError, RuntimeError):
            return RunResult(status=RunStatus.SYSTEM_ERROR, exit_code=None, stdout='', stderr='',
                             wall_time_ms=wall_time_ms, peak_memory_kb=None, diagnostic='Docker operation failed')
        return RunResult(status=status, exit_code=exit_code, stdout=output.stdout.decode('utf-8', errors='replace'),
                         stderr=output.stderr.decode('utf-8', errors='replace'), wall_time_ms=wall_time_ms, peak_memory_kb=None,
                         diagnostic=None, stdout_bytes=output.stdout)
