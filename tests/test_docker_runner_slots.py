from pathlib import Path
import pytest

from lanx.judge.runners.docker import DockerRunner


def test_docker_runner_shares_two_slots(monkeypatch):
    created = []


    def fake_create(self, script_path, container_name):
        created.append(container_name)
        return container_name


    monkeypatch.setattr(DockerRunner, '_create_container', fake_create)
    monkeypatch.setattr(DockerRunner, '_remove_container', lambda self, container_ref: None)
    script = Path('examples/sum_two_numbers.py')
    first = DockerRunner()
    second = DockerRunner()
    third = DockerRunner()
    with first._container(script):
        with second._container(script):
            with pytest.raises(RuntimeError, match='at capacity'):
                with third._container(script):
                    pass
            assert len(created) == 2
        with third._container(script):
            pass
        assert len(created) == 3
