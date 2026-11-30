"""Rainbow Robotics RB external-script TCP client (RB Manual v3.9, Appendix E).

Connection / feedback only: this module does not issue robot motion commands.
"""
from __future__ import annotations

import socket
import struct
import threading
import time
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RBFeedback:
    joints_deg: tuple[float, ...]
    tcp: tuple[float, ...]  # x,y,z (mm), rx,ry,rz (deg)
    timestamp: float


class RBClient:
    HEADER_SIZE = 4
    MIN_DATA_SIZE = 25 * 4  # offset 24 inclusive
    MAX_DATA_SIZE = 8192

    def __init__(self, host: str = '192.168.1.73', command_port: int = 5000,
                 data_port: int = 5001, request_interval: float = 0.05):
        if request_interval <= 0:
            raise ValueError('request_interval must be positive')
        self.host = host
        self.command_port = command_port
        self.data_port = data_port
        self.request_interval = request_interval
        self._command: Optional[socket.socket] = None
        self._data: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._feedback: Optional[RBFeedback] = None
        self._error: Optional[str] = None
        self._command_connected = False
        self._data_connected = False
        self._command_lock = threading.Lock()

    @property
    def command_connected(self) -> bool:
        with self._lock:
            return self._command_connected

    @property
    def data_connected(self) -> bool:
        with self._lock:
            return self._data_connected

    @property
    def last_error(self) -> Optional[str]:
        with self._lock:
            return self._error

    def get_feedback(self) -> Optional[RBFeedback]:
        with self._lock:
            return self._feedback

    def connect(self, timeout: float = 3.0) -> None:
        self.disconnect()
        self._stop.clear()
        try:
            command = socket.create_connection((self.host, self.command_port), timeout)
            command.settimeout(timeout)
            self._command = command
            with self._lock:
                self._command_connected = True
            data = socket.create_connection((self.host, self.data_port), timeout)
            data.settimeout(1.0)
            self._data = data
            with self._lock:
                self._data_connected = True
                self._error = None
                self._feedback = None
            self._thread = threading.Thread(target=self._receive_loop, daemon=True,
                                            name='RB-feedback')
            self._thread.start()
        except Exception:
            self.disconnect()
            raise

    def disconnect(self) -> None:
        self._stop.set()
        for sock in (self._data, self._command):
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    sock.close()
                except OSError:
                    pass
        self._data = None
        self._command = None
        thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None
        with self._lock:
            self._data_connected = False
            self._command_connected = False

    @staticmethod
    def parse_frame(frame: bytes) -> RBFeedback:
        if len(frame) < 4 or frame[0] != 0x24 or frame[3] != 0x03:
            raise ValueError('invalid RB frame header')
        size = int.from_bytes(frame[1:3], 'little')
        if len(frame) != size + 4 or size < RBClient.MIN_DATA_SIZE:
            raise ValueError('invalid RB frame size')
        joints = struct.unpack_from('<6f', frame, 4 + 1 * 4)
        tcp = struct.unpack_from('<6f', frame, 4 + 19 * 4)
        return RBFeedback(joints, tcp, time.monotonic())

    def _receive_loop(self) -> None:
        sock = self._data
        if sock is None:
            return
        buffer = bytearray()
        awaiting_response = False
        last_request = 0.0
        try:
            while not self._stop.is_set():
                now = time.monotonic()
                if not awaiting_response:
                    sock.sendall(b'reqdata')
                    awaiting_response = True
                    last_request = now
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    if time.monotonic() - last_request > 2.0:
                        raise TimeoutError('RB reqdata response timeout')
                    continue
                if not chunk:
                    raise ConnectionError('RB data port disconnected')
                buffer.extend(chunk)
                if len(buffer) > self.MAX_DATA_SIZE * 2:
                    raise ValueError('RB receive buffer overflow')
                while len(buffer) >= 4:
                    if buffer[0] != 0x24:
                        del buffer[:1]
                        continue
                    if buffer[3] != 0x03:
                        del buffer[:1]
                        continue
                    payload_size = int.from_bytes(buffer[1:3], 'little')
                    if not self.MIN_DATA_SIZE <= payload_size <= self.MAX_DATA_SIZE:
                        del buffer[:1]
                        continue
                    total_size = payload_size + 4
                    if len(buffer) < total_size:
                        break
                    frame = bytes(buffer[:total_size])
                    del buffer[:total_size]
                    feedback = self.parse_frame(frame)
                    with self._lock:
                        self._feedback = feedback
                    awaiting_response = False
                if not awaiting_response:
                    delay = self.request_interval - (time.monotonic() - last_request)
                    if delay > 0:
                        self._stop.wait(delay)
        except (OSError, ValueError, TimeoutError, ConnectionError) as exc:
            if not self._stop.is_set():
                with self._lock:
                    self._error = str(exc)
        finally:
            with self._lock:
                self._data_connected = False
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

    def send_command(self, command: str) -> None:
        """For later use. Sends only caller-supplied external-script text."""
        if not self.command_connected or self._command is None:
            raise ConnectionError('RB command port is not connected')
        with self._command_lock:
            try:
                self._command.sendall(command.encode('ascii'))
            except OSError:
                with self._lock:
                    self._command_connected = False
                raise

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.disconnect()
