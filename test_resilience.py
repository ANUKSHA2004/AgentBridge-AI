import asyncio
import json
import time

from pathlib import Path
from datetime import datetime, timezone

from agents.resilient_client import ResilientMCPClient
from clients.mcp_client import AgentBridgeClient


ROOT = Path(__file__).resolve().parent


def heading(title):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


class SimulationClient:

    def __init__(self, mode):

        self.mode = mode
        self.calls = 0

        self.tools = {
            "sales": {
                "sales_summary": {}
            }
        }

    async def execute_tool(self, server, tool, arguments):

        self.calls += 1

        if self.mode == "temporary" and self.calls == 1:

            raise ConnectionError("Temporary connection failure")

        if self.mode == "timeout":

            await asyncio.sleep(1)

        if self.mode == "invalid":

            return None

        if self.mode == "permanent":

            raise ConnectionError("Persistent failure")

        return {
            "status": "success",
            "data": {"total_revenue": 100}
        }


async def main():

    heading("AGENTBRIDGE AI - RELIABILITY ENGINE")

    checks = {}

    heading("TEST 1 - AUTOMATIC RETRY")

    temporary = ResilientMCPClient(
        SimulationClient("temporary"),
        backoff=0.01
    )

    result = await temporary.execute_tool(
        "sales",
        "sales_summary",
        {}
    )

    checks["Automatic Retry"] = (
        result["status"] == "success"
        and temporary.stats["retries"] == 1
    )

    heading("TEST 2 - TIMEOUT PROTECTION")

    timeout = ResilientMCPClient(
        SimulationClient("timeout"),
        timeout=0.05,
        max_retries=1,
        backoff=0.01
    )

    try:

        await timeout.execute_tool(
            "sales", "sales_summary", {}
        )

        checks["Timeout Protection"] = False

    except asyncio.TimeoutError:

        checks["Timeout Protection"] = (
            timeout.stats["timeouts"] == 2
        )

    heading("TEST 3 - RETRY LIMIT")

    permanent = ResilientMCPClient(
        SimulationClient("permanent"),
        max_retries=2,
        backoff=0.01
    )

    try:

        await permanent.execute_tool(
            "sales", "sales_summary", {}
        )

        checks["Retry Limit"] = False

    except ConnectionError:

        checks["Retry Limit"] = (
            permanent.stats["backend_calls"] == 3
            and permanent.stats["failed"] == 1
        )

    heading("TEST 4 - INVALID RESPONSE HANDLING")

    invalid = ResilientMCPClient(
        SimulationClient("invalid")
    )

    try:

        await invalid.execute_tool(
            "sales", "sales_summary", {}
        )

        checks["Invalid Response Rejection"] = False

    except ValueError:

        checks["Invalid Response Rejection"] = True

    heading("TEST 5 - LIVE MCP INTEGRATION")

    async with AgentBridgeClient() as client:

        await client.connect_server(
            "restaurant",
            "/home/project/server.py"
        )

        await client.connect_server(
            "sales",
            str(ROOT / "servers" / "sql_server.py")
        )

        engine = ResilientMCPClient(client)

        start = time.perf_counter()

        first = await engine.execute_tool(
            "sales", "sales_summary", {}
        )

        first_ms = round(
            (time.perf_counter() - start) * 1000,
            4
        )

        start = time.perf_counter()

        second = await engine.execute_tool(
            "sales", "sales_summary", {}
        )

        cached_ms = round(
            (time.perf_counter() - start) * 1000,
            4
        )

        print("First Request:", first_ms, "ms")
        print("Cached Request:", cached_ms, "ms")

        checks["Live MCP Execution"] = (
            first["data"]["total_transactions"] == 1000
        )

        checks["Cache Consistency"] = (
            first == second
        )

        checks["Cache Hit Detection"] = (
            engine.stats["cache_hits"] == 1
        )

        checks["Duplicate Call Prevention"] = (
            engine.stats["backend_calls"] == 1
        )

        heading("TEST 6 - CACHE INVALIDATION")

        engine.clear_cache()

        third = await engine.execute_tool(
            "sales", "sales_summary", {}
        )

        checks["Cache Invalidation"] = (
            third == first
            and engine.stats["backend_calls"] == 2
        )

        heading("TEST 7 - UNKNOWN TOOL REJECTION")

        try:

            await engine.execute_tool(
                "sales", "unknown_tool", {}
            )

            checks["Unknown Tool Rejection"] = False

        except ValueError:

            checks["Unknown Tool Rejection"] = True

        heading("TEST 8 - UNKNOWN RESTAURANT REVIEW")

        review = await engine.execute_tool(
            "restaurant",
            "get_review",
            {
                "restaurant_name":
                    "AgentBridgeNonexistentRestaurant98765"
            }
        )

        checks["Missing Review Handling"] = (
            isinstance(review, dict)
            and review.get("status") == "not_found"
        )

        heading("TEST 9 - CROSS SERVER EXECUTION")

        restaurant = await engine.execute_tool(
            "restaurant",
            "get_restaurant_info",
            {"restaurant_name": "The Gilded Artichoke"}
        )

        checks["Cross Server Execution"] = (
            "gilded artichoke" in str(restaurant).lower()
            and "not_found" not in str(restaurant).lower()
        )

        metrics = engine.metrics()

        heading("RELIABILITY METRICS")

        print(json.dumps(metrics, indent=2))

        heading("FINAL RELIABILITY VALIDATION")

        for name, passed in checks.items():

            print(
                f"{name:35} : "
                f"{'PASSED' if passed else 'FAILED'}"
            )

        total = len(checks)
        passed = sum(checks.values())

        report = {
            "project": "AgentBridge-AI",
            "phase": "6.2",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "checks": checks,
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total * 100, 2),
            "first_request_ms": first_ms,
            "cached_request_ms": cached_ms,
            "live_metrics": metrics,
            "simulation_metrics": {
                "temporary_failure": temporary.metrics(),
                "timeout": timeout.metrics(),
                "persistent_failure": permanent.metrics()
            }
        }

        path = ROOT / "reports" / "reliability.json"

        path.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8"
        )

        print("\nTotal Checks:", total)
        print("Passed:", passed)
        print("Failed:", total - passed)
        print("Pass Rate:", report["pass_rate"], "%")
        print("Additional LLM Calls: 0")
        print("Report:", path)

        if all(checks.values()):

            print("\nPHASE 6.2 COMPLETED SUCCESSFULLY")
            print("READY FOR DASHBOARD DEVELOPMENT")

        else:

            print("\nRELIABILITY REVIEW REQUIRED")


if __name__ == "__main__":
    asyncio.run(main())
