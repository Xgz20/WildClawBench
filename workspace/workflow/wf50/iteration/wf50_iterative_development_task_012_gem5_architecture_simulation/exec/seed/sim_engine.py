"""Minimal event-driven simulation engine inspired by gem5.

Provides core simulation infrastructure:
- EventQueue: Priority-based event scheduling and execution
- SimObject: Base class for all simulation components
- Port: Connection interface between SimObjects
- Stats: Statistics collection and reporting
"""


class Event:
    """A scheduled simulation event."""

    def __init__(self, tick, callback, name=""):
        self.tick = tick
        self.callback = callback
        self.name = name

    def __repr__(self):
        return f"Event({self.name}@{self.tick})"


class EventQueue:
    """Priority queue for simulation events, ordered by tick."""

    def __init__(self):
        self.events = []
        self.current_tick = 0

    def schedule(self, event):
        """Insert event in tick-sorted order."""
        self.events.append(event)
        self.events.sort(key=lambda e: e.tick)

    def deschedule(self, event):
        """Remove a scheduled event."""
        if event in self.events:
            self.events.remove(event)

    def run(self, max_ticks=None):
        """Execute events until queue is empty or max_ticks reached."""
        while self.events:
            event = self.events.pop(0)
            if max_ticks and event.tick > max_ticks:
                break
            self.current_tick = event.tick
            event.callback()
        return self.current_tick

    def empty(self):
        return len(self.events) == 0


class Stats:
    """Statistics collection system."""

    def __init__(self):
        self._stats = {}

    def register(self, name, initial=0):
        """Register a new statistic."""
        self._stats[name] = initial

    def set(self, name, value):
        """Set a statistic to a specific value."""
        self._stats[name] = value

    def increment(self, name, amount=1):
        """Increment a statistic."""
        self._stats[name] = self._stats.get(name, 0) + amount

    def get(self, name):
        """Get a statistic value."""
        return self._stats.get(name, 0)

    def dump(self):
        """Return all statistics as a dictionary."""
        return dict(self._stats)

    def report(self, prefix=""):
        """Print all statistics."""
        for name, value in sorted(self._stats.items()):
            if isinstance(value, float):
                print(f"{prefix}{name}: {value:.4f}")
            else:
                print(f"{prefix}{name}: {value}")


class Port:
    """Communication port between SimObjects."""

    def __init__(self, name, owner):
        self.name = name
        self.owner = owner
        self.peer = None

    def connect(self, other):
        """Connect this port to another port."""
        self.peer = other
        other.peer = self

    def send(self, packet):
        """Send a packet to the peer port."""
        if self.peer:
            return self.peer.recv(packet)
        return None

    def recv(self, packet):
        """Receive a packet (override in subclass)."""
        return self.owner.handle_packet(packet)


class Packet:
    """Memory request/response packet."""

    def __init__(self, addr, size=64, is_write=False, data=None):
        self.addr = addr
        self.size = size
        self.is_write = is_write
        self.data = data
        self.latency = 0


class SimObject:
    """Base class for all simulation objects."""

    def __init__(self, name, event_queue, stats):
        self.name = name
        self.event_queue = event_queue
        self.stats = stats

    def handle_packet(self, packet):
        """Handle incoming packet (override in subclass)."""
        return packet

    def schedule_event(self, delay, callback, name=""):
        """Schedule an event relative to current tick."""
        tick = self.event_queue.current_tick + delay
        event = Event(tick, callback, name)
        self.event_queue.schedule(event)
        return event


if __name__ == "__main__":
    # Basic self-test
    eq = EventQueue()
    stats = Stats()
    stats.register("test_count", 0)

    def inc():
        stats.increment("test_count")

    eq.schedule(Event(10, inc, "e1"))
    eq.schedule(Event(5, inc, "e2"))
    eq.schedule(Event(20, inc, "e3"))

    final_tick = eq.run()
    assert final_tick == 20
    assert stats.get("test_count") == 3
    print("sim_engine self-test passed.")
