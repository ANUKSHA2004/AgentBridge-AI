import re
from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class RoutingDecision:
    server: str | None
    tool: str | None
    arguments: dict[str, Any]
    reason: str
    matched: bool

    def to_dict(self):
        return asdict(self)


class IntelligentToolRouter:

    def __init__(self):

        self.vibes = [
            "bohemian chic",
            "romantic",
            "peaceful",
            "quiet",
            "luxury",
            "cozy",
            "casual",
            "elegant",
            "modern",
            "traditional",
            "family friendly",
            "relaxed",
            "vibrant",
            "trendy",
            "rustic",
            "intimate"
        ]

    @staticmethod
    def normalize(query):
        return " ".join(query.strip().split())

    def route(self, query):

        original = self.normalize(query)
        text = original.lower().rstrip("?.!")

        if not text:
            return self.unknown("Empty query")

        # Product ranking
        product_match = re.fullmatch(
            r"(?:show |list |give me |what are )?"
            r"(?:the )?(?:top|best selling|best-selling)"
            r"(?:\s+(\d+))?\s+products?"
            r"(?: by revenue)?",
            text
        )

        if product_match:

            limit = int(product_match.group(1) or 3)

            if not 1 <= limit <= 20:
                return self.unknown(
                    "Product limit must be between 1 and 20"
                )

            return RoutingDecision(
                server="sales",
                tool="top_products",
                arguments={"limit": limit},
                reason="Product ranking requested",
                matched=True
            )

        # Sales analytics
        if re.fullmatch(
            r"(?:what is |show |give me |calculate |display )?"
            r"(?:(?:our|the|my) )?"
            r"(?:total revenue|revenue|sales summary|"
            r"total sales|sales report|units sold|"
            r"sales analytics|average transaction value)",
            text
        ):
            return RoutingDecision(
                server="sales",
                tool="sales_summary",
                arguments={},
                reason="Sales analytics requested",
                matched=True
            )

        # Restaurant review lookup
        review_match = re.fullmatch(
            r"(?:show |get |find |give me )?"
            r"(?:the )?reviews?\s+"
            r"(?:for|of|about)\s+(.+)",
            original.rstrip("?.!"),
            re.IGNORECASE
        )

        if review_match:

            name = review_match.group(1).strip()

            return RoutingDecision(
                server="restaurant",
                tool="get_review",
                arguments={"restaurant_name": name},
                reason="Restaurant review requested",
                matched=True
            )

        # Restaurant information
        restaurant_match = re.fullmatch(
            r"(?:get details of|show details of|"
            r"tell me about|find information about|"
            r"restaurant info for|show information about)"
            r"\s+(.+)",
            original.rstrip("?.!"),
            re.IGNORECASE
        )

        if restaurant_match:

            name = restaurant_match.group(1).strip()

            return RoutingDecision(
                server="restaurant",
                tool="get_restaurant_info",
                arguments={"restaurant_name": name},
                reason="Restaurant information requested",
                matched=True
            )

        # Atmosphere-based recommendations
        if re.search(
            r"\b(restaurants?|dining|dinner|places? to eat)\b",
            text
        ):

            for vibe in self.vibes:

                if re.search(
                    rf"\b{re.escape(vibe)}\b",
                    text
                ):

                    return RoutingDecision(
                        server="restaurant",
                        tool="recommend_by_vibe",
                        arguments={"vibe": vibe},
                        reason=f"Detected atmosphere preference: {vibe}",
                        matched=True
                    )

        return self.unknown(
            "Please specify a sales or restaurant request."
        )

    @staticmethod
    def unknown(reason):

        return RoutingDecision(
            server=None,
            tool=None,
            arguments={},
            reason=reason,
            matched=False
        )

    async def execute(self, client, query):

        decision = self.route(query)

        if not decision.matched:

            return {
                "status": "clarification_required",
                "routing": decision.to_dict(),
                "result": None
            }

        available = client.tools.get(
            decision.server, {}
        )

        if decision.tool not in available:

            return {
                "status": "tool_unavailable",
                "routing": decision.to_dict(),
                "result": None
            }

        result = await client.execute_tool(
            decision.server,
            decision.tool,
            decision.arguments
        )

        return {
            "status": "success",
            "routing": decision.to_dict(),
            "result": result
        }
