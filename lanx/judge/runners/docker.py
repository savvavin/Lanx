from pathlib import Path
from shutil import copyfile
import subprocess
from contextlib import contextmanager
from collections.abc import Iterator
from tempfile import TemporaryDirectory
from uuid import uuid4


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
        with TemporaryDirectory(prefix='lanx-run-') as directory:
            staged_path = _stage_script(script_path, Path(directory))
            container_ref = f'lanx-run-{uuid4().hex}'
            try:
                container_ref = self._create_container(staged_path, container_ref)
                yield container_ref
            finally:
                self._remove_container(container_ref)
