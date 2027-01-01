import asyncio
import json

from pathlib import Path
from datetime import datetime, timezone

from clients.mcp_client import AgentBridgeClient
from agents.orchestrator import SupervisorAgent


ROOT = Path(__file__).resolve().parent


def heading(title):

    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)


async def main():

    heading("AGENTBRIDGE AI - MULTI-AGENT ORCHESTRATION")

    supervisor = SupervisorAgent()

    question = (
        "Perform the following three independent tasks. "
        "Calculate total business sales revenue. "
        "Identify the top five products by revenue. "
        "Retrieve restaurant information for "
        "The Gilded Artichoke."
    )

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

        print("Connected Servers:", len(client.tools))

        print(
            "Available Tools:",
            sum(
                len(tools)
                for tools in client.tools.values()
            )
        )

        heading("STEP 2 - USER REQUEST")

        print(question)

        heading("STEP 3 - SUPERVISOR EXECUTION")

        result = await supervisor.run(
            client,
            question
        )

        if result["status"] == "clarification_required":

            print("Planning requires clarification")
            print(result["message"])
            return

        heading("STEP 4 - ACTIVE AGENTS")

        for index, name in enumerate(
            result["active_agents"], 1
        ):

            print(f"{index}. {name}")

        heading("STEP 5 - TASK DELEGATION")

        for index, step in enumerate(
            result["execution_plan"], 1
        ):

            print(f"\nTask {index}")
            print("Server:", step["server"])
            print("Tool:", step["tool"])
            print("Arguments:", step["arguments"])

        heading("STEP 6 - AGENT EXECUTION TRACE")

        for item in result["trace"]:

            print(
                f"{item['agent']:30} | "
                f"{item['status']}"
            )

        heading("STEP 7 - VERIFIED BUSINESS REPORT")

        print(result["report"][:3000])

        heading("STEP 8 - PERFORMANCE METRICS")

        print(
            json.dumps(
                result["metrics"],
                indent=2
            )
        )

        baseline = json.loads(
            (
                ROOT / "reports" / "database_validation.json"
            ).read_text(encoding="utf-8")
        )["analytics"]

        expected_tools = {
            "sales_summary",
            "top_products",
            "get_restaurant_info"
        }

        actual_tools = {
            item["tool"]
            for item in result["execution_plan"]
        }

        verified = result["verification"]["verified_claims"]

        restaurant_valid = any(
            item["status"] == "success"
            and "gilded artichoke"
            in str(item["output"]).lower()
            and "not_found"
            not in str(item["output"]).lower()
            for item in result["restaurant_results"]
        )

        products = next(
            (
                item["output"]["data"]
                for item in result["business_results"]
                if item["tool"] == "top_products"
                and item["status"] == "success"
            ),
            []
        )

        checks = {
            "Supervisor Execution":
                result["status"] == "success",

            "Five Agents Activated":
                len(result["active_agents"]) == 5,

            "Correct Tool Selection":
                actual_tools == expected_tools,

            "Business Agent Execution":
                len(result["business_results"]) == 2,

            "Restaurant Agent Execution":
                restaurant_valid,

            "Revenue Verification":
                verified.get("total_revenue_inr")
                == baseline["total_revenue_inr"],

            "Product Ranking Verification":
                [
                    row["product_name"]
                    for row in products
                ] == [
                    row["product"]
                    for row in baseline["top_products"]
                ],

            "Grounding Verification":
                result["verification"]["status"]
                == "verified",

            "Report Generation":
                bool(result["report"].strip()),

            "Execution Trace":
                bool(result["trace"]),

            "No Tool Failures":
                result["metrics"]["failed_tools"] == 0,

            "Cross Server Execution":
                {
                    item["server"]
                    for item in result["execution_plan"]
                } == {"sales", "restaurant"}
        }

        heading("FINAL MULTI-AGENT VALIDATION")

        for name, passed in checks.items():

            print(
                f"{name:35} : "
                f"{'PASSED' if passed else 'FAILED'}"
            )

        passed = sum(checks.values())
        total = len(checks)

        report = {
            "project": "AgentBridge-AI",
            "phase": "6.1",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "validation": checks,
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total * 100, 2),
            "execution": result
        }

        path = ROOT / "reports" / "multi_agent_validation.json"

        path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        client.export_logs()

        print("\nTotal Checks:", total)
        print("Passed:", passed)
        print("Failed:", total - passed)
        print("Pass Rate:", report["pass_rate"], "%")

        print(
            "Active Agents:",
            result["metrics"]["agents_activated"]
        )

        print(
            "Successful Tool Calls:",
            result["metrics"]["successful_tools"]
        )

        print("Report:", path)

        if all(checks.values()):

            print("\nPHASE 6.1 COMPLETED SUCCESSFULLY")
            print("READY FOR ORCHESTRATION OPTIMIZATION")

        else:

            print("\nMULTI-AGENT REVIEW REQUIRED")


if __name__ == "__main__":
    asyncio.run(main())
