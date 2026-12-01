"""Reloj independiente del dibujo: permite avanzar varios pasos por fotograma."""


class PlaybackClock:
    def __init__(self):
        self.fraction = 0.0

    def reset(self):
        self.fraction = 0.0

    def advance(self, seconds, speed, remaining):
        self.fraction += max(0, seconds) * speed
        count = min(int(self.fraction), remaining)
        self.fraction -= count
        if count == remaining:
            self.fraction = 0.0
        return count
