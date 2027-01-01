import asyncio
import json
import time
import uuid

from datetime import datetime, timezone

from agents.multi_tool_agent import MultiToolAgent
from evaluation.grounding import GroundingEvaluator


class BusinessAnalyticsAgent:

    name = "Business Analytics Agent"

    async def run(self, client, engine, tasks):

        if not tasks:
            return []

        if any(task["server"] != "sales" for task in tasks):
            raise ValueError("Invalid business task")

        return await engine.execute_plan(
            client,
            tasks
        )


class RestaurantAgent:

    name = "Restaurant Discovery Agent"

    async def run(self, client, engine, tasks):

        if not tasks:
            return []

        if any(
            task["server"] != "restaurant"
            for task in tasks
        ):
            raise ValueError("Invalid restaurant task")

        return await engine.execute_plan(
            client,
            tasks
        )


class VerificationAgent:

    name = "Verification Agent"

    def __init__(self):

        self.evaluator = GroundingEvaluator()

    def run(self, engine, results):

        insights = engine.calculate_insights(results)

        if not insights:

            return {
                "status": "no_verifiable_claims",
                "verified_claims": {},
                "evaluation": None
            }

        evaluation = self.evaluator.evaluate(insights)

        verified = {
            item["metric"]: item["expected"]
            for item in evaluation["results"]
            if item["verified"]
        }

        status = (
            "verified"
            if len(verified) == len(insights)
            else "review_required"
        )

        return {
            "status": status,
            "verified_claims": verified,
            "evaluation": evaluation
        }


class ReportAgent:

    name = "Report Generation Agent"

    def run(self, verification, restaurant_results, failures):

        lines = [
            "# AgentBridge AI Report",
            "",
            "## Verified Business Insights",
            ""
        ]

        verified = verification["verified_claims"]

        if not verified:

            lines.append(
                "No independently verified business metrics."
            )

        for key, value in verified.items():

            label = key.replace("_", " ").title()

            if key.endswith("_inr"):
                value = f"INR {value:,.0f}"

            elif key.endswith("_percent"):
                value = f"{value:.2f}%"

            elif isinstance(value, int):
                value = f"{value:,}"

            lines.append(f"- {label}: {value}")

        if verification["status"] == "review_required":

            lines.append(
                "\nUnverified business metrics were withheld."
            )

        if restaurant_results:

            lines.extend([
                "",
                "## Restaurant Information",
                "",
                "Source: Restaurant MCP Server",
                ""
            ])

            for item in restaurant_results:

                if item["status"] == "success":

                    lines.append(
                        json.dumps(
                            item["output"],
                            indent=2,
                            default=str
                        )
                    )

        if failures:

            lines.extend([
                "",
                "## Execution Warnings",
                ""
            ])

            for item in failures:

                lines.append(
                    f"- {item['tool']} could not be completed."
                )

        return "\n".join(lines)


class SupervisorAgent:

    name = "Supervisor Agent"

    def __init__(self):

        self.engine = MultiToolAgent()

        self.business = BusinessAnalyticsAgent()

        self.restaurant = RestaurantAgent()

        self.verifier = VerificationAgent()

        self.reporter = ReportAgent()

    async def run(self, client, question):

        if not question.strip():
            raise ValueError("Question cannot be empty")

        execution_id = uuid.uuid4().hex

        start = time.perf_counter()

        trace = []

        def record(agent, action, status):

            trace.append({
                "agent": agent,
                "action": action,
                "status": status,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat()
            })

        record(
            self.name,
            "Request received",
            "started"
        )

        plan, usage = await self.engine.create_plan(
            client,
            question
        )

        if not plan:

            return {
                "status": "clarification_required",
                "message": "Please clarify your request.",
                "trace": trace
            }

        record(
            self.name,
            "Execution plan generated",
            "completed"
        )

        business_tasks = [
            item for item in plan
            if item["server"] == "sales"
        ]

        restaurant_tasks = [
            item for item in plan
            if item["server"] == "restaurant"
        ]

        business_results = []

        restaurant_results = []

        if business_tasks:

            record(
                self.business.name,
                "SQL analytics delegated",
                "started"
            )

            business_results = await self.business.run(
                client,
                self.engine,
                business_tasks
            )

            record(
                self.business.name,
                "SQL analytics executed",
                "completed" if all(
                    r["status"] == "success"
                    for r in business_results
                ) else "partial"
            )

        if restaurant_tasks:

            record(
                self.restaurant.name,
                "Restaurant tasks delegated",
                "started"
            )

            restaurant_results = await self.restaurant.run(
                client,
                self.engine,
                restaurant_tasks
            )

            record(
                self.restaurant.name,
                "Restaurant search executed",
                "completed" if all(
                    r["status"] == "success"
                    for r in restaurant_results
                ) else "partial"
            )

        all_results = (
            business_results
            + restaurant_results
        )

        failures = [
            result for result in all_results
            if result["status"] != "success"
        ]

        verification = self.verifier.run(
            self.engine,
            business_results
        )

        record(
            self.verifier.name,
            "Structured business claim verification",
            verification["status"]
        )

        report = self.reporter.run(
            verification,
            restaurant_results,
            failures
        )

        record(
            self.reporter.name,
            "Consolidated report generated",
            "completed"
        )

        elapsed = round(
            (time.perf_counter() - start) * 1000,
            3
        )

        active_agents = list(dict.fromkeys(
            item["agent"]
            for item in trace
        ))

        if len(failures) == len(all_results):
            status = "failed"

        elif failures or verification["status"] == "review_required":
            status = "partial"

        elif business_tasks and not verification["verified_claims"]:
            status = "review_required"

        else:
            status = "success"

        return {
            "execution_id": execution_id,
            "status": status,
            "question": question,
            "execution_plan": plan,
            "active_agents": active_agents,
            "trace": trace,
            "business_results": business_results,
            "restaurant_results": restaurant_results,
            "verification": verification,
            "report": report,
            "metrics": {
                "agents_activated": len(active_agents),
                "tools_planned": len(plan),
                "successful_tools": (
                    len(all_results) - len(failures)
                ),
                "failed_tools": len(failures),
                "verified_claims": len(
                    verification["verified_claims"]
                ),
                "reported_tokens": usage.get(
                    "total_tokens", 0
                ),
                "latency_ms": elapsed
            }
        }
