import asyncio
import json
import time

from pathlib import Path

from clients.mcp_client import AgentBridgeClient
from intelligence.sql_router import SQLToolRouter


ROOT = Path(__file__).resolve().parent


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


async def main():

    heading("AGENTBRIDGE AI - SQL MCP INTEGRATION")

    router = SQLToolRouter()

    baseline = json.loads(
        (ROOT / "reports" / "database_validation.json")
        .read_text(encoding="utf-8")
    )["analytics"]

    tests = [
        ("What is our total revenue?", "sales_summary"),
        ("Show top 5 products", "top_products"),
        ("Show monthly revenue", "monthly_revenue"),
        ("Show regional sales", "regional_sales"),
        ("Show category performance", "category_performance"),
        ("Show top 10 customers", "top_customers"),
        ("Show sales in Chennai", "sales_by_region")
    ]

    results = {}
    timings = {}

    async with AgentBridgeClient() as client:

        heading("STEP 1 - SERVER CONNECTION")

        await client.connect_server(
            "restaurant",
            "/home/project/server.py"
        )

        await client.connect_server(
            "sales",
            str(ROOT / "servers" / "sql_server.py")
        )

        print("Restaurant Server: CONNECTED")
        print("SQL Analytics Server: CONNECTED")

        heading("STEP 2 - TOOL DISCOVERY")

        for server, tools in client.tools.items():

            print(f"\n{server.upper()} SERVER")

            for tool in tools:
                print(" -", tool)

        total_tools = sum(
            len(tools)
            for tools in client.tools.values()
        )

        expected = {tool for _, tool in tests}

        assert expected.issubset(client.tools["sales"])

        print("\nTotal Available Tools:", total_tools)

        heading("STEP 3 - NATURAL LANGUAGE SQL ANALYTICS")

        for number, (question, expected_tool) in enumerate(
            tests, 1
        ):

            print(f"\nTEST {number}")
            print("User:", question)

            start = time.perf_counter()

            answer = await router.execute(
                client,
                question
            )

            latency = round(
                (time.perf_counter() - start) * 1000,
                3
            )

            assert answer["status"] == "success"

            assert answer["routing"]["tool"] == expected_tool

            result = answer["result"]

            assert result["status"] == "success"
            assert result["source"] == "SQLite"

            data = result["data"]

            assert data

            results[expected_tool] = data
            timings[expected_tool] = latency

            print("Selected Tool:", expected_tool)
            print("Latency:", latency, "ms")

            print(
                json.dumps(
                    data,
                    indent=2,
                    default=str
                )
            )

        heading("STEP 4 - BUSINESS DATA VALIDATION")

        summary = results["sales_summary"]

        revenue = summary["total_revenue"]

        assert summary["total_transactions"] == 1000

        assert revenue == baseline["total_revenue_inr"]

        assert summary["total_units"] == baseline["units_sold"]

        assert len(results["monthly_revenue"]) == 12

        assert len(results["regional_sales"]) == 8

        assert len(results["top_products"]) == 5

        assert len(results["top_customers"]) == 10

        assert [
            row["product_name"]
            for row in results["top_products"]
        ] == [
            row["product"]
            for row in baseline["top_products"]
        ]

        for tool in [
            "monthly_revenue",
            "regional_sales",
            "category_performance"
        ]:

            calculated = sum(
                row["revenue"]
                for row in results[tool]
            )

            assert calculated == revenue

            print(tool, ": RECONCILED")

        chennai = next(
            row for row in results["regional_sales"]
            if row["region"] == "Chennai"
        )

        assert (
            results["sales_by_region"][0]["revenue"]
            == chennai["revenue"]
        )

        print("Chennai Revenue: VERIFIED")

        heading("STEP 5 - INPUT VALIDATION")

        invalid = router.route(
            "Show top 100 customers"
        )

        assert not invalid.matched

        print("Invalid customer limit: PASSED")

        missing = await router.execute(
            client,
            "Show sales in Unknowncity"
        )

        assert missing["result"]["data"] == []

        print("Unknown region handling: PASSED")

        heading("STEP 6 - RESTAURANT REGRESSION TEST")

        restaurant = await router.execute(
            client,
            "Get details of The Gilded Artichoke"
        )

        assert restaurant["status"] == "success"

        assert (
            "gilded artichoke"
            in str(restaurant["result"]).lower()
        )

        print("Restaurant routing preserved: PASSED")

        heading("STEP 7 - PERFORMANCE MONITORING")

        metrics = client.performance_metrics()

        print(json.dumps(metrics, indent=2, default=str))

        report = {
            "phase": "4.2",
            "database": "SQLite",
            "dataset_type": "Synthetic",
            "connected_servers": len(client.tools),
            "available_tools": total_tools,
            "sql_tests_passed": len(tests),
            "total_revenue": revenue,
            "latency_ms": timings,
            "performance": metrics,
            "results": results
        }

        path = ROOT / "reports" / "sql_integration.json"

        path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        client.export_logs()

        heading("FINAL SQL INTEGRATION RESULTS")

        print("SQL Server Connection    : PASSED")
        print("SQL Tool Discovery       : PASSED")
        print("Natural Language Routing : PASSED")
        print("Revenue Validation       : PASSED")
        print("Monthly Analytics        : PASSED")
        print("Regional Analytics       : PASSED")
        print("Category Analytics       : PASSED")
        print("Customer Analytics       : PASSED")
        print("Input Validation         : PASSED")
        print("Restaurant Regression    : PASSED")

        print("Connected Servers        :", len(client.tools))
        print("Available Tools          :", total_tools)
        print("SQL Analytics Tests      :", len(tests))
        print("Total Transactions       :", summary["total_transactions"])
        print(f"Total Revenue            : INR {revenue:,}")

        print("Report:", path)

        print("\nPHASE 4.2 COMPLETED SUCCESSFULLY")
        print("READY FOR LLM INTEGRATION")


if __name__ == "__main__":
    asyncio.run(main())
