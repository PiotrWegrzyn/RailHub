"""Paints the map's chunks in web workers, each running a Python of its own with a copy of the
pixel world (railroads.ui.pixel.copies), so in a browser, where Python can't start threads, no
frame stops to paint a chunk and several chunks are painted at once.

The page starts the workers (web/painter.js) while it loads and hands them over as
window.railroadsPainters (web/index.html), which posts messages to them and keeps what they send
back until it is taken. The workers paint for the map shown last: its painter sends them its
world as the map is made, while a game loads, then whatever changed in it before any chunk asked
for after the change, and hands them the chunks the frames want, the most wanted first and a
couple to each at a time, so a worker starts the next the moment one is done.

WorkerPainter has the interface of railroads.ui.pixel.chunk_painter.Painter. Until a worker is ready,
and if every worker fails, chunks are painted on the frames the way Painter does there; a chunk a
worker could not paint is painted on a frame too."""

import itertools
import json
import sys
import weakref
from collections.abc import Hashable
from functools import cache
from typing import Any, Protocol

import numpy as np

from railroads.ui.pixel.chunk_painter import PaintJob, PaintQueue
from railroads.ui.pixel.copies import ChunkJob, Seen, update_message, world_message
from railroads.ui.pixel.world import PixelWorld
from railroads.version import VERSION

if sys.platform == "emscripten":
    import js
    from pyodide.ffi import to_js

# Jobs a worker holds at once: the one it paints and the one it starts as soon as that is done.
JOBS_PER_WORKER = 2

type Message = dict[str, Any]
# A train page a worker drew: its RGBA pixels and each picture's x, y, width, height and anchor.
type TrainPageDone = tuple[np.ndarray, dict[int, tuple[int, int, int, int, int, int]]]
type Done = tuple[Hashable, object, BaseException | None]


class Page(Protocol):
    """The workers as the page holds them. Messages are dicts of plain values and bytes: posted
    to one worker by its number, and taken back from all of them, each naming its `worker` and
    what `kind` of message it is."""

    @property
    def count(self) -> int: ...

    def post(self, worker: int, message: Message) -> None: ...

    def take(self) -> list[Message]: ...


class Workers:
    """The page's workers, which paint for one painter at a time: the painter of the map shown
    last, which is handed everything they send."""

    def __init__(self, page: Page) -> None:
        self.page = page
        # Workers that have started and not failed, in the order they started, and those that
        # failed.
        self.ready: list[int] = []
        self.dead: set[int] = set()
        self._painter: weakref.ref[WorkerPainter] | None = None
        self._worlds = itertools.count(1)
        # Train pages asked for (ask_page) by their job numbers, each with its key and worker,
        # and those drawn, by key: their pixels and each picture's place, or None if the worker
        # could not draw one.
        self._pages_asked: dict[int, tuple[Hashable, int]] = {}
        self.pages: dict[Hashable, TrainPageDone | None] = {}
        self._page_jobs = itertools.count()
        self._next_worker = 0
        # Which worker draws each look's pages, and so keeps its drawings (trains.DRAWINGS).
        self._drawers: dict[Hashable, int] = {}

    def ask_page(self, key: Hashable, look: Hashable, message: bytes) -> bool:
        """Asks a worker to draw a train look's page (copies.train_page) from its pickled
        `message`, kept in `pages` by `key` once drawn; returns whether a worker was asked. Every
        page of a `look` is asked of the same worker, which only shrinks what it drew before."""
        if not self.ready:
            return False
        worker = self._drawers.get(look)
        if worker not in self.ready:
            worker = self._drawers[look] = self.ready[self._next_worker % len(self.ready)]
            self._next_worker += 1
        job = next(self._page_jobs)
        try:
            self.page.post(worker, {"kind": "train page", "job": job, "data": message})
        except Exception as error:  # noqa: BLE001 - the frames draw the page instead
            print(f"A worker can't be asked for a train page: {error}", file=sys.stderr)
            return False
        self._pages_asked[job] = (key, worker)
        return True

    def _heard_page(self, message: Message) -> None:
        """Keeps a train page a worker drew, or that it could not."""
        asked = self._pages_asked.pop(message.get("job"), None)
        if asked is None:
            return
        key, _ = asked
        if message["kind"] == "train page":
            pixels = _pixels(message)
            if pixels is not None:
                spots = {
                    index: tuple(spot) for index, spot in enumerate(json.loads(message["spots"]))
                }
                self.pages[key] = (pixels, spots)  # type: ignore[assignment]
                return
        print(f"A worker could not draw a train page: {message.get('error')}", file=sys.stderr)
        self.pages[key] = None

    @property
    def painter(self) -> WorkerPainter | None:
        return None if self._painter is None else self._painter()

    def serve(self, painter: WorkerPainter) -> int:
        """Has the workers paint for `painter` from now on, and no longer for the one before;
        returns the number `painter`'s world goes by."""
        previous = self.painter
        self._painter = weakref.ref(painter)
        if previous is not None:
            previous.dropped()
        return next(self._worlds)

    def poll(self) -> None:
        """Takes what the workers sent and hands it to the painter they paint for. A worker
        running another version of the game, as a browser may keep an older web/painter.js for a
        while after a new one is published, counts as failed: it could not take this one's
        world."""
        for message in self.page.take():
            worker, kind = message["worker"], message["kind"]
            if kind in ("train page", "train page failed"):
                self._heard_page(message)
                continue
            if kind == "ready" and message.get("version") != VERSION:
                error = f"it runs version {message.get('version')}, not {VERSION}"
                message = {"worker": worker, "kind": "dead", "error": error}
                kind = "dead"
            if kind == "ready":
                self.ready.append(worker)
            elif kind == "dead":
                self.dead.add(worker)
                if worker in self.ready:
                    self.ready.remove(worker)
                for job, (key, holder) in list(self._pages_asked.items()):
                    if holder == worker:
                        del self._pages_asked[job]
                        self.pages[key] = None
                print(f"A painting worker failed: {message.get('error')}", file=sys.stderr)
            painter = self.painter
            if painter is not None:
                painter.heard(message)


