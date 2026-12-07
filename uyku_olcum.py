"""asyncio.sleep(0.025) gerçekte ne kadar sürüyor? (Windows ve Linux zamanlayıcı farkı için)"""
import asyncio
import statistics
import sys
import time


async def main():
    sureler = []
    for _ in range(100):
        t0 = time.perf_counter()
        await asyncio.sleep(0.025)
        sureler.append((time.perf_counter() - t0) * 1000)
    print(sys.version.split()[0], sys.platform,
          f"asyncio.sleep(0.025): medyan {statistics.median(sureler):.1f} ms, "
          f"en az {min(sureler):.1f}, en çok {max(sureler):.1f}")

asyncio.run(main())
