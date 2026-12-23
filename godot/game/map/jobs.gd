class_name MapJobs
extends RefCounted
## Work done on other threads while the map goes on, a few pieces at once, and what it gives, taken up on
## the main one. Threads that come to a line of GDScript for the first time at the same moment can bring the
## whole game down, as the line is still being made ready then. So the first piece of every kind of work has
## nothing beside it.

## How many pieces of work are under way for everything that has any.
static var under_way := 0
## Whose piece has nothing beside it now, or waits for the others to end; null for nobody.
static var _alone: MapJobs = null
## The lanes with a piece under way: in each only one is at a time, whoever's it is.
static var _taken_lanes := {}

var _most: int
var _lane: String
var _waiting: Array[Callable] = []
var _tasks: Array[int] = []
var _done := []
var _lock := Mutex.new()
var _leaving := false
## The kinds of work begun before, and the first piece of one while it is under way.
var _known := {}
var _first := -1


func _init(most := 3, lane := "") -> void:
	_most = most
	_lane = lane


## Runs `work` on another thread when its turn comes; what it gives comes from `taken`. It may not load
## anything: that waits for the main thread, which may be waiting for it.
func start(work: Callable) -> void:
	_waiting.append(work)
	_go_on()


func busy() -> bool:
	return not (_waiting.is_empty() and _tasks.is_empty() and _done.is_empty())


## How many more could begin at once.
func room() -> int:
	return _most - _tasks.size() - _waiting.size()


## Everything finished since last asked, up to `most` at once. To be asked every frame while it is busy, as what waits
## begins then.
func taken(most := 1000) -> Array:
	_lock.lock()
	var found := _done.slice(0, most)
	_done = _done.slice(most)
	_lock.unlock()
	for task: int in _tasks.filter(func(one: int) -> bool: return WorkerThreadPool.is_task_completed(one)):
		_end(task)
	_go_on()
	return found


## Lets go of what has not begun and waits for the rest. What is made there may itself be waiting for the
## renderer, so that is let go on.
func finish() -> void:
	_leaving = true
	_waiting.clear()
	for task: int in _tasks.duplicate():
		while not WorkerThreadPool.is_task_completed(task):
			RenderingServer.force_sync()
			OS.delay_msec(1)
		_end(task)
	if _alone == self:
		_alone = null


func _end(task: int) -> void:
	WorkerThreadPool.wait_for_task_completion(task)
	_tasks.erase(task)
	under_way -= 1
	_taken_lanes.erase(_lane)
	if task == _first:
		_first = -1
		_alone = null


func _go_on() -> void:
	while _tasks.size() < _most and not _waiting.is_empty() and not _taken_lanes.has(_lane):
		var kind := _waiting[0].get_method()
		var first := not _known.has(kind)
		if first and _alone == null:
			_alone = self
		if _alone != null and (_alone != self or not first or under_way > 0):
			return
		var task := WorkerThreadPool.add_task(_run.bind(_waiting.pop_front()), true)
		_tasks.append(task)
		under_way += 1
		if _lane != "":
			_taken_lanes[_lane] = true
		if first:
			_known[kind] = true
			_first = task


func _run(work: Callable) -> void:
	if _leaving:
		return
	var made: Variant = work.call()
	_lock.lock()
	_done.append(made)
	_lock.unlock()
