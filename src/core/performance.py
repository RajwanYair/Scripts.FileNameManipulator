"""
Universal Project - Enhanced Performance Optimization Framework v10.0.0
Provides advanced caching, async operations, memory management, and real-time performance monitoring.
"""
import asyncio
import functools
import time
import psutil
import threading
import gc
import weakref
from typing import Any, Dict, Optional, Callable, Union, List, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from collections import defaultdict, OrderedDict, deque
import json
import sys
import sqlite3
import concurrent.futures
from datetime import datetime, timedelta
import logging

try:
    import aiofiles
    AIOFILES_AVAILABLE = True
except ImportError:
    AIOFILES_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

from src.core.logging_framework import get_logger


@dataclass
class PerformanceMetrics:
    """Enhanced performance metrics collection."""
    function_name: str
    execution_time: float
    memory_usage: float
    cpu_usage: float
    timestamp: float
    parameters: Dict[str, Any] = field(default_factory=dict)
    result_size: Optional[int] = None
    cache_hit: bool = False
    async_operation: bool = False
    thread_id: Optional[str] = None
    correlation_id: Optional[str] = None
    error_count: int = 0
    retry_count: int = 0


@dataclass
class SystemMetrics:
    """Enhanced system-wide performance metrics."""
    cpu_percent: float
    memory_percent: float
    memory_available: int
    memory_used: int
    disk_usage: Dict[str, float]
    network_io: Dict[str, int]
    process_count: int
    timestamp: float
    swap_usage: Optional[float] = None
    load_average: Optional[Tuple[float, float, float]] = None
    open_files: Optional[int] = None
    threads: Optional[int] = None


@dataclass 
class CacheMetrics:
    """Cache performance metrics."""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size: int = 0
    max_size: int = 0
    hit_rate: float = 0.0
    memory_usage: int = 0
    average_access_time: float = 0.0
    
    def update_hit_rate(self) -> None:
        """Update hit rate calculation."""
        total = self.hits + self.misses
        self.hit_rate = (self.hits / total) if total > 0 else 0.0


class AdvancedLRUCache:
    """
    Enhanced LRU Cache with memory management, metrics, and time-based expiration.
    """
    
    def __init__(self, maxsize: int = 1000, ttl: Optional[int] = None, 
                 memory_limit: Optional[int] = None):
        self.maxsize = maxsize
        self.ttl = ttl  # Time to live in seconds
        self.memory_limit = memory_limit  # Memory limit in bytes
        self._cache = OrderedDict()
        self._timestamps = {}
        self._access_times = deque(maxlen=1000)  # Track recent access times
        self._lock = threading.RLock()
        self._metrics = CacheMetrics(max_size=maxsize)
        self.logger = get_logger(f"{__name__}.LRUCache")
        
    def get(self, key: Any) -> Optional[Any]:
        """Get item from cache with TTL checking."""
        start_time = time.time()
        
        with self._lock:
            if key not in self._cache:
                self._metrics.misses += 1
                self._metrics.update_hit_rate()
                return None
                
            # Check TTL expiration
            if self.ttl and key in self._timestamps:
                if time.time() - self._timestamps[key] > self.ttl:
                    self._remove_key(key)
                    self._metrics.misses += 1
                    self._metrics.update_hit_rate()
                    return None
                    
            # Move to end (most recently used)
            value = self._cache[key]
            self._cache.move_to_end(key)
            
            self._metrics.hits += 1
            self._metrics.update_hit_rate()
            
            # Track access time
            access_time = time.time() - start_time
            self._access_times.append(access_time)
            self._update_average_access_time()
            
            return value
            
    def put(self, key: Any, value: Any) -> None:
        """Put item in cache with memory and size management."""
        with self._lock:
            current_time = time.time()
            
            # Check memory usage if limit is set
            if self.memory_limit:
                value_size = sys.getsizeof(value)
                if self._get_memory_usage() + value_size > self.memory_limit:
                    self._evict_for_memory(value_size)
                    
            # Remove old entry if exists
            if key in self._cache:
                self._remove_key(key)
                
            # Add new entry
            self._cache[key] = value
            if self.ttl:
                self._timestamps[key] = current_time
                
            # Evict if over size limit
            while len(self._cache) > self.maxsize:
                self._evict_lru()
                
            self._metrics.size = len(self._cache)
            self._metrics.memory_usage = self._get_memory_usage()
            
    def _remove_key(self, key: Any) -> None:
        """Remove key and associated data."""
        if key in self._cache:
            del self._cache[key]
        if key in self._timestamps:
            del self._timestamps[key]
            
    def _evict_lru(self) -> None:
        """Evict least recently used item."""
        if self._cache:
            key = next(iter(self._cache))
            self._remove_key(key)
            self._metrics.evictions += 1
            
    def _evict_for_memory(self, needed_size: int) -> None:
        """Evict items to free up memory."""
        while (self._get_memory_usage() + needed_size > self.memory_limit 
               and self._cache):
            self._evict_lru()
            
    def _get_memory_usage(self) -> int:
        """Calculate current memory usage."""
        total_size = 0
        for key, value in self._cache.items():
            total_size += sys.getsizeof(key) + sys.getsizeof(value)
        return total_size
        
    def _update_average_access_time(self) -> None:
        """Update average access time metric."""
        if self._access_times:
            self._metrics.average_access_time = sum(self._access_times) / len(self._access_times)
            
    def clear(self) -> None:
        """Clear all cached items."""
        with self._lock:
            self._cache.clear()
            self._timestamps.clear()
            self._metrics = CacheMetrics(max_size=self.maxsize)
            
    def get_metrics(self) -> CacheMetrics:
        """Get current cache metrics."""
        with self._lock:
            self._metrics.size = len(self._cache)
            self._metrics.memory_usage = self._get_memory_usage()
            return self._metrics
            
    def cleanup_expired(self) -> int:
        """Remove expired entries and return count removed."""
        if not self.ttl:
            return 0
            
        removed_count = 0
        current_time = time.time()
        
        with self._lock:
            expired_keys = []
            for key, timestamp in self._timestamps.items():
                if current_time - timestamp > self.ttl:
                    expired_keys.append(key)
                    
            for key in expired_keys:
                self._remove_key(key)
                removed_count += 1
                
            self._metrics.size = len(self._cache)
            
        return removed_count