class WorkerPainter:
    """Paints chunks (railroads.ui.pixel.copies.ChunkJob) in the page's workers, with the
    interface of railroads.ui.pixel.chunk_painter.Painter."""

    def __init__(self, world: PixelWorld, workers: Workers) -> None:
        self._world = world
        self._workers = workers
        self._queue = PaintQueue()
        # The workers sent this world, ready or still starting, and what they have seen of its
        # changes.
        self._holding: set[int] = set()
        self._seen = Seen.now(world)
        # Jobs given to workers by their numbers, each with its key and its worker.
        self._given: dict[int, tuple[Hashable, PaintJob, int]] = {}
        self._numbers = itertools.count()
        # Jobs a worker could not paint, to paint on the frames instead.
        self._failed: list[tuple[Hashable, PaintJob]] = []
        self._number = workers.serve(self)
        workers.poll()
        # Sent as the map is made, while a game loads, the world waits in the messages of
        # workers still starting until they can take it up, rather than stalling a frame of the
        # map when they are ready.
        self._send_world()

    @property
    def threaded(self) -> bool:
        """Whether workers paint, so the frames need not."""
        return bool(self._painting())

    def want(self, key: Hashable, work: ChunkJob, urgent: bool, now: float) -> None:
        """Asks for a chunk, or asks again for one already waiting; one being painted, or
        painted and not yet taken, is left alone."""
        queue = self._queue
        queue.now = max(queue.now, now)
        if self._taken(key):
            return
        queue.ask(key, work, urgent, now)
        self._give_out()

    def waiting(self) -> int:
        queue = self._queue
        return len(queue.jobs) + len(self._given) + len(self._failed) + (queue.busy is not None)

    def finished(self) -> list[Done]:
        """The chunks painted since last asked, each with its error if it failed."""
        if self._workers.painter is self:
            self._workers.poll()
            self._give_out()
        if self._failed:
            self._queue.run(*self._failed.pop(0))
        done, self._queue.done = self._queue.done, []
        return done

    def work_once(self, now: float) -> None:
        """Paints the most wanted chunk on the calling frame; for while no worker paints."""
        self._queue.work_once(now)

    def heard(self, message: Message) -> None:
        """Takes in a message from a worker (Workers.poll)."""
        worker, kind = message["worker"], message["kind"]
        if kind == "ready":
            self._give_out()
        elif kind == "dead":
            self._lose(worker)
        elif message.get("world") == self._number and message.get("job") in self._given:
            key, job, _ = self._given.pop(message["job"])
            pixels = _pixels(message) if kind == "painted" else None
            if pixels is None:
                error = message.get("error", "pixels of the wrong size")
                print(f"A worker could not paint {job.work}: {error}", file=sys.stderr)
                self._failed.append((key, job))
            else:
                self._queue.done.append((key, pixels, None))
            self._give_out()

    def dropped(self) -> None:
        """Gives up the workers to another painter; jobs given to them wait to be painted on
        the frames."""
        self._holding.clear()
        for key, job, _ in self._given.values():
            self._queue.jobs.setdefault(key, job)
        self._given.clear()

    def _painting(self) -> list[int]:
        """The workers holding this world that are ready to paint it."""
        return [worker for worker in self._workers.ready if worker in self._holding]

    def _taken(self, key: Hashable) -> bool:
        """Whether a chunk is being painted, or painted and not yet taken."""
        queue = self._queue
        return (
            key == queue.busy
            or any(key == done[0] for done in queue.done)
            or any(key == given[0] for given in self._given.values())
            or any(key == failed[0] for failed in self._failed)
        )

    def _send_world(self) -> None:
        """Sends the world as it is now to every worker that has not failed."""
        workers = [w for w in range(self._workers.page.count) if w not in self._workers.dead]
        if not workers:
            return
        self._seen = Seen.now(self._world)
        try:
            message = {"kind": "world", "world": self._number, "data": world_message(self._world)}
        except Exception as error:  # noqa: BLE001 - the frames paint instead
            print(f"The workers can't be sent the map: {error}", file=sys.stderr)
            return
        for worker in workers:
            if self._post(worker, message):
                self._holding.add(worker)

    def _post(self, worker: int, message: Message) -> bool:
        """Posts a message to a worker, which paints no more of this world if it can't be
        posted to; returns whether it was."""
        try:
            self._workers.page.post(worker, message)
        except Exception as error:  # noqa: BLE001 - other workers or the frames paint instead
            print(
                f"A painting worker can't be sent the map's {message['kind']}: {error}",
                file=sys.stderr,
            )
            self._lose(worker)
            return False
        return True

    def _lose(self, worker: int) -> None:
        """Takes back the jobs of a worker that failed, for others or the frames to paint."""
        self._holding.discard(worker)
        for number, (key, job, holder) in list(self._given.items()):
            if holder == worker:
                del self._given[number]
                self._queue.jobs.setdefault(key, job)

    def catch_up(self) -> None:
        """Sends the workers holding the world whatever changed in it since they last heard. A
        chunk asked for after a change does this first anyway; called on a frame of its own, it
        keeps that frame from pickling the change on top of the work that made it."""
        seen, self._seen = self._seen, Seen.now(self._world)
        if not self._holding:
            return
        message = update_message(self._world, seen)
        if message is None:
            return
        update = {"kind": "update", "world": self._number, "data": message}
        for worker in sorted(self._holding):
            self._post(worker, update)

    def _give_out(self) -> None:
        """Gives the most wanted jobs to workers with room for more."""
        queue = self._queue
        if not queue.jobs or self._workers.painter is not self or not self._room():
            return
        self.catch_up()
        load = self._load()
        while load:
            worker = min(load, key=load.__getitem__)
            if load[worker] >= JOBS_PER_WORKER:
                return
            taken = queue.most_wanted()
            if taken is None:
                return
            key, job = taken
            number = next(self._numbers)
            self._given[number] = (key, job, worker)
            chunk: ChunkJob = job.work
            drawing = [*chunk.drawing]
            message = {"kind": "paint", "world": self._number, "job": number, "chunk": drawing}
            if self._post(worker, message):
                load[worker] += 1
            else:
                del load[worker]

    def _load(self) -> dict[int, int]:
        """How many jobs each worker painting this world holds."""
        load = dict.fromkeys(self._painting(), 0)
        for _, _, worker in self._given.values():
            if worker in load:
                load[worker] += 1
        return load

    def _room(self) -> bool:
        """Whether a worker painting this world has room for another job."""
        return any(jobs < JOBS_PER_WORKER for jobs in self._load().values())


