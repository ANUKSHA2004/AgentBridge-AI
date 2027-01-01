import asyncio
import json
import uuid

from pathlib import Path
from datetime import datetime, timezone

from agents.conversational_agent import ConversationalAgent
from clients.mcp_client import AgentBridgeClient
from memory.conversation_store import ConversationStore


ROOT = Path(__file__).resolve().parent


def heading(title):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


async def main():

    heading("AGENTBRIDGE AI - CONVERSATION MEMORY")

    session_a = uuid.uuid4().hex
    session_b = uuid.uuid4().hex

    store = ConversationStore()

    agent = ConversationalAgent(
        session_id=session_a,
        store=store
    )

    second_agent = ConversationalAgent(
        session_id=session_b,
        store=store
    )

    baseline = json.loads(
        (ROOT / "reports" / "database_validation.json")
        .read_text(encoding="utf-8")
    )["analytics"]

    regional_revenue = {
        row["region"]: row["revenue"]
        for row in baseline["regional_sales"]
    }

    checks = {}
    records = []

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

        questions = [
            (
                "What is the total revenue generated in Chennai?",
                "Chennai"
            ),
            (
                "What about Bengaluru?",
                "Bengaluru"
            ),
            (
                "And Hyderabad?",
                "Hyderabad"
            )
        ]

        for index, (question, region) in enumerate(
            questions, 1
        ):

            heading(f"CONVERSATION TURN {index}")

            result = await agent.chat(
                client,
                question
            )

            print("User:", question)

            print(
                "Resolved Question:",
                result.get("resolved_question")
            )

            print(
                "Context Used:",
                result.get("context_used")
            )

            print(
                "Selected Tools:",
                result.get("tools_used")
            )

            print("\nAI Response:\n")

            print(
                result.get("response")
                or result.get("message")
            )

            print(
                "\nMemory Count:",
                result.get("history_count")
            )

            print(
                "Latency:",
                result.get("latency_ms"),
                "ms"
            )

            print(
                "Tokens:",
                result.get("reported_tokens")
            )

            valid_region = False

            for item in result.get("results", []):

                if (
                    item["tool"] == "sales_by_region"
                    and item["status"] == "success"
                ):

                    rows = item["output"].get(
                        "data", []
                    )

                    if rows:

                        valid_region = (
                            rows[0]["region"].lower()
                            == region.lower()
                            and rows[0]["revenue"]
                            == regional_revenue[region]
                        )

            checks[f"{region} Revenue Retrieval"] = (
                valid_region
            )

            checks[f"Turn {index} Context Handling"] = (
                result.get("context_used") == (index > 1)
            )

            records.append({
                "turn": index,
                "question": question,
                "resolved_question": result.get(
                    "resolved_question"
                ),
                "tools": result.get("tools_used"),
                "tokens": result.get("reported_tokens", 0),
                "latency_ms": result.get("latency_ms"),
                "verified": valid_region
            })

        heading("STEP 2 - MEMORY PERSISTENCE")

        reloaded_store = ConversationStore()

        restored_history = reloaded_store.history(
            session_a
        )

        checks["Persistent Memory"] = (
            len(restored_history) == 3
        )

        print("Restored Conversations:", len(restored_history))

        heading("STEP 3 - SESSION ISOLATION")

        checks["Session Isolation"] = (
            len(second_agent.get_history()) == 0
            and store.count(session_a) == 3
        )

        print("Session A:", store.count(session_a))
        print("Session B:", store.count(session_b))

        heading("STEP 4 - HISTORY ORDERING")

        checks["Conversation Ordering"] = (
            [
                item["user_query"]
                for item in restored_history
            ] == [
                question
                for question, region in questions
            ]
        )

        heading("STEP 5 - MEMORY CLEARING")

        deleted = agent.clear_memory()

        checks["Memory Clearing"] = (
            deleted == 3
            and store.count(session_a) == 0
        )

        print("Test Conversations Cleared:", deleted)

        client.export_logs()

        heading("FINAL MEMORY VALIDATION RESULTS")

        for name, passed in checks.items():

            print(
                f"{name:32} : "
                f"{'PASSED' if passed else 'FAILED'}"
            )

        total = len(checks)
        passed = sum(checks.values())

        total_tokens = sum(
            item["tokens"]
            for item in records
        )

        report = {
            "project": "AgentBridge-AI",
            "phase": "5.5",
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(
                passed / total * 100, 2
            ),
            "reported_tokens": total_tokens,
            "validation": checks,
            "conversations": records
        }

        path = ROOT / "reports" / "conversation_memory.json"

        path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8"
        )

        print("\nTotal Checks:", total)
        print("Passed:", passed)
        print("Failed:", total - passed)
        print("Pass Rate:", report["pass_rate"], "%")
        print("Reported Tokens:", total_tokens)
        print("Report:", path)

        if all(checks.values()):

            print("\nPHASE 5.5 COMPLETED SUCCESSFULLY")
            print("READY FOR GROUNDED RESPONSE EVALUATION")

        else:

            print("\nMEMORY OPTIMIZATION REQUIRED")


if __name__ == "__main__":
    asyncio.run(main())
