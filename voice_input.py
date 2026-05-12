from __future__ import annotations

import queue
import threading
import time
from collections import deque
import math
from typing import Optional

try:
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    np = None

try:
    import sounddevice as sd  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    sd = None

try:
    import speech_recognition as sr  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    sr = None


class VoiceState:
    IDLE = "IDLE"
    WARMING_UP = "WARMING_UP"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    RESULT = "RESULT"
    ERROR = "ERROR"


class VoiceInputManager:
    def __init__(
        self,
        sample_rate: int = 16000,
        phrase_time_limit: float = 0.6,
        command_interval_seconds: float = 0.5,
        ring_buffer_seconds: float = 3.5,
        pre_roll_seconds: float = 1.5,
        warmup_seconds: float = 0.8,
        energy_threshold: float = 0.01,
        simulate_lag_seconds: float = 0.0,
    ):
        self.sample_rate = sample_rate
        self.phrase_time_limit = phrase_time_limit
        self.command_interval_seconds = command_interval_seconds
        self.ring_buffer_seconds = ring_buffer_seconds
        self.pre_roll_seconds = pre_roll_seconds
        self.warmup_seconds = warmup_seconds
        self.energy_threshold = energy_threshold
        self.simulate_lag_seconds = simulate_lag_seconds

        self.is_available = bool(sr and sd and np)
        self.error_message = ""

        self._state = VoiceState.IDLE
        self._state_message = ""
        self._state_lock = threading.Lock()
        self._level = 0.0
        self._level_lock = threading.Lock()

        self._commands: queue.Queue[str] = queue.Queue()
        self._audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=60) if np else queue.Queue(maxsize=60)

        self._ring_buffer: deque[bytes] = deque()
        self._ring_size = 0
        self._ring_limit = int(self.ring_buffer_seconds * self.sample_rate * 2)
        self._ring_lock = threading.Lock()

        self._stop_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None
        self._stream: Optional[sd.InputStream] = None
        self._recognizer = sr.Recognizer() if sr else None
        if self._recognizer:
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.energy_threshold = 300

        self._dynamic_threshold = self.energy_threshold
        self._warmup_end = 0.0
        self._result_until = 0.0

    @property
    def state(self) -> str:
        with self._state_lock:
            return self._state

    @property
    def state_message(self) -> str:
        with self._state_lock:
            return self._state_message

    @property
    def level(self) -> float:
        with self._level_lock:
            return self._level

    def start(self) -> bool:
        if not self.is_available:
            missing = []
            if sr is None:
                missing.append("SpeechRecognition")
            if sd is None:
                missing.append("sounddevice")
            if np is None:
                missing.append("numpy")
            self._set_error(f"Missing deps: {', '.join(missing)}")
            return False
        if self._stream:
            return True

        self.error_message = ""
        self._stop_event.clear()
        self._warmup_end = time.monotonic() + self.warmup_seconds
        self._set_state(VoiceState.WARMING_UP, "Warming up mic...")

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                blocksize=0,
                callback=self._audio_callback,
            )
            self._stream.start()
        except Exception as exc:
            self._stream = None
            self._set_error(f"Mic init failed: {exc}")
            return False

        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()
        return True

    def stop(self):
        self._stop_event.set()
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        if self._worker_thread:
            self._worker_thread.join(timeout=1.0)
            self._worker_thread = None
        self._set_state(VoiceState.IDLE, "Voice idle")

    def poll_commands(self) -> list[str]:
        commands: list[str] = []
        while True:
            try:
                commands.append(self._commands.get_nowait())
            except queue.Empty:
                break
        return commands

    def clear_commands(self):
        while True:
            try:
                self._commands.get_nowait()
            except queue.Empty:
                break

    def _set_state(self, state: str, message: str = ""):
        with self._state_lock:
            self._state = state
            self._state_message = message

    def _set_error(self, message: str):
        self.error_message = message
        self._set_state(VoiceState.ERROR, message)

    def _audio_callback(self, indata, frames, time_info, status):
        if self._stop_event.is_set():
            return
        if status:
            self._set_error(f"Mic status: {status}")
            return
        if np is None:
            return

        mono = indata[:, 0].copy()
        rms = self._rms(mono)
        db = 20.0 * math.log10(max(rms, 1e-6))
        level = min(1.0, max(0.0, (db + 50.0) / 50.0))
        with self._level_lock:
            self._level = 0.85 * self._level + 0.15 * level
        try:
            self._audio_queue.put_nowait(mono)
        except queue.Full:
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._audio_queue.put_nowait(mono)
            except queue.Full:
                pass

        pcm_bytes = self._float32_to_int16_bytes(mono)
        with self._ring_lock:
            self._ring_buffer.append(pcm_bytes)
            self._ring_size += len(pcm_bytes)
            while self._ring_size > self._ring_limit:
                popped = self._ring_buffer.popleft()
                self._ring_size -= len(popped)

    def _float32_to_int16_bytes(self, samples) -> bytes:
        if np is None:
            return b""
        clipped = np.clip(samples, -1.0, 1.0)
        int_samples = (clipped * 32767).astype(np.int16)
        return int_samples.tobytes()

    def _get_ring_bytes(self, max_bytes: int) -> bytes:
        with self._ring_lock:
            if not self._ring_buffer:
                return b""
            data = b"".join(self._ring_buffer)
        if len(data) <= max_bytes:
            return data
        return data[-max_bytes:]

    def _rms(self, samples) -> float:
        if np is None or samples is None or len(samples) == 0:
            return 0.0
        return float(np.sqrt(np.mean(np.square(samples))))

    def _worker_loop(self):
        if np is None or self._recognizer is None:
            return

        chunk_samples: list[np.ndarray] = []
        chunk_len = 0
        target_window = min(self.phrase_time_limit, self.command_interval_seconds)
        target_samples = max(1, int(target_window * self.sample_rate))
        noise_accum = 0.0
        noise_count = 0

        while not self._stop_event.is_set():
            if self.state == VoiceState.RESULT and time.monotonic() >= self._result_until:
                self._set_state(VoiceState.LISTENING, "Listening...")
            try:
                block = self._audio_queue.get(timeout=0.1)
            except queue.Empty:
                if self.state == VoiceState.WARMING_UP and time.monotonic() >= self._warmup_end:
                    avg = noise_accum / max(1, noise_count)
                    self._dynamic_threshold = max(self.energy_threshold, avg * 3.0)
                    self._set_state(VoiceState.LISTENING, "Listening...")
                continue

            if self.state == VoiceState.WARMING_UP:
                noise_accum += self._rms(block)
                noise_count += 1
                if time.monotonic() >= self._warmup_end:
                    avg = noise_accum / max(1, noise_count)
                    self._dynamic_threshold = max(self.energy_threshold, avg * 3.0)
                    self._set_state(VoiceState.LISTENING, "Listening...")

            chunk_samples.append(block)
            chunk_len += len(block)
            if chunk_len < target_samples:
                continue

            chunk = np.concatenate(chunk_samples, axis=0)
            if len(chunk) > target_samples:
                chunk = chunk[-target_samples:]
            chunk_samples = []
            chunk_len = 0

            if self._rms(chunk) < self._dynamic_threshold:
                continue

            self._set_state(VoiceState.PROCESSING, "Processing...")
            try:
                if self.simulate_lag_seconds > 0:
                    time.sleep(self.simulate_lag_seconds)

                pre_roll_bytes = self._get_ring_bytes(int(self.pre_roll_seconds * self.sample_rate * 2))
                chunk_bytes = self._float32_to_int16_bytes(chunk)
                audio_bytes = pre_roll_bytes + chunk_bytes
                audio = sr.AudioData(audio_bytes, self.sample_rate, 2)
                text = self._recognizer.recognize_google(audio)
                if text:
                    self._commands.put(text)
                    self._set_state(VoiceState.RESULT, "Heard command")
                    self._result_until = time.monotonic() + 0.6
                else:
                    self._set_state(VoiceState.LISTENING, "Listening...")
            except sr.UnknownValueError:
                self._set_state(VoiceState.LISTENING, "Listening...")
            except Exception as exc:
                self._set_error(f"Speech error: {exc}")
                time.sleep(0.2)