def _pixels(message: Message) -> np.ndarray | None:
    """The chunk a worker painted, or None if its pixels don't fill the shape it gave."""
    pixels = np.frombuffer(message["pixels"], dtype=np.uint8)
    shape = tuple(message["shape"])
    if len(shape) != 3 or shape[2] != 4 or pixels.size != np.prod(shape):
        return None
    return pixels.reshape(shape)


def _address(array: np.ndarray) -> int:
    """Where an array's data starts in Python's memory, as a number never below zero."""
    return int(array.__array_interface__["data"][0])


class _PageObject:
    """The page's own object holding its workers (window.railroadsPainters), with messages
    turned from Python and back. The page copies bytes between Python's memory and the workers
    by their address in it: Pyodide's own conversions read an address past 2 GiB as a negative
    number, so once Python's memory grows that far they copy the wrong bytes, which no worker
    can take up, or fail inside a frame."""

    def __init__(self, page: Any) -> None:
        self._page = page

    @property
    def count(self) -> int:
        return int(self._page.count)

    def post(self, worker: int, message: Message) -> None:
        data = message.get("data")
        plain = {key: value for key, value in message.items() if key != "data"}
        converted = to_js(plain, dict_converter=js.Object.fromEntries)
        if data is None:
            self._page.post(worker, converted)
        else:
            view = np.frombuffer(data, dtype=np.uint8)
            self._page.post(worker, converted, _address(view), view.size)

    def take(self) -> list[Message]:
        return [self._taken(message) for message in self._page.take()]

    def _taken(self, message: Any) -> Message:
        """A message from a worker, its pixels, if it has any, copied into an array; a chunk
        whose pixels can't be is painted on a frame instead."""
        buffer = getattr(message, "pixels", None)
        if buffer is None:
            return message.to_py()
        del message.pixels
        taken: Message = message.to_py()
        try:
            pixels = np.empty(int(buffer.byteLength), dtype=np.uint8)
            self._page.copy(buffer, _address(pixels))
        except Exception as error:  # noqa: BLE001 - the frames paint the chunk instead
            return taken | {"kind": "failed", "error": f"its pixels could not be taken: {error}"}
        return taken | {"pixels": pixels}


@cache
def page_workers() -> Workers | None:
    """The workers the page started, if this runs in a page that started any."""
    if sys.platform != "emscripten":
        return None
    page = getattr(js, "railroadsPainters", None)
    if page is None or not int(page.count):
        return None
    return Workers(_PageObject(page))
