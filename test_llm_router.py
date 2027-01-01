import asyncio
import json

from pathlib import Path
from datetime import datetime, timezone

from clients.mcp_client import AgentBridgeClient
from intelligence.llm_router import LLMToolRouter


ROOT = Path(__file__).resolve().parent


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


async def main():

    heading("AGENTBRIDGE AI - LLM TOOL ROUTING")

    router = LLMToolRouter()

    tests = [
        {
            "question": "How much money did our business generate?",
            "expected": "sales_summary",
            "arguments": {}
        },
        {
            "question": "Which five products generated the highest revenue?",
            "expected": "top_products",
            "arguments": {"limit": 5}
        },
        {
            "question": "Compare revenue across all our cities.",
            "expected": "regional_sales",
            "arguments": {}
        },
        {
            "question": "Who are our top three customers by spending?",
            "expected": "top_customers",
            "arguments": {"limit": 3}
        },
        {
            "question": "How have our sales changed month by month?",
            "expected": "monthly_revenue",
            "arguments": {}
        },
        {
            "question": "How much revenue did Chennai generate?",
            "expected": "sales_by_region",
            "arguments": {"region": "Chennai"}
        },
        {
            "question": "Find a romantic restaurant.",
            "expected": "recommend_by_vibe",
            "arguments": {"vibe": "romantic"}
        }
    ]

    records = []

    passed = 0
    llm_correct = 0
    fallback_count = 0
    total_tokens = 0

    async with AgentBridgeClient() as client:

        heading("STEP 1 - MCP SERVER CONNECTION")

        await client.connect_server(
            "restaurant",
            "/home/project/server.py"
        )

        await client.connect_server(
            "sales",
            str(ROOT / "servers" / "sql_server.py")
        )

        print("Restaurant Server: CONNECTED")
        print("SQL Server: CONNECTED")

        heading("STEP 2 - DYNAMIC TOOL DISCOVERY")

        tools = router.discover_tools(client)

        for tool in tools:

            print(
                f"{tool['server']:15} | "
                f"{tool['tool']}"
            )

        print("\nTotal Tools:", len(tools))

        heading("STEP 3 - LIVE AI ROUTING EVALUATION")

        for index, test in enumerate(tests, 1):

            question = test["question"]

            print("\n" + "-" * 65)
            print(f"TEST {index}")
            print("User:", question)

            try:

                answer = await router.execute(
                    client,
                    question
                )

                decision = answer["routing"]

                selected = decision.get("tool")
                mode = decision.get("mode")
                args = decision.get("arguments", {})

                usage = decision.get("usage") or {}

                tokens = usage.get("total_tokens", 0)

                total_tokens += tokens

                if mode != "llm":
                    fallback_count += 1

                correct = (
                    selected == test["expected"]
                    and args == test["arguments"]
                    and answer["status"] == "success"
                    and answer["result"] is not None
                )

                if correct:
                    passed += 1

                    if mode == "llm":
                        llm_correct += 1

                print("Expected Tool:", test["expected"])
                print("Selected Tool:", selected)
                print("Arguments:", args)
                print("Routing Mode:", mode)
                print("Tokens:", tokens)
                print("Latency:", answer.get("latency_ms"), "ms")
                print("Status:", "PASSED" if correct else "FAILED")

                if decision.get("fallback_reason"):
                    print(
                        "Fallback Reason:",
                        decision["fallback_reason"]
                    )

                print("\nResult Preview:")

                print(
                    json.dumps(
                        answer["result"],
                        indent=2,
                        default=str
                    )[:500]
                )

                records.append({
                    "question": question,
                    "expected_tool": test["expected"],
                    "selected_tool": selected,
                    "arguments": args,
                    "routing_mode": mode,
                    "tokens": tokens,
                    "latency_ms": answer.get("latency_ms"),
                    "passed": correct
                })

            except Exception as error:

                print("FAILED:", type(error).__name__)

                records.append({
                    "question": question,
                    "passed": False,
                    "error": type(error).__name__
                })

        heading("STEP 4 - TOOL VALIDATION TESTS")

        invalid_decisions = [
            {
                "server": "unknown",
                "tool": "sales_summary",
                "arguments": {}
            },
            {
                "server": "sales",
                "tool": "top_products",
                "arguments": {"limit": 1000}
            },
            {
                "server": "sales",
                "tool": "unregistered_tool",
                "arguments": {}
            }
        ]

        rejected = 0

        for decision in invalid_decisions:

            try:
                router.validate(client, decision)

            except ValueError:
                rejected += 1

        print("Invalid Decisions Rejected:", rejected, "/ 3")

        heading("STEP 5 - PERFORMANCE REPORT")

        metrics = client.performance_metrics()

        accuracy = round(
            passed / len(tests) * 100,
            2
        )

        llm_accuracy = round(
            llm_correct / len(tests) * 100,
            2
        )

        report = {
            "project": "AgentBridge-AI",
            "phase": "5.3",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "model": router.provider.model_id,
            "total_tests": len(tests),
            "passed": passed,
            "failed": len(tests) - passed,
            "overall_test_pass_rate": accuracy,
            "llm_only_pass_rate": llm_accuracy,
            "fallback_count": fallback_count,
            "reported_tokens": total_tokens,
            "invalid_decisions_rejected": rejected,
            "performance": metrics,
            "results": records
        }

        report_path = ROOT / "reports" / "llm_routing.json"

        report_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        client.export_logs()

        heading("FINAL LLM ROUTING RESULTS")

        print("Available Tools:", len(tools))
        print("Total Tests:", len(tests))
        print("Passed:", passed)
        print("Failed:", len(tests) - passed)
        print("Overall Test Pass Rate:", accuracy, "%")
        print("LLM Only Pass Rate:", llm_accuracy, "%")
        print("Fallback Count:", fallback_count)
        print("Reported Token Usage:", total_tokens)
        print("Invalid Decisions Rejected:", rejected, "/ 3")
        print("Report:", report_path)

        if (
            passed == len(tests)
            and llm_correct == len(tests)
            and rejected == 3
            and len(tools) == 10
        ):

            print("\nPHASE 5.3 COMPLETED SUCCESSFULLY")
            print("READY FOR MULTI-TOOL REASONING")

        else:

            print("\nROUTING OPTIMIZATION REQUIRED")
            print("Review failed and fallback decisions.")


if __name__ == "__main__":
    asyncio.run(main())
