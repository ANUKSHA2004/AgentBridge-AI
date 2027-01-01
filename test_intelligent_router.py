import asyncio
import json
from pathlib import Path

from clients.mcp_client import AgentBridgeClient
from intelligence.tool_router import IntelligentToolRouter


ROOT = Path(__file__).resolve().parent


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


async def main():

    heading("AGENTBRIDGE AI - INTELLIGENT TOOL ROUTING")

    router = IntelligentToolRouter()

    tests = [
        (
            "What is our total revenue?",
            "sales",
            "sales_summary",
            {}
        ),
        (
            "Show top 3 products",
            "sales",
            "top_products",
            {"limit": 3}
        ),
        (
            "Find a romantic restaurant",
            "restaurant",
            "recommend_by_vibe",
            {"vibe": "romantic"}
        ),
        (
            "Get details of The Gilded Artichoke",
            "restaurant",
            "get_restaurant_info",
            {"restaurant_name": "The Gilded Artichoke"}
        ),
        (
            "Show reviews for The Gilded Artichoke",
            "restaurant",
            "get_review",
            {"restaurant_name": "The Gilded Artichoke"}
        ),
        (
            "Show sales summary",
            "sales",
            "sales_summary",
            {}
        ),
        (
            "List top 2 products",
            "sales",
            "top_products",
            {"limit": 2}
        ),
        (
            "Find a cozy restaurant",
            "restaurant",
            "recommend_by_vibe",
            {"vibe": "cozy"}
        ),
        (
            "What is the weather today?",
            None,
            None,
            {}
        ),
        (
            "Show top 100 products",
            None,
            None,
            {}
        )
    ]

    passed = 0
    results = []

    heading("PHASE 3.1 - ROUTING VALIDATION")

    for index, (query, server, tool, args) in enumerate(
        tests, 1
    ):

        decision = router.route(query)

        correct = (
            decision.server == server
            and decision.tool == tool
            and decision.arguments == args
            and decision.matched == (tool is not None)
        )

        if correct:
            passed += 1

        print(f"\nTEST {index}")
        print("Query:", query)
        print("Server:", decision.server)
        print("Tool:", decision.tool)
        print("Arguments:", decision.arguments)
        print("Reason:", decision.reason)
        print("Status:", "PASSED" if correct else "FAILED")

        results.append({
            "query": query,
            "decision": decision.to_dict(),
            "passed": correct
        })

    if passed != len(tests):
        raise AssertionError(
            f"{len(tests) - passed} routing tests failed"
        )

    heading("PHASE 3.2 - LIVE MCP TOOL EXECUTION")

    async with AgentBridgeClient() as client:

        await client.connect_server(
            "restaurant",
            "/home/project/server.py"
        )

        await client.connect_server(
            "sales",
            str(ROOT / "servers" / "sales_server.py")
        )

        queries = [
            "What is our total revenue?",
            "Show top 3 products",
            "Get details of The Gilded Artichoke",
            "Find a bohemian chic restaurant",
            "Show reviews for The Gilded Artichoke"
        ]

        for query in queries:

            print("\nUSER:", query)

            response = await router.execute(
                client, query
            )

            print(
                json.dumps(
                    response,
                    indent=2,
                    default=str
                )
            )

            assert response["status"] == "success"

            if response["routing"]["tool"] == "sales_summary":
                assert response["result"]["total_revenue"] == 82500

            if response["routing"]["tool"] == "top_products":
                assert len(response["result"]["products"]) == 3

        heading("PHASE 3.3 - FALLBACK VALIDATION")

        fallback = await router.execute(
            client,
            "What is the weather today?"
        )

        assert fallback["status"] == "clarification_required"

        print("Unsupported query handling: PASSED")

        metrics = client.performance_metrics()

        heading("PERFORMANCE METRICS")

        print(json.dumps(metrics, indent=2, default=str))

        client.export_logs()

        report = {
            "total_routing_tests": len(tests),
            "passed": passed,
            "failed": len(tests) - passed,
            "routing_test_pass_rate": round(
                passed / len(tests) * 100, 2
            ),
            "live_tool_calls": len(queries),
            "results": results,
            "performance": metrics
        }

        report_path = ROOT / "logs" / "routing_validation.json"
        report_path.parent.mkdir(exist_ok=True)

        report_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        heading("FINAL VALIDATION RESULTS")

        print("Total Routing Tests:", len(tests))
        print("Passed:", passed)
        print("Failed:", len(tests) - passed)
        print("Routing Test Pass Rate:", passed / len(tests) * 100, "%")
        print("Live Tool Calls:", len(queries))
        print("Fallback Handling: PASSED")
        print("Report:", report_path)

        print("\nPHASE 3 COMPLETED SUCCESSFULLY")
        print("READY FOR DATABASE INTEGRATION")


if __name__ == "__main__":
    asyncio.run(main())
