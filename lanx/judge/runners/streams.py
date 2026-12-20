from dataclasses import dataclass
from subprocess import Popen, TimeoutExpired
from selectors import DefaultSelector, EVENT_READ
import os
from time import perf_counter

from lanx.judge.runners.models import RunStatus


@dataclass(frozen=True)
class CapturedOutput:
    status: RunStatus
    stdout: bytes
    stderr: bytes


def capture_output(process: Popen[bytes], max_output_bytes: int, deadline: float) -> CapturedOutput:
    with DefaultSelector() as selector:
        selector.register(process.stdout, EVENT_READ, data='stdout')
        selector.register(process.stderr, EVENT_READ, data='stderr')
        buffers = {'stdout': bytearray(), 'stderr': bytearray()}
        remaining_output = max_output_bytes
        while selector.get_map():
            time_left = deadline - perf_counter()
            if time_left <= 0:
                return CapturedOutput(status=RunStatus.TIMEOUT, stdout=bytes(buffers['stdout']), stderr=bytes(buffers['stderr']))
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
                        return CapturedOutput(status=RunStatus.OUTPUT_LIMIT, stdout=bytes(buffers['stdout']), stderr=bytes(buffers['stderr']))
        time_left = max(0, deadline - perf_counter())
        try:
            process.wait(timeout=time_left)
        except TimeoutExpired:
            return CapturedOutput(status=RunStatus.TIMEOUT, stdout=bytes(buffers['stdout']), stderr=bytes(buffers['stderr']))
        return CapturedOutput(status=RunStatus.EXITED, stdout=bytes(buffers['stdout']), stderr=bytes(buffers['stderr']))
