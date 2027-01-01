import asyncio
import json
import time
import copy

from collections import OrderedDict


class ResilientMCPClient:

    def __init__(
        self,
        client,
        timeout=15,
        max_retries=2,
        cache_ttl=60,
        cache_size=100,
        backoff=0.5
    ):

        self.client = client
        self.timeout = timeout
        self.max_retries = max_retries
        self.cache_ttl = cache_ttl
        self.cache_size = cache_size
        self.backoff = backoff

        self.cache = OrderedDict()

        self.cacheable = {
            ("sales", "sales_summary"),
            ("sales", "top_products"),
            ("sales", "monthly_revenue"),
            ("sales", "regional_sales"),
            ("sales", "category_performance"),
            ("sales", "top_customers"),
            ("sales", "sales_by_region"),
            ("restaurant", "get_restaurant_info"),
            ("restaurant", "recommend_by_vibe"),
            ("restaurant", "get_review")
        }

        self.stats = {
            "requests": 0,
            "successful": 0,
            "failed": 0,
            "retries": 0,
            "timeouts": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "backend_calls": 0
        }

    @property
    def tools(self):
        return self.client.tools

    def cache_key(self, server, tool, arguments):

        return json.dumps(
            [server, tool, arguments],
            sort_keys=True
        )

    def clear_cache(self):

        self.cache.clear()

    def metrics(self):

        result = self.stats.copy()

        requests = result["requests"]

        result["success_rate_percent"] = (
            round(
                result["successful"] / requests * 100,
                2
            )
            if requests else None
        )

        lookups = (
            result["cache_hits"]
            + result["cache_misses"]
        )

        result["cache_hit_rate_percent"] = (
            round(
                result["cache_hits"] / lookups * 100,
                2
            )
            if lookups else None
        )

        result["cached_entries"] = len(self.cache)

        return result

    async def execute_tool(self, server, tool, arguments):

        self.stats["requests"] += 1

        if tool not in self.tools.get(server, {}):

            self.stats["failed"] += 1

            raise ValueError("Unknown MCP tool")

        cacheable = (
            server, tool
        ) in self.cacheable

        key = self.cache_key(
            server,
            tool,
            arguments
        )

        if cacheable:

            entry = self.cache.get(key)

            if entry:

                created, value = entry

                if time.monotonic() - created < self.cache_ttl:

                    self.cache.move_to_end(key)

                    self.stats["cache_hits"] += 1
                    self.stats["successful"] += 1

                    return copy.deepcopy(value)

                del self.cache[key]

            self.stats["cache_misses"] += 1

        retries = self.max_retries if cacheable else 0

        for attempt in range(retries + 1):

            try:

                self.stats["backend_calls"] += 1

                result = await asyncio.wait_for(
                    self.client.execute_tool(
                        server,
                        tool,
                        arguments
                    ),
                    timeout=self.timeout
                )

                if result is None:

                    raise ValueError("Empty MCP response")

                if isinstance(result, dict):

                    status = str(
                        result.get("status", "")
                    ).lower()

                    if status in {"error", "failed"}:

                        raise ValueError(
                            "MCP tool returned an error"
                        )

                if cacheable and self.cache_size > 0:

                    self.cache[key] = (
                        time.monotonic(),
                        copy.deepcopy(result)
                    )

                    self.cache.move_to_end(key)

                    while len(self.cache) > self.cache_size:

                        self.cache.popitem(last=False)

                self.stats["successful"] += 1

                return result

            except (asyncio.TimeoutError, ConnectionError) as exc:

                if isinstance(exc, asyncio.TimeoutError):

                    self.stats["timeouts"] += 1

                if attempt < retries:

                    self.stats["retries"] += 1

                    delay = self.backoff * (2 ** attempt)

                    await asyncio.sleep(delay)

                    continue

                self.stats["failed"] += 1

                raise

            except Exception:

                self.stats["failed"] += 1

                raise
