from unittest.mock import Mock, call
from task_runner import TaskRunner, Job

def test_runner_success():
    runner = TaskRunner()
    results = []
    
    runner.submit(Job(id="1", fn=lambda: results.append(1)))
    runner.submit(Job(id="2", fn=lambda: results.append(2)))
    
    run_results = runner.run()
    
    assert results == [1, 2]
    assert len(run_results) == 2
    assert all(r.status == "success" for r in run_results)

def test_runner_failure_stop():
    runner = TaskRunner()
    
    runner.submit(Job(id="1", fn=lambda: 1))
    runner.submit(Job(id="2", fn=lambda: 1/0))
    runner.submit(Job(id="3", fn=lambda: 3))
    
    # Default stop_on_failure=True
    run_results = runner.run()
    
    assert len(run_results) == 2
    assert run_results[0].status == "success"
    assert run_results[1].status == "failed"
    assert isinstance(run_results[1].error, ZeroDivisionError)

def test_runner_failure_continue():
    runner = TaskRunner()
    
    runner.submit(Job(id="1", fn=lambda: 1))
    runner.submit(Job(id="2", fn=lambda: 1/0))
    runner.submit(Job(id="3", fn=lambda: 3))
    
    run_results = runner.run(stop_on_failure=False)
    
    assert len(run_results) == 3
    assert run_results[0].status == "success"
    assert run_results[1].status == "failed"
    assert run_results[2].status == "success"

def test_retry_logic():
    mock_fn = Mock(side_effect=[ValueError("Fail 1"), ValueError("Fail 2"), "Success"])
    
    runner = TaskRunner()
    # Job should retry 2 times (3 attempts total)
    job = Job(id="retry_job", fn=mock_fn, max_retries=2)
    runner.submit(job)
    
    results = runner.run()
    
    assert len(results) == 1
    assert results[0].status == "success"
    assert results[0].output == "Success"
    assert results[0].attempt == 3
    assert mock_fn.call_count == 3

def test_retry_failure_exhausted():
    mock_fn = Mock(side_effect=ValueError("Always Fail"))
    
    runner = TaskRunner()
    job = Job(id="fail_job", fn=mock_fn, max_retries=2)
    runner.submit(job)
    
    results = runner.run()
    
    assert len(results) == 1
    assert results[0].status == "failed"
    assert isinstance(results[0].error, ValueError)
    assert results[0].attempt == 3  # Initial + 2 retries
    assert mock_fn.call_count == 3

def test_callbacks():
    on_start = Mock()
    on_success = Mock()
    on_failure = Mock()
    
    runner = TaskRunner(
        on_job_start=on_start,
        on_job_success=on_success,
        on_job_failure=on_failure
    )
    
    # Success job
    job1 = Job(id="job1", fn=lambda: "ok")
    runner.submit(job1)
    
    # Failure job
    exc = ValueError("boom")
    def fail_fn():
        raise exc
    job2 = Job(id="job2", fn=fail_fn)
    runner.submit(job2)
    
    runner.run(stop_on_failure=False)
    
    # Check callbacks
    assert on_start.call_count == 2
    on_start.assert_has_calls([call(job1), call(job2)])
    
    assert on_success.call_count == 1
    on_success.assert_called_with(job1, "ok")
    
    assert on_failure.call_count == 1
    on_failure.assert_called_with(job2, exc)

def test_callback_errors_safely_handled():
    """Ensure errors in callbacks don't crash the runner"""
    on_start = Mock(side_effect=Exception("Callback error"))
    
    runner = TaskRunner(on_job_start=on_start)
    runner.submit(Job(id="1", fn=lambda: "ok"))
    
    results = runner.run()
    
    assert len(results) == 1
    assert results[0].status == "success"
    assert on_start.call_count == 1