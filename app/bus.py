import queue
import threading


class EventBus:
    def __init__(self) -> None:
        self._global_subscribers: list[queue.Queue] = []
        self._invoice_subscribers: dict[str, list[queue.Queue]] = {}
        self._lock = threading.Lock()

    def subscribe_global(self) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        with self._lock:
            self._global_subscribers.append(q)
        return q

    def subscribe_invoice(self, uid: str) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        with self._lock:
            self._invoice_subscribers.setdefault(uid, []).append(q)
        return q

    def unsubscribe_global(self, q: queue.Queue) -> None:
        with self._lock:
            self._global_subscribers.remove(q)

    def unsubscribe_invoice(self, uid: str, q: queue.Queue) -> None:
        with self._lock:
            subscribers = self._invoice_subscribers.get(uid, [])
            subscribers.remove(q)
            if not subscribers:
                del self._invoice_subscribers[uid]

    def publish_global(self) -> None:
        with self._lock:
            for q in self._global_subscribers:
                q.put("refresh")

    def publish_invoice(self, uid: str) -> None:
        with self._lock:
            for q in self._invoice_subscribers.get(uid, []):
                q.put("refresh")


bus = EventBus()
