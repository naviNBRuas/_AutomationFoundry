"""
Example usage of the observability-pack module.
Shows how to use Tracer, Meter, EventLogger, and HealthMonitor.
"""
import time
import logging
from typing import Dict, Any
from observability_pack import (
    Tracer, 
    Meter, 
    EventLogger, 
    SpanKind,
    HealthMonitor,
    HealthStatus
)

# Configure basic logging
logging.basicConfig(level=logging.INFO)

def main() -> None:
    # 1. Setup components
    tracer = Tracer(service_name="sample-service")
    meter = Meter()
    
    # Define a sink for the event logger (e.g., print to stdout)
    def stdout_sink(event: Dict[str, Any]) -> None:
        print(f"\n[EVENT] {event['event_type']}: {event['data']}")
        
    logger = EventLogger(service_name="sample-service", sinks=[stdout_sink])
    
    health = HealthMonitor(service_name="sample-service")
    health.register_simple_check("database", lambda: True)

    print("--- Starting Observability Demo ---\\n")

    # 2. Use Tracer to trace operations
    # Root span
    with tracer.span("main_process", source="cron_job") as root_span:
        meter.incr("process.start")
        
        # Nested span
        with tracer.span("load_config", kind=SpanKind.INTERNAL):
            time.sleep(0.1) # Simulate work
            meter.incr("config.loads")
            logger.log("config.loaded", {"source": "file"})

        # Another nested span with loop
        with tracer.span("process_items", items=3):
            for i in range(3):
                with tracer.span(f"process_item_{i}"):
                    meter.incr("process.items")
                    # Record duration of specific block
                    with meter.timer("item.processing_time"):
                        time.sleep(0.05) 

    # 3. Log completion event
    logger.log("pipeline.complete", {"total_items": 3, "status": "success"})

    # 4. Check health
    health_report = health.run_checks()
    print(f"\n[HEALTH] Status: {health_report['status'].value}")

    # 5. Inspect collected data
    print("\n--- Collected Spans ---")
    for span in tracer.export_spans():
        print(f"Span: {span['name']:<20} | TraceID: {span['trace_id'][:8]}... | Duration: {span['duration_ms']:.2f}ms")

    print("\n--- Collected Metrics ---")
    metrics = meter.get_metrics()
    print(f"Counters: {metrics['counters']}")
    
    # Show histogram stats
    hist_stats = metrics['histograms'].get('item.processing_time', {})
    if hist_stats:
        print(f"Processing Time (avg): {hist_stats.get('mean', 0):.4f}s")

if __name__ == "__main__":
    main()