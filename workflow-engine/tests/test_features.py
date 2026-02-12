import time
from workflow_engine import WorkflowEngine, Task, make_workflow, WorkflowEngineConfig

def test_concurrent_execution():
    """Test that independent tasks run concurrently."""
    def sleep_task(_ctx):
        time.sleep(0.5)
        return "done"

    workflow = make_workflow([
        Task("t1", sleep_task),
        Task("t2", sleep_task),
        Task("t3", sleep_task),
    ])
    
    # Configure 3 workers
    config = WorkflowEngineConfig(max_concurrent_tasks=3)
    engine = WorkflowEngine(workflow, config=config)
    
    start = time.time()
    results = engine.run()
    duration = time.time() - start
    
    # If sequential: 0.5 * 3 = 1.5s
    # If parallel: ~0.5s + overhead
    assert duration < 1.0
    assert len(results) == 3
    for r in results:
        assert r.status == "success"

def test_concurrency_limit():
    """Test that max_concurrent_tasks limits parallelism."""
    def sleep_task(_ctx):
        time.sleep(0.2)
        return "done"

    workflow = make_workflow([
        Task("t1", sleep_task),
        Task("t2", sleep_task),
        Task("t3", sleep_task),
        Task("t4", sleep_task),
    ])
    
    # Configure 2 workers
    config = WorkflowEngineConfig(max_concurrent_tasks=2)
    engine = WorkflowEngine(workflow, config=config)
    
    start = time.time()
    results = engine.run()
    duration = time.time() - start
    
    # 4 tasks, 2 workers.
    # Batch 1: t1, t2 (0.2s)
    # Batch 2: t3, t4 (0.2s)
    # Total ~0.4s.
    # If 4 workers: ~0.2s
    # If 1 worker: ~0.8s
    
    assert duration > 0.3 # Ensure it didn't run all 4 at once
    assert duration < 0.6 # Ensure it didn't run sequentially
    assert len(results) == 4

def test_engine_config_overrides():
    """Test that explicit config overrides defaults."""
    config = WorkflowEngineConfig(max_concurrent_tasks=5)
    workflow = make_workflow([Task("t1", lambda c: 1)])
    engine = WorkflowEngine(workflow, config=config)
    assert engine.config.max_concurrent_tasks == 5

