import time
import threading
from src.streaming.stream_simulator import run_stream_simulator
from src.streaming.stream_processor import StreamProcessor
from src.streaming.stream_loader import StreamLoader
from src.streaming.watermark_manager import WatermarkManager
from src.utils.logger import setup_logger

logger = setup_logger("continuous_pipeline")


def run_processing_cycle(processor, loader):
    try:
        processed = processor.process_all()
        loaded = loader.load_all()
        if processed > 0 or loaded > 0:
            logger.info(f"Cycle complete: {processed} batches processed, {loaded} records loaded")
        return processed + loaded
    except Exception as e:
        logger.error(f"Processing cycle error: {e}")
        return 0


def run_continuous_pipeline(
    simulate=True,
    batch_size=5,
    interval=15,
    processor_interval=10,
    max_batches=None,
    simulator_only=False,
):
    wm = WatermarkManager()
    processor = StreamProcessor(wm)
    loader = StreamLoader(wm)

    simulator_thread = None
    if simulate:
        simulator_thread = threading.Thread(
            target=run_stream_simulator,
            args=(batch_size, interval, max_batches),
            daemon=True,
        )
        simulator_thread.start()
        logger.info(f"Stream simulator started (batch_size={batch_size}, interval={interval}s)")

    if simulator_only:
        logger.info("Running in simulator-only mode. Waiting for simulator to finish...")
        if simulator_thread:
            simulator_thread.join()
        return

    cycle_count = 0
    try:
        while True:
            if max_batches and cycle_count >= max_batches:
                logger.info(f"Reached max cycles ({max_batches}). Stopping.")
                break

            count = run_processing_cycle(processor, loader)
            cycle_count += 1

            if count == 0:
                logger.debug(f"No new data in cycle {cycle_count}")
            time.sleep(processor_interval)

    except KeyboardInterrupt:
        logger.info("Continuous pipeline stopped by user")
    finally:
        processor.stop()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Retail Streaming Pipeline")
    parser.add_argument("--simulate", action="store_true", default=True)
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--gen-interval", type=int, default=10, help="Data generation interval (s)")
    parser.add_argument("--proc-interval", type=int, default=8, help="Processing interval (s)")
    parser.add_argument("--max-batches", type=int, default=None)
    parser.add_argument("--simulator-only", action="store_true", help="Only run data generator")
    args = parser.parse_args()

    run_continuous_pipeline(
        simulate=args.simulate,
        batch_size=args.batch_size,
        interval=args.gen_interval,
        processor_interval=args.proc_interval,
        max_batches=args.max_batches,
        simulator_only=args.simulator_only,
    )
