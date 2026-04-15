"""
High-Performance Async Processing Engine
Handles massive batch operations with queue management and progress tracking
"""

import asyncio
import logging
import os
import queue
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

import aiofiles

logger = logging.getLogger("async_engine")


class TaskStatus(Enum):
    """Task status enumeration"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class ProcessingTask:
    """Individual processing task"""

    task_id: str
    operation: str
    file_path: Path
    priority: int = 5  # 1 = highest, 10 = lowest
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0
    error: Optional[str] = None
    result: Optional[Any] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    retries: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)

    def elapsed_time(self) -> float:
        """Calculate elapsed time"""
        if self.started_at:
            end_time = self.completed_at or time.time()
            return end_time - self.started_at
        return 0.0

    def is_completed(self) -> bool:
        return self.status in [
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        ]


@dataclass
class BatchStats:
    """Batch processing statistics"""

    total_tasks: int = 0
    completed: int = 0
    failed: int = 0
    pending: int = 0
    running: int = 0
    cancelled: int = 0
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    total_bytes_processed: int = 0

    def progress_percentage(self) -> float:
        if self.total_tasks == 0:
            return 0.0
        return (self.completed + self.failed + self.cancelled) / self.total_tasks * 100

    def tasks_per_second(self) -> float:
        elapsed = (self.end_time or time.time()) - self.start_time
        if elapsed == 0:
            return 0.0
        return (self.completed + self.failed) / elapsed

    def estimated_time_remaining(self) -> float:
        """Estimate remaining time in seconds"""
        rate = self.tasks_per_second()
        if rate == 0:
            return 0.0
        remaining = self.total_tasks - (self.completed + self.failed + self.cancelled)
        return remaining / rate


class AsyncProcessingEngine:
    """
    High-performance async processing engine with:
    - Priority queue management
    - Concurrent task execution
    - Progress tracking
    - Error handling with retries
    - Pause/resume capability
    - Memory-efficient streaming
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.max_concurrent = config.get("async_max_concurrent", 10)
        self.max_workers = config.get("async_max_workers", 4)
        self.chunk_size = config.get("async_chunk_size", 8192)
        self.enable_progress = config.get("async_enable_progress", True)

        # Task management
        self.tasks: Dict[str, ProcessingTask] = {}
        self.task_queue: asyncio.PriorityQueue = None
        self.stats = BatchStats()

        # Control flags
        self.is_running = False
        self.is_paused = False

        # Callbacks
        self.progress_callback: Optional[Callable] = None
        self.completion_callback: Optional[Callable] = None

        # Semaphore for concurrency control
        self.semaphore: Optional[asyncio.Semaphore] = None

        logger.info(
            f"AsyncProcessingEngine initialized with {self.max_concurrent} concurrent tasks"
        )

    async def initialize(self):
        """Initialize async resources"""
        self.task_queue = asyncio.PriorityQueue()
        self.semaphore = asyncio.Semaphore(self.max_concurrent)
        logger.info("Async engine initialized")

    async def add_task(self, task: ProcessingTask):
        """Add task to queue"""
        self.tasks[task.task_id] = task
        await self.task_queue.put((task.priority, task.task_id))
        self.stats.total_tasks += 1
        self.stats.pending += 1
        logger.debug(f"Added task {task.task_id} to queue")

    async def process_file_async(
        self, task: ProcessingTask, operation_func: Callable
    ) -> Any:
        """
        Process a single file asynchronously.
        Uses semaphore to control concurrency.
        """
        async with self.semaphore:
            task.status = TaskStatus.RUNNING
            task.started_at = time.time()
            self.stats.running += 1
            self.stats.pending -= 1

            try:
                # Wait if paused
                while self.is_paused:
                    await asyncio.sleep(0.1)

                # Check if file exists
                if not task.file_path.exists():
                    raise FileNotFoundError(f"File not found: {task.file_path}")

                # Get file size for progress tracking
                file_size = task.file_path.stat().st_size

                # Execute operation (run CPU-bound work in executor)
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, operation_func, task.file_path
                )

                # Update task
                task.result = result
                task.status = TaskStatus.COMPLETED
                task.completed_at = time.time()
                task.progress = 100.0

                # Update stats
                self.stats.completed += 1
                self.stats.running -= 1
                self.stats.total_bytes_processed += file_size

                logger.debug(
                    f"Task {task.task_id} completed in {task.elapsed_time():.2f}s"
                )

                # Progress callback
                if self.progress_callback:
                    await self.progress_callback(task, self.stats)

                return result

            except Exception as e:
                logger.error(f"Error processing task {task.task_id}: {e}")
                task.error = str(e)
                task.retries += 1

                # Retry logic
                if task.retries < task.max_retries:
                    logger.info(
                        f"Retrying task {task.task_id} ({task.retries}/{task.max_retries})"
                    )
                    task.status = TaskStatus.PENDING
                    await self.task_queue.put((task.priority, task.task_id))
                    self.stats.pending += 1
                else:
                    task.status = TaskStatus.FAILED
                    task.completed_at = time.time()
                    self.stats.failed += 1

                self.stats.running -= 1
                return None

    async def process_batch(
        self,
        operation_func: Callable,
        progress_callback: Optional[Callable] = None,
        completion_callback: Optional[Callable] = None,
    ):
        """
        Process all tasks in batch with concurrency control.
        """
        self.is_running = True
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback

        logger.info(f"Starting batch processing of {self.stats.total_tasks} tasks")

        # Create workers
        workers = []
        for _ in range(min(self.max_concurrent, self.stats.total_tasks)):
            worker = asyncio.create_task(self._worker(operation_func))
            workers.append(worker)

        # Wait for all tasks to complete
        await self.task_queue.join()

        # Stop workers
        for _ in workers:
            await self.task_queue.put((999, None))  # Sentinel value

        await asyncio.gather(*workers)

        self.is_running = False
        self.stats.end_time = time.time()

        logger.info(
            f"Batch processing completed: {self.stats.completed} succeeded, "
            f"{self.stats.failed} failed in {self.stats.end_time - self.stats.start_time:.2f}s"
        )

        # Completion callback
        if self.completion_callback:
            await self.completion_callback(self.stats)

    async def _worker(self, operation_func: Callable):
        """Worker coroutine that processes tasks from queue"""
        while True:
            priority, task_id = await self.task_queue.get()

            # Sentinel value to stop worker
            if task_id is None:
                self.task_queue.task_done()
                break

            task = self.tasks.get(task_id)
            if task and not task.is_completed():
                await self.process_file_async(task, operation_func)

            self.task_queue.task_done()

    async def pause(self):
        """Pause processing"""
        self.is_paused = True
        logger.info("Processing paused")

    async def resume(self):
        """Resume processing"""
        self.is_paused = False
        logger.info("Processing resumed")

    async def cancel_all(self):
        """Cancel all pending tasks"""
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                task.status = TaskStatus.CANCELLED
                self.stats.pending -= 1
                self.stats.cancelled += 1

        logger.info(f"Cancelled {self.stats.cancelled} pending tasks")

    async def stream_file_content(self, file_path: Path) -> AsyncIterator[bytes]:
        """
        Stream file content in chunks (memory-efficient for large files).
        """
        async with aiofiles.open(file_path, "rb") as f:
            while chunk := await f.read(self.chunk_size):
                yield chunk

    async def copy_file_async(self, source: Path, destination: Path):
        """
        Async file copy with progress tracking.
        """
        file_size = source.stat().st_size
        bytes_copied = 0

        async with aiofiles.open(source, "rb") as src:
            async with aiofiles.open(destination, "wb") as dst:
                while chunk := await src.read(self.chunk_size * 128):  # 1MB chunks
                    await dst.write(chunk)
                    bytes_copied += len(chunk)

                    # Progress update
                    if self.enable_progress:
                        progress = (bytes_copied / file_size) * 100
                        logger.debug(f"Copy progress: {progress:.1f}%")

    def get_task_status(self, task_id: str) -> Optional[ProcessingTask]:
        """Get status of specific task"""
        return self.tasks.get(task_id)

    def get_stats(self) -> BatchStats:
        """Get current batch statistics"""
        return self.stats

    def get_active_tasks(self) -> List[ProcessingTask]:
        """Get all active (running) tasks"""
        return [t for t in self.tasks.values() if t.status == TaskStatus.RUNNING]

    def get_failed_tasks(self) -> List[ProcessingTask]:
        """Get all failed tasks"""
        return [t for t in self.tasks.values() if t.status == TaskStatus.FAILED]

    def reset(self):
        """Reset engine state"""
        self.tasks.clear()
        self.stats = BatchStats()
        self.is_running = False
        self.is_paused = False
        logger.info("Engine reset")


