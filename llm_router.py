import asyncio
import json
import re
import time

from intelligence.llm_provider import WatsonxProvider
from intelligence.sql_router import SQLToolRouter


class LLMToolRouter:

    def __init__(self):

        self.provider = WatsonxProvider()
        self.fallback = SQLToolRouter()

        self.allowed_tools = {
            "sales": {
                "sales_summary": {},
                "top_products": {"limit": int},
                "monthly_revenue": {},
                "regional_sales": {},
                "category_performance": {},
                "top_customers": {"limit": int},
                "sales_by_region": {"region": str}
            },
            "restaurant": {
                "get_restaurant_info": {
                    "restaurant_name": str
                },
                "get_review": {
                    "restaurant_name": str
                },
                "recommend_by_vibe": {
                    "vibe": str
                }
            }
        }

    def discover_tools(self, client):

        catalog = []

        for server, tools in client.tools.items():

            for name, metadata in tools.items():

                if name not in self.allowed_tools.get(
                    server, {}
                ):
                    continue

                description = ""

                if isinstance(metadata, dict):
                    description = metadata.get(
                        "description", ""
                    )

                arguments = self.allowed_tools[server][name]

                catalog.append({
                    "server": server,
                    "tool": name,
                    "description": description,
                    "arguments": {
                        key: value.__name__
                        for key, value in arguments.items()
                    }
                })

        return catalog

    def validate(self, client, decision):

        if not isinstance(decision, dict):
            raise ValueError("Invalid decision format")

        server = decision.get("server")
        tool = decision.get("tool")
        arguments = decision.get("arguments", {})

        if not isinstance(server, str):
            raise ValueError("Invalid server")

        if not isinstance(tool, str):
            raise ValueError("Invalid tool")

        if server not in self.allowed_tools:
            raise ValueError("Unknown server")

        if tool not in self.allowed_tools[server]:
            raise ValueError("Tool is not permitted")

        if tool not in client.tools.get(server, {}):
            raise ValueError("Tool is unavailable")

        if not isinstance(arguments, dict):
            raise ValueError("Invalid arguments")

        expected = self.allowed_tools[server][tool]

        if tool in ("top_products", "top_customers"):
            arguments.setdefault("limit", 5)

        if set(arguments) != set(expected):
            raise ValueError("Argument mismatch")

        for key, expected_type in expected.items():

            value = arguments[key]

            if type(value) is not expected_type:
                raise ValueError("Invalid argument type")

            if key == "limit" and not 1 <= value <= 20:
                raise ValueError("Invalid result limit")

            if isinstance(value, str):

                value = value.strip()

                if not value or len(value) > 100:
                    raise ValueError("Invalid text argument")

                arguments[key] = value

        return {
            "server": server,
            "tool": tool,
            "arguments": arguments
        }

    async def route(self, client, question):

        catalog = self.discover_tools(client)

        system_prompt = (
            "You are an MCP tool routing assistant. "
            "Select exactly one appropriate tool from "
            "the supplied catalog. "
            "Return a JSON object only. "
            "Do not include explanations or markdown. "
            "Use only available tools and argument names. "
            "Never generate SQL statements. "
            "For ranking questions use limit 5 by default. "
            "Preserve explicitly requested result counts. "
            "For unrelated or ambiguous questions return "
            '{"server":null,"tool":null,"arguments":{}}. '
            "Expected output format: "
            '{"server":"sales","tool":"top_products",'
            '"arguments":{"limit":5}}'
        )

        prompt = (
            "Available tools:\n"
            + json.dumps(catalog, default=str)
            + "\n\nUser question:\n"
            + question
        )

        usage = {}

        try:

            result = await asyncio.to_thread(
                self.provider.chat,
                prompt,
                system_prompt
            )

            usage = result.get("usage", {})

            text = result["response"].strip()

            text = re.sub(
                r"^```(?:json)?\s*",
                "",
                text,
                flags=re.IGNORECASE
            )

            text = re.sub(r"\s*```$", "", text)

            decision = json.loads(text)

            if (
                isinstance(decision, dict)
                and decision.get("server") is None
                and decision.get("tool") is None
            ):

                return {
                    "matched": False,
                    "mode": "llm",
                    "usage": usage,
                    "message": "Please clarify your request."
                }

            validated = self.validate(
                client,
                decision
            )

            return {
                **validated,
                "matched": True,
                "mode": "llm",
                "usage": usage
            }

        except Exception as error:

            fallback = self.fallback.route(question)

            if fallback.matched:

                validated = self.validate(
                    client,
                    fallback.to_dict()
                )

                return {
                    **validated,
                    "matched": True,
                    "mode": "rule_fallback",
                    "usage": usage,
                    "fallback_reason": type(error).__name__
                }

            return {
                "matched": False,
                "mode": "fallback",
                "usage": usage,
                "message": "Unable to select a suitable tool.",
                "fallback_reason": type(error).__name__
            }

    async def execute(self, client, question):

        start = time.perf_counter()

        decision = await self.route(
            client,
            question
        )

        if not decision["matched"]:

            return {
                "status": "clarification_required",
                "routing": decision,
                "result": None
            }

        result = await client.execute_tool(
            decision["server"],
            decision["tool"],
            decision["arguments"]
        )

        latency = round(
            (time.perf_counter() - start) * 1000,
            2
        )

        return {
            "status": "success",
            "routing": decision,
            "result": result,
            "latency_ms": latency
        }
