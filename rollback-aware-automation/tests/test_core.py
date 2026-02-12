import unittest
import asyncio
import time
import sys
import os

# Add src to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from rollback_aware_automation.saga import Saga, SagaStep, StepStatus, SagaStepResult, SagaObserver

class TestSaga(unittest.TestCase):
    def test_saga_successful_execution(self):
        executed_steps = []
        
        def step1_forward(ctx: dict) -> dict:
            executed_steps.append("step1_forward")
            return {**ctx, "step1": "completed"}
        
        def step2_forward(ctx: dict) -> dict:
            executed_steps.append("step2_forward")
            return {**ctx, "step2": "completed"}
        
        saga = Saga([
            SagaStep("step1", step1_forward, lambda ctx: ctx),
            SagaStep("step2", step2_forward, lambda ctx: ctx),
        ])
        
        results = saga.execute({"initial": "data"})
        
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.status == StepStatus.SUCCESS for r in results))
        self.assertEqual(executed_steps, ["step1_forward", "step2_forward"])
        self.assertEqual(results[0].output.get("step1"), "completed")

    def test_saga_failure_triggers_compensation(self):
        execution_log = []
        
        def step1_forward(ctx):
            execution_log.append("step1_forward")
            return ctx
        
        def step1_rollback(ctx):
            execution_log.append("step1_rollback")
            return ctx
            
        def step2_forward(ctx):
            execution_log.append("step2_forward")
            raise RuntimeError("Fail")
            
        def step2_rollback(ctx):
            execution_log.append("step2_rollback")
            return ctx
            
        saga = Saga([
            SagaStep("step1", step1_forward, step1_rollback),
            SagaStep("step2", step2_forward, step2_rollback, max_retries=0),
        ])
        
        saga.execute({})
        
        self.assertIn("step1_forward", execution_log)
        self.assertIn("step2_forward", execution_log)
        self.assertIn("step1_rollback", execution_log)
        # step2_rollback is NOT called because step2 didn't succeed.

class TestObserver(SagaObserver):
    def __init__(self):
        self.events = []

    def on_step_start(self, saga_id, step, context):
        self.events.append(f"start:{step.name}")

    def on_step_success(self, saga_id, result):
        self.events.append(f"success:{result.name}")

    def on_step_failure(self, saga_id, result):
        self.events.append(f"failure:{result.name}")

    def on_saga_start(self, saga_id, context):
        self.events.append("saga_start")

    def on_saga_finish(self, saga_id, results, duration):
        self.events.append("saga_finish")

    def on_compensation_start(self, saga_id, step):
        self.events.append(f"compensate:{step.name}")

class TestAsyncSaga(unittest.TestCase):
    def setUp(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

    def tearDown(self):
        self.loop.close()

    def test_async_execution(self):
        async def async_forward(ctx):
            await asyncio.sleep(0.01)
            return {**ctx, "async": True}

        async def async_rollback(ctx):
            await asyncio.sleep(0.01)
            return ctx

        saga = Saga([
            SagaStep("async_step", async_forward, async_rollback)
        ])

        results = self.loop.run_until_complete(saga.execute_async({}))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, StepStatus.SUCCESS)
        self.assertTrue(results[0].output.get("async"))

    def test_mixed_sync_async(self):
        async def async_forward(ctx):
            return {"async": True}
        
        def sync_forward(ctx):
            return {"sync": True}

        saga = Saga([
            SagaStep("step1", async_forward, lambda c: c),
            SagaStep("step2", sync_forward, lambda c: c)
        ])

        results = self.loop.run_until_complete(saga.execute_async({}))
        self.assertEqual(len(results), 2)
        self.assertTrue(results[0].output.get("async"))
        self.assertTrue(results[1].output.get("sync"))

    def test_observer(self):
        observer = TestObserver()
        saga = Saga([
            SagaStep("step1", lambda c: c, lambda c: c)
        ])
        saga.add_observer(observer)

        saga.execute({})
        
        self.assertIn("saga_start", observer.events)
        self.assertIn("start:step1", observer.events)
        self.assertIn("success:step1", observer.events)
        self.assertIn("saga_finish", observer.events)

    def test_async_compensation(self):
        async def fail_step(ctx):
            raise ValueError("Fail")

        async def async_rollback(ctx):
            return "rolled_back"

        saga = Saga([
            SagaStep("step1", lambda c: c, async_rollback), # Sync forward, async rollback (if step1 succeeded)
            SagaStep("step2", fail_step, lambda c: c)
        ])
        
        # We need step1 to succeed so it gets compensated
        results = self.loop.run_until_complete(saga.execute_async({}))
        
        # Step 2 fails, Step 1 compensates
        self.assertEqual(results[1].status, StepStatus.FAILED) # step2
        self.assertEqual(results[2].status, StepStatus.COMPENSATED) # step1 compensation result
        self.assertEqual(results[2].rollback_output, "rolled_back")

if __name__ == "__main__":
    unittest.main()