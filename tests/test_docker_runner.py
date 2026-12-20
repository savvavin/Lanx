import os
from pathlib import Path
import pytest
import subprocess

from lanx.judge.runners.docker import DockerRunner
from lanx.judge.runners.models import RunLimits, RunStatus


pytestmark = pytest.mark.skipif(os.environ.get('LANX_TEST_DOCKER') != '1',
                                reason='requires Docker and the lanx-runner:local image')


def test_docker_runner_runs_sum_script(monkeypatch):
    runner = DockerRunner()
    original_create = runner._create_container
    created_ids = []


    def record_create(script_path, container_name):
        container_id = original_create(script_path, container_name)
        created_ids.append(container_id)
        return container_id

    monkeypatch.setattr(runner, '_create_container', record_create)
    result = runner.run(Path('examples/sum_two_numbers.py'), '2 3\n', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 0
    assert result.stdout_bytes == b'5\n'
    assert result.stderr == ''
    assert len(created_ids) == 1
    command = ['docker', 'container', 'ls', '--all', '--quiet', '--filter',
               f'id={created_ids[0]}']
    listed = subprocess.run(command, check=True, capture_output=True, text=True, timeout=5)
    assert listed.stdout.strip() == ''
