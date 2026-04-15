#!/usr/bin/env python3
"""
Performance optimization framework test and demonstration script.
Shows how to use caching, monitoring, and async features.
"""
import asyncio
import time
import random
import sys
from pathlib import Path

# Add the src directory to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.performance import (
    get_performance_optimizer, 
    cached, 
    monitored, 
    optimized,
    PerformanceOptimizer
)
from src.core.config_loader import load_config
from src.core.logging_framework import get_logger


class PerformanceDemo:
    """Demonstration of performance optimization features."""
    
    def __init__(self):
        self.logger = get_logger("performance_demo")
        self.config = load_config()
        self.optimizer = get_performance_optimizer(self.config)
        
    @cached()
    def expensive_calculation(self, n: int) -> int:
        """Simulated expensive calculation with caching."""
        self.logger.info(f"Performing expensive calculation for n={n}")
        time.sleep(0.1)  # Simulate work
        return sum(i * i for i in range(n))
    
    @monitored
    def memory_intensive_task(self, size: int) -> list:
        """Memory-intensive task for monitoring."""
        self.logger.info(f"Creating large list of size {size}")
        return [random.random() for _ in range(size)]
    
    @optimized(enable_cache=True, enable_monitoring=True, enable_async=False)
    def file_processing_simulation(self, file_count: int, processing_time: float = 0.05) -> list:
        """Simulate file processing with optimization."""
        results = []
        for i in range(file_count):
            time.sleep(processing_time)  # Simulate processing
            results.append(f"processed_file_{i}")
        return results
    
    async def async_file_processing(self, file_count: int) -> list:
        """Async file processing example."""
        async def process_file(file_id: int) -> str:
            await asyncio.sleep(0.05)  # Simulate async work
            return f"async_processed_file_{file_id}"
        
        # Use batch processing
        file_ids = list(range(file_count))
        return await self.optimizer.batch_process(
            file_ids, 
            process_file,
            batch_size=5,
            max_concurrent=3
        )
    
    def run_cache_demo(self):
        """Demonstrate caching functionality."""
        print("Cache Demo")
        print("=" * 50)
        
        # First calls - cache misses
        print("First calls (cache misses):")
        start = time.time()
        result1 = self.expensive_calculation(1000)
        result2 = self.expensive_calculation(2000)
        result3 = self.expensive_calculation(1000)  # Should be cached
        first_time = time.time() - start
        
        print(f"Results: {result1}, {result2}, {result3}")
        print(f"Time taken: {first_time:.3f} seconds")
        
        # Second calls - cache hits
        print("\nSecond calls (cache hits):")
        start = time.time()
        result1 = self.expensive_calculation(1000)
        result2 = self.expensive_calculation(2000)
        result3 = self.expensive_calculation(1000)
        second_time = time.time() - start
        
        print(f"Results: {result1}, {result2}, {result3}")
        print(f"Time taken: {second_time:.3f} seconds")
        print(f"Speedup: {first_time/second_time:.1f}x")
        
        # Show cache statistics
        cache_stats = self.optimizer.cache.stats()
        print(f"\nCache Statistics:")
        print(f"  Hit rate: {cache_stats['hit_rate']:.2%}")
        print(f"  Hits: {cache_stats['hit_count']}")
        print(f"  Misses: {cache_stats['miss_count']}")
        print(f"  Size: {cache_stats['size']}/{cache_stats['max_size']}")
    
    def run_monitoring_demo(self):
        """Demonstrate performance monitoring."""
        print("\nMonitoring Demo")
        print("=" * 50)
        
        # Run some monitored tasks
        print("Running monitored tasks...")
        
        # Memory-intensive tasks
        for size in [1000, 5000, 10000]:
            data = self.memory_intensive_task(size)
            print(f"Created list with {len(data)} items")
        
        # File processing simulation
        files = self.file_processing_simulation(20)
        print(f"Processed {len(files)} files")
        
        # Get performance statistics
        print("\nFunction Performance Statistics:")
        stats = self.optimizer.monitor.get_function_stats("memory_intensive_task")
        if stats:
            print(f"  Memory intensive task:")
            print(f"    Call count: {stats['call_count']}")
            print(f"    Avg execution time: {stats['avg_execution_time']:.3f}s")
            print(f"    Avg memory usage: {stats['avg_memory_usage']:,} bytes")
        
        stats = self.optimizer.monitor.get_function_stats("file_processing_simulation")
        if stats:
            print(f"  File processing task:")
            print(f"    Call count: {stats['call_count']}")
            print(f"    Avg execution time: {stats['avg_execution_time']:.3f}s")
            print(f"    Cache hit rate: {stats['cache_hit_rate']:.2%}")
    
    async def run_async_demo(self):
        """Demonstrate async processing."""
        print("\nAsync Processing Demo")
        print("=" * 50)
        
        file_count = 20
        
        # Synchronous processing
        print("Synchronous processing:")
        start = time.time()
        sync_results = self.file_processing_simulation(file_count, 0.05)
        sync_time = time.time() - start
        print(f"Processed {len(sync_results)} files in {sync_time:.3f} seconds")
        
        # Asynchronous processing
        print("\nAsynchronous processing:")
        start = time.time()
        async_results = await self.async_file_processing(file_count)
        async_time = time.time() - start
        print(f"Processed {len(async_results)} files in {async_time:.3f} seconds")
        print(f"Speedup: {sync_time/async_time:.1f}x")
    
    def run_system_monitoring_demo(self):
        """Demonstrate system monitoring."""
        print("\nSystem Monitoring Demo")
        print("=" * 50)
        
        # Wait a bit for system metrics to be collected
        print("Collecting system metrics (waiting 5 seconds)...")
        time.sleep(5)
        
        system_stats = self.optimizer.monitor.get_system_stats()
        if system_stats:
            print(f"System Statistics:")
            print(f"  Current CPU: {system_stats['current_cpu']:.1f}%")
            print(f"  Current Memory: {system_stats['current_memory']:.1f}%")
            print(f"  Average CPU: {system_stats['avg_cpu']:.1f}%")
            print(f"  Average Memory: {system_stats['avg_memory']:.1f}%")
            print(f"  Memory Available: {system_stats['memory_available']:,} bytes")
            print(f"  Process Count: {system_stats['process_count']}")
            
            if system_stats['disk_usage']:
                print(f"  Disk Usage:")
                for mount, usage in system_stats['disk_usage'].items():
                    print(f"    {mount}: {usage:.1f}%")
    
    def run_performance_report_demo(self):
        """Generate and display performance report."""
        print("\nPerformance Report Demo")
        print("=" * 50)
        
        report = self.optimizer.get_performance_report()
        
        print("Performance Report Summary:")
        print(f"  Cache Hit Rate: {report['cache_statistics'].get('hit_rate', 0):.2%}")
        print(f"  Cache Size: {report['cache_statistics'].get('size', 0)}")
        
        if report['system_statistics']:
            print(f"  Current CPU: {report['system_statistics'].get('current_cpu', 0):.1f}%")
            print(f"  Current Memory: {report['system_statistics'].get('current_memory', 0):.1f}%")
        
        print("\nFunction Statistics:")
        for func_name, stats in report['function_statistics'].items():
            print(f"  {func_name}:")
            print(f"    Calls: {stats.get('call_count', 0)}")
            print(f"    Avg time: {stats.get('avg_execution_time', 0):.3f}s")
        
        print("\nRecommendations:")
        for recommendation in report['recommendations']:
            print(f"  - {recommendation}")
    
    def run_all_demos(self):
        """Run all performance demos."""
        print("Universal Project - Performance Optimization Demo")
        print("=" * 70)
        
        try:
            # Run synchronous demos
            self.run_cache_demo()
            self.run_monitoring_demo()
            self.run_system_monitoring_demo()
            
            # Run async demo
            asyncio.run(self.run_async_demo())
            
            # Generate final report
            self.run_performance_report_demo()
            
            print("\nAll demos completed successfully!")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            print(f"Demo failed: {e}")
        
        finally:
            # Cleanup
            self.optimizer.cleanup()


def main():
    """Main demo script."""
    demo = PerformanceDemo()
    demo.run_all_demos()


if __name__ == "__main__":
    main()