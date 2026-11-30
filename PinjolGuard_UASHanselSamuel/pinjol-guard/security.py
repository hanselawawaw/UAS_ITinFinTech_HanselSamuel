"""Pembatasan percobaan login (anti brute-force) sederhana, di memori."""
import time


class LoginThrottle:
    def __init__(self, max_fails=5, lock_seconds=300):
        self.max_fails, self.lock_seconds = max_fails, lock_seconds
        self._state = {}  # kunci -> (jumlah_gagal, terkunci_sampai)

    def terkunci(self, kunci):
        gagal, sampai = self._state.get(kunci, (0, 0.0))
        if sampai and time.time() < sampai:
            return True
        if sampai and time.time() >= sampai:
            self._state.pop(kunci, None)
        return False

    def gagal(self, kunci):
        n, _ = self._state.get(kunci, (0, 0.0))
        n += 1
        sampai = time.time() + self.lock_seconds if n >= self.max_fails else 0.0
        self._state[kunci] = (n, sampai)

    def berhasil(self, kunci):
        self._state.pop(kunci, None)
