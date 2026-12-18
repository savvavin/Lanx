from lanx.judge.runners.local import LocalRunner
from lanx.judge.runners.models import RunLimits, RunStatus
import pathlib
import sys

def test_run_sum_script():
    result = LocalRunner().run(pathlib.Path('examples/sum_two_numbers.py'), '2 3\n', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 0
    assert result.stdout == '5\n'
    assert result.stderr == ''
    assert result.stdout_bytes == b'5\n'


def test_run_preserves_output_on_timeout(tmp_path):
    script_path = tmp_path / 'slow.py'
    script_text = 'import time\nprint("started", flush=True)\ntime.sleep(3)\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(1, 1024))
    assert result.status == RunStatus.TIMEOUT
    assert result.exit_code is None
    assert result.stdout == 'started\n'
    assert result.stderr == ''


def test_run_can_write_to_stderr(tmp_path):
    script_path = tmp_path / 'notice.py'
    script_text = 'import sys\nprint("notice", file=sys.stderr)\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 0
    assert result.stdout == ''
    assert result.stderr == 'notice\n'


def test_run_preserves_nonzero_exit_code(tmp_path):
    script_path = tmp_path / 'failure.py'
    script_text = 'raise RuntimeError("example failure")\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 1
    assert result.stdout == ''
    assert 'RuntimeError: example failure' in result.stderr


def test_run_limits_combined_output(tmp_path):
    script_path = tmp_path / 'runlimit.py'
    script_text = 'import sys\nprint("abcde")\nprint("12345", file=sys.stderr)\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(2, 8))
    assert result.status == RunStatus.OUTPUT_LIMIT
    assert len(result.stdout.encode('utf-8')) + len(result.stderr.encode('utf-8')) <= 8


def test_run_accepts_output_at_limit(tmp_path):
    script_path = tmp_path / 'atlimit.py'
    script_text = 'import sys\nprint("abc")\nprint("123", file=sys.stderr)\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(2, 8))
    assert result.status == RunStatus.EXITED
    assert result.exit_code == 0
    assert result.stdout == 'abc\n'
    assert result.stderr == '123\n'


def test_run_reports_start_failure(tmp_path, monkeypatch):
    path = tmp_path / 'missing_python'
    monkeypatch.setattr(sys, 'executable', str(path))
    result = LocalRunner().run(pathlib.Path('examples/sum_two_numbers.py'), '2 3\n', RunLimits(2, 1024))
    assert result.status == RunStatus.SYSTEM_ERROR
    assert result.exit_code is None
    assert result.stdout == ''
    assert result.stderr == ''


def test_run_preserves_invalid_stdout_bytes(tmp_path):
    script_path = tmp_path / 'inv_bytes.py'
    script_text = 'import sys\nsys.stdout.buffer.write(bytes([255]))\n'
    script_path.write_text(script_text, encoding='utf-8')
    result = LocalRunner().run(script_path, '', RunLimits(2, 1024))
    assert result.status == RunStatus.EXITED
    assert result.stdout == '\ufffd'
    assert result.stdout_bytes == bytes([255])
