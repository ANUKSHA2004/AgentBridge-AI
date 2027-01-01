import asyncio
import json
import uuid
import time

from agents.multi_tool_agent import MultiToolAgent
from memory.conversation_store import ConversationStore


class ConversationalAgent:

    def __init__(self, session_id=None, store=None):

        self.session_id = session_id or uuid.uuid4().hex

        self.store = store or ConversationStore()

        self.agent = MultiToolAgent()

    async def resolve_query(self, question):

        history = self.store.history(
            self.session_id,
            limit=4
        )

        if not history:

            return {
                "query": question,
                "context_used": False,
                "tokens": 0
            }

        context = [
            {
                "previous_question": item["resolved_query"],
                "tools": item["tools_used"]
            }
            for item in history
        ]

        system_prompt = (
            "You are a conversation context resolver. "
            "Rewrite the latest user question as a standalone "
            "question using relevant previous questions. "
            "If the question is already independent, "
            "preserve it unchanged. "
            "Do not answer the question. "
            "Do not invent numbers or facts. "
            "Preserve explicitly requested counts and locations. "
            "Return only the rewritten question as plain text. "
            "Example: previous question is revenue in Chennai, "
            "latest question is What about Bengaluru? "
            "Return What is the revenue in Bengaluru?"
        )

        prompt = json.dumps({
            "conversation_history": context,
            "latest_question": question
        })

        result = await asyncio.to_thread(
            self.agent.provider.chat,
            prompt,
            system_prompt
        )

        resolved = result["response"].strip().strip('"')

        if not resolved or len(resolved) > 1000:
            raise ValueError("Invalid rewritten question")

        return {
            "query": resolved,
            "context_used": True,
            "tokens": (
                result.get("usage") or {}
            ).get("total_tokens", 0)
        }

    async def chat(self, client, question):

        if not question.strip():
            raise ValueError("Question cannot be empty")

        start = time.perf_counter()

        resolution = await self.resolve_query(
            question.strip()
        )

        resolved = resolution["query"]

        output = await self.agent.run(
            client,
            resolved
        )

        if output["status"] == "clarification_required":

            return {
                "status": "clarification_required",
                "message": output["message"],
                "original_question": question,
                "resolved_question": resolved
            }

        tools = [
            item["tool"]
            for item in output["results"]
            if item["status"] == "success"
        ]

        response = output.get("summary", "")

        if output.get("summary_status") != "success":

            response = json.dumps(
                [
                    item["output"]
                    for item in output["results"]
                    if item["status"] == "success"
                ],
                default=str,
                indent=2
            )

        if output["status"] == "success":

            self.store.save(
                session_id=self.session_id,
                user_query=question,
                resolved_query=resolved,
                assistant_response=response,
                tools_used=tools
            )

        latency = round(
            (time.perf_counter() - start) * 1000,
            2
        )

        return {
            "status": output["status"],
            "original_question": question,
            "resolved_question": resolved,
            "context_used": resolution["context_used"],
            "response": response,
            "tools_used": tools,
            "results": output["results"],
            "insights": output["insights"],
            "history_count": self.store.count(
                self.session_id
            ),
            "latency_ms": latency,
            "reported_tokens": (
                output["metrics"]["reported_tokens"]
                + resolution["tokens"]
            )
        }

    def get_history(self, limit=10):

        return self.store.history(
            self.session_id,
            limit
        )

    def clear_memory(self):

        return self.store.clear(
            self.session_id
        )