class BatchProcessor:
    """
    High-level batch processor with common operations.
    Wraps AsyncProcessingEngine for convenience.
    """

    def __init__(self, config: Dict[str, Any]):
        self.engine = AsyncProcessingEngine(config)
        self.config = config

    async def process_directory(
        self,
        directory: Path,
        operation: Callable,
        pattern: str = "*",
        recursive: bool = True,
    ) -> BatchStats:
        """
        Process all files in directory matching pattern.
        """
        await self.engine.initialize()

        # Collect files
        if recursive:
            files = list(directory.rglob(pattern))
        else:
            files = list(directory.glob(pattern))

        files = [f for f in files if f.is_file()]

        logger.info(f"Found {len(files)} files to process in {directory}")

        # Create tasks
        for i, file_path in enumerate(files):
            task = ProcessingTask(
                task_id=f"task_{i}",
                operation="process",
                file_path=file_path,
                priority=5,
            )
            await self.engine.add_task(task)

        # Process batch
        await self.engine.process_batch(operation)

        return self.engine.get_stats()

    async def process_file_list(
        self,
        file_paths: List[Path],
        operation: Callable,
        priorities: Optional[List[int]] = None,
    ) -> BatchStats:
        """
        Process specific list of files.
        """
        await self.engine.initialize()

        # Create tasks
        for i, file_path in enumerate(file_paths):
            priority = priorities[i] if priorities and i < len(priorities) else 5
            task = ProcessingTask(
                task_id=f"task_{i}",
                operation="process",
                file_path=file_path,
                priority=priority,
            )
            await self.engine.add_task(task)

        # Process batch
        await self.engine.process_batch(operation)

        return self.engine.get_stats()


# Convenience functions


async def process_files_async(
    file_paths: List[Path], operation: Callable, config: Dict[str, Any]
) -> BatchStats:
    """
    Simple async file processing.
    """
    processor = BatchProcessor(config)
    return await processor.process_file_list(file_paths, operation)


async def process_directory_async(
    directory: Path,
    operation: Callable,
    config: Dict[str, Any],
    pattern: str = "*",
    recursive: bool = True,
) -> BatchStats:
    """
    Simple async directory processing.
    """
    processor = BatchProcessor(config)
    return await processor.process_directory(directory, operation, pattern, recursive)
