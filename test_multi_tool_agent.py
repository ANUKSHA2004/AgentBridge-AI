import asyncio
import json

from pathlib import Path
from datetime import datetime, timezone

from agents.multi_tool_agent import MultiToolAgent
from clients.mcp_client import AgentBridgeClient


ROOT = Path(__file__).resolve().parent


def heading(title):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


async def main():

    heading("AGENTBRIDGE AI - MULTI-TOOL REASONING")

    agent = MultiToolAgent()

    question = (
        "Calculate our total revenue, identify the top "
        "five products by revenue, compare all regions "
        "and analyze monthly revenue growth."
    )

    async with AgentBridgeClient() as client:

        heading("STEP 1 - MCP CONNECTION")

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
            len(agent.router.discover_tools(client))
        )

        heading("STEP 2 - USER QUESTION")

        print(question)

        heading("STEP 3 - AI PLANNING AND EXECUTION")

        output = await agent.run(
            client,
            question
        )

        if not output.get("plan"):

            print("No execution plan generated")
            print(output)
            return

        heading("STEP 4 - AI EXECUTION PLAN")

        for index, step in enumerate(output["plan"], 1):

            print(f"\nStep {index}")
            print("Server:", step["server"])
            print("Tool:", step["tool"])
            print("Arguments:", step["arguments"])

        heading("STEP 5 - TOOL EXECUTION RESULTS")

        for item in output["results"]:

            print(
                f"{item['tool']:25} | "
                f"{item['status']:10} | "
                f"{item['latency_ms']} ms"
            )

        heading("STEP 6 - CALCULATED BUSINESS INSIGHTS")

        print(
            json.dumps(
                output["insights"],
                indent=2,
                default=str
            )
        )

        heading("STEP 7 - AI GENERATED BUSINESS REPORT")

        print(output["summary"])

        heading("STEP 8 - PERFORMANCE METRICS")

        print(
            json.dumps(
                output["metrics"],
                indent=2
            )
        )

        heading("STEP 9 - EXECUTION VALIDATION")

        expected_tools = {
            "sales_summary",
            "top_products",
            "regional_sales",
            "monthly_revenue"
        }

        actual_tools = {
            step["tool"]
            for step in output["plan"]
        }

        baseline = json.loads(
            (ROOT / "reports" / "database_validation.json")
            .read_text(encoding="utf-8")
        )["analytics"]

        data = {
            item["tool"]: item["output"].get("data")
            for item in output["results"]
            if item["status"] == "success"
            and item["server"] == "sales"
            and isinstance(item["output"], dict)
        }

        revenue = baseline["total_revenue_inr"]

        checks = {

            "Correct Tool Selection": (
                actual_tools == expected_tools
                and len(output["plan"]) == 4
            ),

            "All Tools Executed": (
                output["metrics"]["successful_tools"] == 4
            ),

            "No Tool Failures": (
                output["metrics"]["failed_tools"] == 0
            ),

            "Revenue Verification": (
                output["insights"].get(
                    "total_revenue_inr"
                ) == revenue
            ),

            "Product Ranking": (
                [
                    row["product_name"]
                    for row in data.get("top_products", [])
                ] == [
                    row["product"]
                    for row in baseline["top_products"]
                ]
            ),

            "Monthly Revenue": (
                {
                    row["month"]: row["revenue"]
                    for row in data.get("monthly_revenue", [])
                } == baseline["monthly_revenue"]
            ),

            "Regional Revenue": (
                {
                    row["region"]: row["revenue"]
                    for row in data.get("regional_sales", [])
                } == {
                    row["region"]: row["revenue"]
                    for row in baseline["regional_sales"]
                }
            ),

            "AI Summary Generated": (
                output["summary_status"] == "success"
                and bool(output["summary"].strip())
            )
        }

        for name, passed in checks.items():

            print(
                f"{name:28} : "
                f"{'PASSED' if passed else 'FAILED'}"
            )

        passed = sum(checks.values())

        report = {
            "project": "AgentBridge-AI",
            "phase": "5.4",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "model": agent.provider.model_id,
            "validation": checks,
            "passed": passed,
            "total": len(checks),
            "execution": output
        }

        path = ROOT / "reports" / "multi_tool_reasoning.json"

        path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        client.export_logs()

        heading("FINAL MULTI-TOOL VALIDATION")

        print("Total Checks:", len(checks))
        print("Passed:", passed)
        print("Failed:", len(checks) - passed)

        print(
            "Validation Pass Rate:",
            round(passed / len(checks) * 100, 2),
            "%"
        )

        print("Report:", path)

        if all(checks.values()):

            print("\nPHASE 5.4 COMPLETED SUCCESSFULLY")
            print("READY FOR CONVERSATION MEMORY")

        else:

            print("\nMULTI-TOOL OPTIMIZATION REQUIRED")


if __name__ == "__main__":
    asyncio.run(main())
