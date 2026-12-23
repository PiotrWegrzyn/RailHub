class_name MapJobs
extends RefCounted
## Work done on other threads while the map goes on, a few pieces at once, and what it gives, taken up on
## the main one.

## How many pieces of work are under way for everything that has any.
static var under_way := 0

var _most: int
var _waiting: Array[Callable] = []
var _tasks: Array[int] = []
var _done := []
var _lock := Mutex.new()
var _leaving := false


func _init(most := 3) -> void:
	_most = most


## Runs `work` on another thread when its turn comes; what it gives comes from `taken`. It may not load
## anything: that waits for the main thread, which may be waiting for it.
func start(work: Callable) -> void:
	_waiting.append(work)
	_go_on()


func busy() -> bool:
	return not _tasks.is_empty() or not _done.is_empty()


## How many more could begin at once.
func room() -> int:
	return _most - _tasks.size() - _waiting.size()


## Everything finished since last asked, up to `most` at once.
func taken(most := 1000) -> Array:
	_lock.lock()
	var found := _done.slice(0, most)
	_done = _done.slice(most)
	_lock.unlock()
	_tasks = _tasks.filter(func(task: int) -> bool:
		if not WorkerThreadPool.is_task_completed(task):
			return true
		WorkerThreadPool.wait_for_task_completion(task)
		under_way -= 1
		return false)
	_go_on()
	return found


## Lets go of what has not begun and waits for the rest. What is made there may itself be waiting for the
## renderer, so that is let go on.
func finish() -> void:
	_leaving = true
	_waiting.clear()
	for task in _tasks:
		while not WorkerThreadPool.is_task_completed(task):
			RenderingServer.force_sync()
			OS.delay_msec(1)
		WorkerThreadPool.wait_for_task_completion(task)
		under_way -= 1
	_tasks.clear()


func _go_on() -> void:
	while _tasks.size() < _most and not _waiting.is_empty():
		under_way += 1
		_tasks.append(WorkerThreadPool.add_task(_run.bind(_waiting.pop_front()), true))


func _run(work: Callable) -> void:
	if _leaving:
		return
	var made: Variant = work.call()
	_lock.lock()
	_done.append(made)
	_lock.unlock()
