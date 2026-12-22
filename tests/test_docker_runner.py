import os
from pathlib import Path
import pytest
import subprocess
import json

from lanx.judge.runners.docker import DockerRunner
from lanx.judge.runners.models import RunLimits, RunStatus


pytestmark = pytest.mark.skipif(os.environ.get('LANX_TEST_DOCKER') != '1',
                                reason='requires Docker and the lanx-runner:local image')


@pytest.fixture
def recorded_runner(monkeypatch):
    runner = DockerRunner()
    original_create = runner._create_container
    created_ids = []


    def record_create(script_path, container_name):
        container_id = original_create(script_path, container_name)
        created_ids.append(container_id)
        return container_id

    monkeypatch.setattr(runner, '_create_container', record_create)
    return runner, created_ids


def assert_container_removed(created_ids):
    assert len(created_ids) == 1
    command = ['docker', 'container', 'ls', '--all', '--quiet', '--filter',
               f'id={created_ids[0]}']
    listed = subprocess.run(command, check=True, capture_output=True, text=True, timeout=5)
    assert listed.stdout.strip() == ''


def test_docker_runner_runs_sum_script(recorded_runner):
    runner, created_ids = recorded_runner
    result = runner.run(Path('examples/sum_two_numbers.py'), '2 3\n', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 0
    assert result.stdout_bytes == b'5\n'
    assert result.stderr == ''
    assert_container_removed(created_ids)


def test_docker_runner_cleans_up_after_timeout(recorded_runner, tmp_path):
    runner, created_ids = recorded_runner
    script_path = tmp_path / 'slow.py'
    script_text = 'import time\nprint("started", flush=True)\ntime.sleep(5)\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = runner.run(script_path, '', RunLimits(2, 1024))
    assert result.status == RunStatus.TIMEOUT
    assert result.exit_code is None
    assert result.stdout_bytes == b'started\n'
    assert_container_removed(created_ids)


def test_docker_runner_limits_combined_output(recorded_runner, tmp_path):
    runner, created_ids = recorded_runner
    script_path = tmp_path / 'ol.py'
    script_text = 'import sys\nimport time\nprint("abcdefghijk", flush=True)\nprint("12345678901", file=sys.stderr, flush=True)\ntime.sleep(5)'
    script_path.write_text(script_text, encoding='utf-8')
    result = runner.run(script_path, '', RunLimits(3, 16))
    assert result.status == RunStatus.OUTPUT_LIMIT
    assert result.exit_code is None
    assert len(result.stdout_bytes) + len(result.stderr.encode('utf-8')) == 16
    assert_container_removed(created_ids)


def test_docker_runner_reports_memory_limit(recorded_runner, tmp_path):
    runner, created_ids = recorded_runner
    script_path = tmp_path / 'memory_limit.py'
    script_text = 'print("allocating", flush=True)\ndata = bytearray(160 * 1024 * 1024)\nfor offset in range(0, len(data), 4096):\n\tdata[offset] = 1\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = runner.run(script_path, '', RunLimits(5, 1024))
    assert result.status == RunStatus.MEMORY_LIMIT
    assert result.stdout_bytes == b'allocating\n'
    assert_container_removed(created_ids)


def test_docker_runner_configures_isolation():
    runner = DockerRunner()
    with runner._container(Path('examples/sum_two_numbers.py')) as container_id:
        raw = subprocess.check_output(['docker', 'container', 'inspect', container_id], text=True, timeout=5)
        info = json.loads(raw)[0]
        host = info['HostConfig']
        assert host['NetworkMode'] == 'none'
        assert info['Config']['User'] == '10001:10001'
        assert host['ReadonlyRootfs'] is True
        assert host['IpcMode'] == 'private'
        assert host['ShmSize'] == 16 * 1024 * 1024
        mounts = [(mount['Type'], mount['Destination'], mount['RW']) for mount in info['Mounts']]
        assert mounts == [('bind', '/solution.py', False)]
