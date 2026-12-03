#!/usr/bin/env python3
"""Benchmark process fixture; caller owns thermal admission and campaign policy.

No measurement is started on import. Core wire/host processing stays in the
native fixture. This owner controls exactly two children, bounded protocol I/O,
phase barriers and cleanup; it does not infer Core state from process timing.
"""
import json
import os
import selectors
import subprocess
import time


class BenchChild:
    LIMIT = 16384

    def __init__(self, command, env):
        self.selector = selectors.DefaultSelector()
        try:
            self.process = subprocess.Popen(command, env=env, stdin=subprocess.PIPE,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                            bufsize=0)
        except BaseException:
            self.selector.close()
            raise
        try:
            self.output = bytearray()
            self.errors = bytearray()
            self.selector.register(self.process.stdout, selectors.EVENT_READ, 'output')
            self.selector.register(self.process.stderr, selectors.EVENT_READ, 'errors')
        except BaseException:
            self.close()
            raise

    def close(self):
        # This executable creates threads, not descendant processes. Reap the
        # exact owned child; never target a process name or a shared process group.
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(timeout=5)
        self.selector.close()
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            stream.close()

    def receive(self, timeout=30):
        deadline = time.monotonic() + timeout
        while b'\n' not in self.output:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError('benchmark child protocol deadline exceeded')
            events = self.selector.select(remaining)
            if not events:
                raise RuntimeError('benchmark child protocol deadline exceeded')
            for key, _ in events:
                chunk = os.read(key.fileobj.fileno(), 4096)
                if not chunk:
                    self.selector.unregister(key.fileobj)
                    if key.data == 'output':
                        raise RuntimeError('benchmark child output truncated: ' +
                                           self.errors.decode(errors='replace'))
                    continue
                buffer = self.output if key.data == 'output' else self.errors
                buffer.extend(chunk)
                if len(buffer) > self.LIMIT:
                    raise RuntimeError('benchmark child protocol output bound exceeded')
        line, _, remainder = self.output.partition(b'\n')
        self.output = bytearray(remainder)
        row = json.loads(line)
        if not isinstance(row, dict):
            raise RuntimeError('benchmark child record is not an object')
        return row

    def phase(self, expected, timeout=30):
        row = self.receive(timeout)
        if row.get('control_schema') != 1 or row.get('phase') != expected:
            raise RuntimeError(f'benchmark phase mismatch: expected {expected}, got {row}')
        return row

    def send(self, command):
        if command not in ('go', 'finish', 'stop'):
            raise ValueError('invalid benchmark controller command')
        frame = (command + '\n').encode()
        if self.process.stdin.write(frame) != len(frame):
            raise RuntimeError('benchmark controller short write')

    def finish(self):
        # Drain with the same bounds as receive. communicate() would allocate
        # unbounded output if a broken candidate floods after its last record.
        self.process.stdin.close()
        deadline = time.monotonic() + 5
        if self.output:
            raise RuntimeError('unexpected trailing benchmark output')
        while self.selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError('benchmark child exit deadline exceeded')
            for key, _ in self.selector.select(remaining):
                chunk = os.read(key.fileobj.fileno(), 4096)
                if not chunk:
                    self.selector.unregister(key.fileobj)
                elif key.data == 'output':
                    raise RuntimeError('unexpected trailing benchmark output')
                else:
                    self.errors.extend(chunk)
                    if len(self.errors) > self.LIMIT:
                        raise RuntimeError('benchmark child diagnostic bound exceeded')
        self.process.wait(timeout=max(0.001, deadline - time.monotonic()))
        if self.process.returncode != 0:
            raise RuntimeError('benchmark child exit/protocol failure')
