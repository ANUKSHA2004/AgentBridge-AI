import re

from intelligence.tool_router import (
    IntelligentToolRouter,
    RoutingDecision
)


class SQLToolRouter(IntelligentToolRouter):

    def route(self, query):

        text = self.normalize(query).lower().rstrip("?.!")

        patterns = {
            "monthly_revenue": (
                r"(?:show |get |display )?"
                r"(?:monthly revenue|monthly sales|"
                r"revenue by month|sales trends)"
            ),

            "regional_sales": (
                r"(?:show |get |display )?"
                r"(?:regional sales|regional revenue|"
                r"sales by region|revenue by region)"
            ),

            "category_performance": (
                r"(?:show |get |display )?"
                r"(?:category performance|category sales|"
                r"sales by category|revenue by category)"
            )
        }

        for tool, pattern in patterns.items():

            if re.fullmatch(pattern, text):

                return RoutingDecision(
                    server="sales",
                    tool=tool,
                    arguments={},
                    reason="SQL analytics request",
                    matched=True
                )

        customer_match = re.fullmatch(
            r"(?:show |list |get )?"
            r"top(?: (\d+))? customers?",
            text
        )

        if customer_match:

            limit = int(customer_match.group(1) or 5)

            if not 1 <= limit <= 20:
                return self.unknown(
                    "Customer limit must be between 1 and 20"
                )

            return RoutingDecision(
                server="sales",
                tool="top_customers",
                arguments={"limit": limit},
                reason="Customer ranking requested",
                matched=True
            )

        region_match = re.fullmatch(
            r"(?:show |get |display )?"
            r"(?:sales|revenue) (?:in|for) ([a-z ]+)",
            text
        )

        if region_match:

            region = region_match.group(1).strip().title()

            return RoutingDecision(
                server="sales",
                tool="sales_by_region",
                arguments={"region": region},
                reason="Region-specific analytics requested",
                matched=True
            )

        return super().route(query)
