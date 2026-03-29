#!/usr/bin/env python3
"""metrics - Application metrics: counters, gauges, histograms, and timers."""
import sys, time, math

class Counter:
    def __init__(self, name): self.name = name; self.value = 0
    def inc(self, n=1): self.value += n
    def reset(self): self.value = 0

class Gauge:
    def __init__(self, name): self.name = name; self.value = 0
    def set(self, v): self.value = v
    def inc(self, n=1): self.value += n
    def dec(self, n=1): self.value -= n

class Histogram:
    def __init__(self, name, buckets=None):
        self.name = name
        self.buckets = sorted(buckets or [0.005,0.01,0.025,0.05,0.1,0.25,0.5,1,2.5,5,10])
        self.counts = [0] * (len(self.buckets) + 1)
        self.sum = 0; self.count = 0
    def observe(self, val):
        self.sum += val; self.count += 1
        for i, b in enumerate(self.buckets):
            if val <= b: self.counts[i] += 1; return
        self.counts[-1] += 1
    @property
    def mean(self): return self.sum / self.count if self.count else 0

class Timer:
    def __init__(self, histogram):
        self.histogram = histogram
        self._start = None
    def __enter__(self):
        self._start = time.perf_counter(); return self
    def __exit__(self, *args):
        self.histogram.observe(time.perf_counter() - self._start)

class Registry:
    def __init__(self): self._metrics = {}
    def counter(self, name):
        if name not in self._metrics: self._metrics[name] = Counter(name)
        return self._metrics[name]
    def gauge(self, name):
        if name not in self._metrics: self._metrics[name] = Gauge(name)
        return self._metrics[name]
    def histogram(self, name, **kw):
        if name not in self._metrics: self._metrics[name] = Histogram(name, **kw)
        return self._metrics[name]
    def snapshot(self):
        return {k: v.value if hasattr(v, 'value') else {"count": v.count, "sum": v.sum, "mean": v.mean} for k, v in self._metrics.items()}

def test():
    r = Registry()
    c = r.counter("requests")
    c.inc(); c.inc(5)
    assert c.value == 6
    g = r.gauge("connections")
    g.set(10); g.dec(3)
    assert g.value == 7
    h = r.histogram("latency", buckets=[0.1, 0.5, 1.0])
    h.observe(0.05); h.observe(0.3); h.observe(0.8)
    assert h.count == 3
    assert abs(h.mean - 0.383) < 0.01
    with Timer(h): time.sleep(0.01)
    assert h.count == 4
    snap = r.snapshot()
    assert snap["requests"] == 6
    print("metrics: all tests passed")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("Usage: metrics.py --test")
