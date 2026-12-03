import asyncio
import time

from app.services.probe import simulate_device_probe


async def main() -> None:
    ids = ["RTR-DEMO-1", "SW-DEMO-2", "SRV-DEMO-3"]
    start = time.perf_counter()
    sequential = [await simulate_device_probe(device_id) for device_id in ids]
    sequential_seconds = time.perf_counter() - start
    start = time.perf_counter()
    concurrent = await asyncio.gather(*(simulate_device_probe(device_id) for device_id in ids))
    concurrent_seconds = time.perf_counter() - start
    print(f"Sequential results ({sequential_seconds:.3f}s): {sequential}")
    print(f"Concurrent results ({concurrent_seconds:.3f}s): {concurrent}")


if __name__ == "__main__":
    asyncio.run(main())