class AsyncTaskManager:
    """
    Advanced async task management with concurrency control and monitoring.
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        self.max_concurrent_tasks = max_concurrent_tasks
        self._semaphore = asyncio.Semaphore(max_concurrent_tasks)
        self._active_tasks = set()
        self._completed_tasks = deque(maxlen=1000)
        self._task_metrics = defaultdict(list)
        self.logger = get_logger(f"{__name__}.AsyncTaskManager")
        
    async def run_task(self, coro: Callable, *args, **kwargs) -> Any:
        """Run async task with concurrency control and monitoring."""
        task_id = f"{coro.__name__}_{int(time.time() * 1000)}"
        start_time = time.time()
        
        async with self._semaphore:
            try:
                self._active_tasks.add(task_id)
                self.logger.debug(f"Starting async task: {task_id}")
                
                result = await coro(*args, **kwargs)
                
                execution_time = time.time() - start_time
                self._task_metrics[coro.__name__].append({
                    'task_id': task_id,
                    'execution_time': execution_time,
                    'start_time': start_time,
                    'success': True
                })
                
                self._completed_tasks.append({
                    'task_id': task_id,
                    'function': coro.__name__,
                    'execution_time': execution_time,
                    'success': True,
                    'timestamp': start_time
                })
                
                return result
                
            except Exception as e:
                execution_time = time.time() - start_time
                self._task_metrics[coro.__name__].append({
                    'task_id': task_id,
                    'execution_time': execution_time,
                    'start_time': start_time,
                    'success': False,
                    'error': str(e)
                })
                
                self.logger.error(f"Async task {task_id} failed: {e}")
                raise
                
            finally:
                self._active_tasks.discard(task_id)
                
    def get_task_metrics(self) -> Dict[str, Any]:
        """Get comprehensive task execution metrics."""
        metrics = {
            'active_tasks': len(self._active_tasks),
            'completed_tasks': len(self._completed_tasks),
            'function_metrics': {}
        }
        
        for func_name, task_list in self._task_metrics.items():
            if task_list:
                successful_tasks = [t for t in task_list if t['success']]
                failed_tasks = [t for t in task_list if not t['success']]
                
                if successful_tasks:
                    avg_time = sum(t['execution_time'] for t in successful_tasks) / len(successful_tasks)
                    max_time = max(t['execution_time'] for t in successful_tasks)
                    min_time = min(t['execution_time'] for t in successful_tasks)
                else:
                    avg_time = max_time = min_time = 0
                
                metrics['function_metrics'][func_name] = {
                    'total_calls': len(task_list),
                    'successful_calls': len(successful_tasks),
                    'failed_calls': len(failed_tasks),
                    'success_rate': len(successful_tasks) / len(task_list) if task_list else 0,
                    'average_execution_time': avg_time,
                    'max_execution_time': max_time,
                    'min_execution_time': min_time
                }
                
        return metrics


class MemoryManager:
    """
    Advanced memory management with automatic cleanup and monitoring.
    """
    
    def __init__(self, memory_threshold: float = 0.8, cleanup_interval: int = 300):
        self.memory_threshold = memory_threshold  # Percentage (0.8 = 80%)
        self.cleanup_interval = cleanup_interval  # Seconds
        self._weak_refs = set()
        self._cleanup_callbacks = []
        self._monitoring_active = False
        self._monitoring_thread = None
        self.logger = get_logger(f"{__name__}.MemoryManager")
        
    def register_weak_reference(self, obj: Any) -> None:
        """Register object for weak reference tracking."""
        weak_ref = weakref.ref(obj, self._cleanup_weak_ref)
        self._weak_refs.add(weak_ref)
        
    def register_cleanup_callback(self, callback: Callable[[], None]) -> None:
        """Register callback to be called during cleanup."""
        self._cleanup_callbacks.append(callback)
        
    def _cleanup_weak_ref(self, weak_ref: weakref.ref) -> None:
        """Remove dead weak reference."""
        self._weak_refs.discard(weak_ref)
        
    def start_monitoring(self) -> None:
        """Start memory monitoring thread."""
        if self._monitoring_active:
            return
            
        self._monitoring_active = True
        self._monitoring_thread = threading.Thread(
            target=self._memory_monitor_loop,
            daemon=True
        )
        self._monitoring_thread.start()
        self.logger.info("Memory monitoring started")
        
    def stop_monitoring(self) -> None:
        """Stop memory monitoring."""
        self._monitoring_active = False
        if self._monitoring_thread:
            self._monitoring_thread.join(timeout=5)
        self.logger.info("Memory monitoring stopped")
        
    def _memory_monitor_loop(self) -> None:
        """Main memory monitoring loop."""
        while self._monitoring_active:
            try:
                memory_percent = psutil.virtual_memory().percent / 100.0
                
                if memory_percent > self.memory_threshold:
                    self.logger.warning(
                        f"Memory usage high: {memory_percent:.1%}, triggering cleanup"
                    )
                    self.force_cleanup()
                    
                time.sleep(self.cleanup_interval)
                
            except Exception as e:
                self.logger.error(f"Memory monitoring error: {e}")
                time.sleep(60)  # Wait longer on error
                
    def force_cleanup(self) -> Dict[str, int]:
        """Force immediate memory cleanup."""
        cleanup_stats = {
            'weak_refs_cleaned': 0,
            'callbacks_executed': 0,
            'gc_collected': 0
        }
        
        # Clean up dead weak references
        dead_refs = [ref for ref in self._weak_refs if ref() is None]
        for ref in dead_refs:
            self._weak_refs.discard(ref)
        cleanup_stats['weak_refs_cleaned'] = len(dead_refs)
        
        # Execute cleanup callbacks
        for callback in self._cleanup_callbacks:
            try:
                callback()
                cleanup_stats['callbacks_executed'] += 1
            except Exception as e:
                self.logger.error(f"Cleanup callback failed: {e}")
                
        # Force garbage collection
        cleanup_stats['gc_collected'] = gc.collect()
        
        self.logger.info(f"Memory cleanup completed: {cleanup_stats}")
        return cleanup_stats
        
    def get_memory_info(self) -> Dict[str, Any]:
        """Get detailed memory information."""
        memory = psutil.virtual_memory()
        process = psutil.Process()
        
        return {
            'system_memory': {
                'total': memory.total,
                'available': memory.available,
                'percent': memory.percent,
                'used': memory.used,
                'free': memory.free
            },
            'process_memory': {
                'rss': process.memory_info().rss,
                'vms': process.memory_info().vms,
                'percent': process.memory_percent(),
                'num_fds': process.num_fds() if hasattr(process, 'num_fds') else None
            },
            'weak_references': len(self._weak_refs),
            'cleanup_callbacks': len(self._cleanup_callbacks)
        }
    """Thread-safe LRU cache implementation with size limits and TTL."""
    
    def __init__(self, max_size: int = 1000, ttl: Optional[float] = None):
        self.max_size = max_size
        self.ttl = ttl
        self.cache = OrderedDict()
        self.timestamps = {}
        self.access_count = {}
        self.hit_count = 0
        self.miss_count = 0
        self._lock = threading.RLock()
        
    def get(self, key: str) -> Any:
        """Get value from cache."""
        with self._lock:
            if key not in self.cache:
                self.miss_count += 1
                return None
                
            # Check TTL
            if self.ttl and time.time() - self.timestamps[key] > self.ttl:
                self._remove_key(key)
                self.miss_count += 1
                return None
                
            # Move to end (most recently used)
            value = self.cache.pop(key)
            self.cache[key] = value
            self.access_count[key] = self.access_count.get(key, 0) + 1
            self.hit_count += 1
            return value
    
    def put(self, key: str, value: Any):
        """Put value in cache."""
        with self._lock:
            if key in self.cache:
                # Update existing
                self.cache.pop(key)
            elif len(self.cache) >= self.max_size:
                # Remove least recently used
                lru_key = next(iter(self.cache))
                self._remove_key(lru_key)
                
            self.cache[key] = value
            self.timestamps[key] = time.time()
            self.access_count[key] = self.access_count.get(key, 0) + 1
    
    def _remove_key(self, key: str):
        """Remove key from all tracking structures."""
        self.cache.pop(key, None)
        self.timestamps.pop(key, None)
        self.access_count.pop(key, None)
    
    def clear(self):
        """Clear all cache data."""
        with self._lock:
            self.cache.clear()
            self.timestamps.clear()
            self.access_count.clear()
            self.hit_count = 0
            self.miss_count = 0
    
    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self.hit_count + self.miss_count
            hit_rate = self.hit_count / total_requests if total_requests > 0 else 0
            
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "hit_count": self.hit_count,
                "miss_count": self.miss_count,
                "hit_rate": hit_rate,
                "total_requests": total_requests,
                "most_accessed": dict(sorted(self.access_count.items(), 
                                           key=lambda x: x[1], reverse=True)[:10])
            }


class PerformanceMonitor:
    """Performance monitoring and metrics collection."""
    
    def __init__(self):
        self.logger = get_logger("performance_monitor")
        self.metrics = []
        self.system_metrics = []
        self.max_metrics = 10000
        self._lock = threading.Lock()
        
        # Start background monitoring
        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_system, daemon=True)
        self._monitor_thread.start()
    
    def record_function_metrics(self, metrics: PerformanceMetrics):
        """Record function performance metrics."""
        with self._lock:
            self.metrics.append(metrics)
            if len(self.metrics) > self.max_metrics:
                self.metrics = self.metrics[-self.max_metrics//2:]  # Keep last half
    
    def _monitor_system(self):
        """Background system monitoring."""
        while self._monitoring:
            try:
                # CPU and memory
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                
                # Disk usage
                disk_usage = {}
                for partition in psutil.disk_partitions():
                    try:
                        usage = psutil.disk_usage(partition.mountpoint)
                        disk_usage[partition.mountpoint] = usage.percent
                    except (PermissionError, OSError):
                        continue
                
                # Network I/O
                network = psutil.net_io_counters()
                network_io = {
                    "bytes_sent": network.bytes_sent,
                    "bytes_recv": network.bytes_recv,
                    "packets_sent": network.packets_sent,
                    "packets_recv": network.packets_recv
                }
                
                # Process count
                process_count = len(psutil.pids())
                
                system_metrics = SystemMetrics(
                    cpu_percent=cpu_percent,
                    memory_percent=memory.percent,
                    memory_available=memory.available,
                    memory_used=memory.used,
                    disk_usage=disk_usage,
                    network_io=network_io,
                    process_count=process_count,
                    timestamp=time.time()
                )
                
                with self._lock:
                    self.system_metrics.append(system_metrics)
                    if len(self.system_metrics) > 1000:
                        self.system_metrics = self.system_metrics[-500:]  # Keep last 500
                
            except Exception as e:
                self.logger.error(f"System monitoring error: {e}")
            
            # Sleep for 30 seconds
            time.sleep(30)
    
    def get_function_stats(self, function_name: Optional[str] = None) -> Dict[str, Any]:
        """Get function performance statistics."""
        with self._lock:
            relevant_metrics = [m for m in self.metrics 
                              if function_name is None or m.function_name == function_name]
        
        if not relevant_metrics:
            return {}
        
        execution_times = [m.execution_time for m in relevant_metrics]
        memory_usage = [m.memory_usage for m in relevant_metrics]
        cache_hits = sum(1 for m in relevant_metrics if m.cache_hit)
        
        return {
            "function_name": function_name or "all",
            "call_count": len(relevant_metrics),
            "avg_execution_time": sum(execution_times) / len(execution_times),
            "min_execution_time": min(execution_times),
            "max_execution_time": max(execution_times),
            "avg_memory_usage": sum(memory_usage) / len(memory_usage),
            "cache_hit_rate": cache_hits / len(relevant_metrics),
            "total_cache_hits": cache_hits
        }
    
    def get_system_stats(self, last_n: int = 10) -> Dict[str, Any]:
        """Get recent system statistics."""
        with self._lock:
            recent_metrics = self.system_metrics[-last_n:] if self.system_metrics else []
        
        if not recent_metrics:
            return {}
        
        return {
            "current_cpu": recent_metrics[-1].cpu_percent if recent_metrics else 0,
            "current_memory": recent_metrics[-1].memory_percent if recent_metrics else 0,
            "avg_cpu": sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics),
            "avg_memory": sum(m.memory_percent for m in recent_metrics) / len(recent_metrics),
            "memory_available": recent_metrics[-1].memory_available if recent_metrics else 0,
            "disk_usage": recent_metrics[-1].disk_usage if recent_metrics else {},
            "process_count": recent_metrics[-1].process_count if recent_metrics else 0,
            "samples": len(recent_metrics)
        }
    
    def export_metrics(self, file_path: Path):
        """Export metrics to JSON file."""
        with self._lock:
            data = {
                "function_metrics": [
                    {
                        "function_name": m.function_name,
                        "execution_time": m.execution_time,
                        "memory_usage": m.memory_usage,
                        "cpu_usage": m.cpu_usage,
                        "timestamp": m.timestamp,
                        "cache_hit": m.cache_hit,
                        "result_size": m.result_size
                    }
                    for m in self.metrics
                ],
                "system_metrics": [
                    {
                        "cpu_percent": m.cpu_percent,
                        "memory_percent": m.memory_percent,
                        "memory_available": m.memory_available,
                        "memory_used": m.memory_used,
                        "disk_usage": m.disk_usage,
                        "network_io": m.network_io,
                        "process_count": m.process_count,
                        "timestamp": m.timestamp
                    }
                    for m in self.system_metrics
                ]
            }
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        self.logger.info(f"Metrics exported to {file_path}")
    
    def stop_monitoring(self):
        """Stop background monitoring."""
        self._monitoring = False
        if self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=5)


class PerformanceOptimizer:
    """Main performance optimization framework."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("performance_optimizer")
        
        # Initialize components
        cache_config = config.get("performance", {})
        self.cache_enabled = cache_config.get("cache_enabled", True)
        self.cache_size = cache_config.get("cache_size", 1000)
        self.cache_ttl = cache_config.get("cache_ttl", 3600)  # 1 hour
        self.async_enabled = cache_config.get("async_enabled", True)
        
        # Create cache and monitor
        self.cache = AdvancedLRUCache(maxsize=self.cache_size, ttl=self.cache_ttl)
        self.monitor = PerformanceMonitor()
        
        self.logger.info("Performance optimization framework initialized")
    
    def cached(self, key_func: Optional[Callable] = None, ttl: Optional[float] = None):
        """Decorator for caching function results."""
        def decorator(func):
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                if not self.cache_enabled:
                    return func(*args, **kwargs)
                
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
                
                # Try to get from cache
                cached_result = self.cache.get(cache_key)
                if cached_result is not None:
                    self.logger.debug(f"Cache hit for {func.__name__}")
                    return cached_result
                
                # Execute function
                start_time = time.time()
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                # Store in cache
                self.cache.put(cache_key, result)
                
                self.logger.debug(f"Cache miss for {func.__name__}, executed in {execution_time:.3f}s")
                return result
            
            return wrapper
        return decorator
    
    def monitored(self, func: Callable) -> Callable:
        """Decorator for monitoring function performance."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Get initial memory usage
            process = psutil.Process()
            initial_memory = process.memory_info().rss
            initial_cpu = process.cpu_percent()
            
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                
                # Calculate metrics
                execution_time = time.time() - start_time
                final_memory = process.memory_info().rss
                memory_delta = final_memory - initial_memory
                cpu_usage = process.cpu_percent()
                
                # Determine result size
                result_size = None
                try:
                    if hasattr(result, '__len__'):
                        result_size = len(result)
                    elif hasattr(result, '__sizeof__'):
                        result_size = sys.getsizeof(result)
                except:
                    pass
                
                # Record metrics
                metrics = PerformanceMetrics(
                    function_name=func.__name__,
                    execution_time=execution_time,
                    memory_usage=memory_delta,
                    cpu_usage=cpu_usage,
                    timestamp=start_time,
                    result_size=result_size,
                    cache_hit=False  # Will be updated by cache decorator if present
                )
                
                self.monitor.record_function_metrics(metrics)
                
                return result
                
            except Exception as e:
                execution_time = time.time() - start_time
                self.logger.error(f"Function {func.__name__} failed after {execution_time:.3f}s: {e}")
                raise
        
        return wrapper
    
    def async_wrapper(self, func: Callable) -> Callable:
        """Convert synchronous function to async if enabled."""
        if not self.async_enabled:
            return func
        
        if asyncio.iscoroutinefunction(func):
            return func
        
        @functools.wraps(func)
        async def async_func(*args, **kwargs):
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, func, *args, **kwargs)
        
        return async_func
    
    def optimize_function(self, 
                         cache_key: Optional[Callable] = None,
                         enable_cache: bool = True,
                         enable_monitoring: bool = True,
                         enable_async: bool = False):
        """Complete function optimization decorator."""
        def decorator(func):
            optimized_func = func
            
            # Apply optimizations in order
            if enable_monitoring:
                optimized_func = self.monitored(optimized_func)
            
            if enable_cache and self.cache_enabled:
                optimized_func = self.cached(key_func=cache_key)(optimized_func)
            
            if enable_async and self.async_enabled:
                optimized_func = self.async_wrapper(optimized_func)
            
            return optimized_func
        
        return decorator
    
    async def batch_process(self, 
                           items: List[Any], 
                           process_func: Callable,
                           batch_size: int = 10,
                           max_concurrent: int = 5) -> List[Any]:
        """Process items in optimized batches with concurrency control."""
        if not self.async_enabled:
            # Fallback to synchronous processing
            return [process_func(item) for item in items]
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_item(item):
            async with semaphore:
                if asyncio.iscoroutinefunction(process_func):
                    return await process_func(item)
                else:
                    loop = asyncio.get_event_loop()
                    return await loop.run_in_executor(None, process_func, item)
        
        # Process in batches
        results = []
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            batch_results = await asyncio.gather(*[process_item(item) for item in batch])
            results.extend(batch_results)
            
            # Optional: yield control between batches
            await asyncio.sleep(0)
        
        return results
    
    async def process_files_async(self, file_paths: List[Path], process_func: Callable) -> List[Any]:
        """Async file processing with proper resource management."""
        if not AIOFILES_AVAILABLE:
            self.logger.warning("aiofiles not available, falling back to sync processing")
            return [process_func(path) for path in file_paths]
        
        async def process_file(path: Path):
            try:
                async with aiofiles.open(path, mode='r') as file:
                    content = await file.read()
                    if asyncio.iscoroutinefunction(process_func):
                        return await process_func(path, content)
                    else:
                        loop = asyncio.get_event_loop()
                        return await loop.run_in_executor(None, process_func, path, content)
            except Exception as e:
                self.logger.error(f"Error processing file {path}: {e}")
                return None
        
        semaphore = asyncio.Semaphore(10)  # Limit concurrent file operations
        
        async def limited_process(path):
            async with semaphore:
                return await process_file(path)
        
        results = await asyncio.gather(*[limited_process(path) for path in file_paths])
        return [r for r in results if r is not None]
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        cache_stats = self.cache.stats()
        system_stats = self.monitor.get_system_stats()
        
        # Get function statistics
        function_names = set(m.function_name for m in self.monitor.metrics)
        function_stats = {}
        for func_name in function_names:
            function_stats[func_name] = self.monitor.get_function_stats(func_name)
        
        report = {
            "timestamp": time.time(),
            "cache_statistics": cache_stats,
            "system_statistics": system_stats,
            "function_statistics": function_stats,
            "configuration": {
                "cache_enabled": self.cache_enabled,
                "cache_size": self.cache_size,
                "cache_ttl": self.cache_ttl,
                "async_enabled": self.async_enabled
            },
            "recommendations": self._generate_recommendations(cache_stats, system_stats, function_stats)
        }
        
        return report
    
    def _generate_recommendations(self, 
                                cache_stats: Dict[str, Any], 
                                system_stats: Dict[str, Any],
                                function_stats: Dict[str, Any]) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []
        
        # Cache recommendations
        if cache_stats.get("hit_rate", 0) < 0.5:
            recommendations.append("Consider increasing cache size or TTL - low hit rate detected")
        
        if cache_stats.get("size", 0) < cache_stats.get("max_size", 0) * 0.8:
            recommendations.append("Cache is underutilized - consider reducing cache size")
        
        # Memory recommendations
        if system_stats.get("avg_memory", 0) > 80:
            recommendations.append("High memory usage detected - consider memory optimization")
        
        # CPU recommendations  
        if system_stats.get("avg_cpu", 0) > 80:
            recommendations.append("High CPU usage detected - consider async processing")
        
        # Function-specific recommendations
        for func_name, stats in function_stats.items():
            if stats.get("avg_execution_time", 0) > 1.0:
                recommendations.append(f"Function '{func_name}' has high execution time - consider optimization")
            
            if stats.get("cache_hit_rate", 0) < 0.3 and stats.get("call_count", 0) > 10:
                recommendations.append(f"Function '{func_name}' has low cache hit rate - review caching strategy")
        
        if not recommendations:
            recommendations.append("Performance looks good - no immediate optimizations needed")
        
        return recommendations
    
    def cleanup(self):
        """Clean up resources."""
        self.monitor.stop_monitoring()
        self.cache.clear()
        self.logger.info("Performance optimizer cleaned up")


# Global performance optimizer instance
_performance_optimizer: Optional[PerformanceOptimizer] = None


def get_performance_optimizer(config: Optional[Dict[str, Any]] = None) -> PerformanceOptimizer:
    """Get global performance optimizer instance."""
    global _performance_optimizer
    
    if _performance_optimizer is None:
        if config is None:
            from src.core.config_loader import load_config
            config = load_config()
        _performance_optimizer = PerformanceOptimizer(config)
    
    return _performance_optimizer


# Convenience decorators
def cached(key_func: Optional[Callable] = None, ttl: Optional[float] = None):
    """Convenience decorator for caching."""
    optimizer = get_performance_optimizer()
    return optimizer.cached(key_func=key_func, ttl=ttl)


def monitored(func: Callable) -> Callable:
    """Convenience decorator for monitoring."""
    optimizer = get_performance_optimizer()
    return optimizer.monitored(func)


def optimized(cache_key: Optional[Callable] = None,
              enable_cache: bool = True,
              enable_monitoring: bool = True,
              enable_async: bool = False):
    """Convenience decorator for complete optimization."""
    optimizer = get_performance_optimizer()
    return optimizer.optimize_function(
        cache_key=cache_key,
        enable_cache=enable_cache,
        enable_monitoring=enable_monitoring,
        enable_async=enable_async
    )


def cleanup_performance():
    """Cleanup performance optimization system"""
    global _performance_optimizer
    if _performance_optimizer:
        _performance_optimizer.cleanup()
        _performance_optimizer = None