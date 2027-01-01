
import asyncio
import json
import sys
import time

from pathlib import Path
from contextlib import AsyncExitStack
from datetime import datetime, timezone

from mcp import ClientSession
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client


class AgentBridgeClient:

    def __init__(self, timeout=30):

        self.timeout = timeout
        self.stack = AsyncExitStack()
        self.sessions = {}
        self.tools = {}
        self.history = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.stack.aclose()
        self.sessions.clear()

    async def connect_server(self, name, server_path):

        if name in self.sessions:
            raise ValueError(f"Server already connected: {name}")

        path = Path(server_path).resolve()

        if not path.is_file():
            raise FileNotFoundError(path)

        print(f"\nConnecting to {name}...")

        params = StdioServerParameters(
            command=sys.executable,
            args=[str(path)],
            cwd=str(path.parent)
        )

        async with AsyncExitStack() as stack:

            streams = await stack.enter_async_context(
                stdio_client(params)
            )

            session = await stack.enter_async_context(
                ClientSession(*streams)
            )

            info = await asyncio.wait_for(
                session.initialize(),
                timeout=self.timeout
            )

            available_tools = {}
            cursor = None

            while True:

                result = await asyncio.wait_for(
                    session.list_tools(cursor=cursor),
                    timeout=self.timeout
                )

                for tool in result.tools:

                    available_tools[tool.name] = {
                        "description": tool.description,
                        "schema": tool.inputSchema
                    }

                cursor = result.nextCursor

                if not cursor:
                    break

            self.stack.push_async_callback(
                stack.pop_all().aclose
            )

            self.sessions[name] = session
            self.tools[name] = available_tools

            print("Connection successful")
            print("Server:", info.serverInfo.name)
            print("Protocol:", info.protocolVersion)
            print("Tools discovered:", len(available_tools))

            return available_tools

    def discover_tools(self):

        print("\n" + "=" * 65)
        print("DYNAMIC TOOL DISCOVERY")
        print("=" * 65)

        for server, tools in self.tools.items():

            print(f"\nServer: {server}")

            for index, (name, details) in enumerate(
                tools.items(), 1
            ):

                print(f"\n{index}. {name}")

                print(
                    "Description:",
                    details["description"]
                )

                print(
                    "Parameters:",
                    list(
                        details["schema"]
                        .get("properties", {})
                        .keys()
                    )
                )

    async def discover_resources(self, server):

        session = self.sessions[server]

        result = await asyncio.wait_for(
            session.list_resources(),
            timeout=self.timeout
        )

        return [
            {
                "name": resource.name,
                "uri": str(resource.uri),
                "description": resource.description
            }
            for resource in result.resources
        ]

    async def execute_tool(
        self,
        server,
        tool_name,
        arguments
    ):

        start = time.perf_counter()

        status = "FAILED"

        try:

            if server not in self.sessions:
                raise ValueError("Server unavailable")

            if tool_name not in self.tools[server]:
                raise ValueError("Unknown MCP tool")

            session = self.sessions[server]

            result = await asyncio.wait_for(
                session.call_tool(
                    tool_name,
                    arguments=arguments
                ),
                timeout=self.timeout
            )

            content = "\n".join(
                item.text
                for item in result.content
                if item.type == "text"
            )

            if result.isError:
                raise RuntimeError(content)

            try:
                output = json.loads(content)
            except json.JSONDecodeError:
                output = content

            status = "SUCCESS"

            return output

        except asyncio.TimeoutError:

            status = "TIMEOUT"
            raise

        finally:

            elapsed = round(
                (time.perf_counter() - start) * 1000,
                3
            )

            self.history.append({
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "server": server,
                "tool": tool_name,
                "status": status,
                "latency_ms": elapsed
            })

    def performance_metrics(self):

        total = len(self.history)

        successful = sum(
            item["status"] == "SUCCESS"
            for item in self.history
        )

        latencies = sorted(
            item["latency_ms"]
            for item in self.history
        )

        return {

            "Connected Servers": len(self.sessions),

            "Available Tools": sum(
                len(tools)
                for tools in self.tools.values()
            ),

            "Total Requests": total,

            "Successful Requests": successful,

            "Failed Requests": total - successful,

            "Success Rate (%)": round(
                successful / total * 100, 2
            ) if total else None,

            "Average Latency (ms)": round(
                sum(latencies) / total, 3
            ) if total else None,

            "P95 Latency (ms)": latencies[
                (95 * total - 1) // 100
            ] if total else None,

            "Minimum Latency (ms)": min(
                latencies
            ) if total else None,

            "Maximum Latency (ms)": max(
                latencies
            ) if total else None
        }

    def export_logs(self):

        folder = Path("logs")
        folder.mkdir(exist_ok=True)

        filename = folder / (
            "execution_history_"
            + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            + ".json"
        )

        with filename.open("w", encoding="utf-8") as f:

            json.dump(
                {
                    "metrics": self.performance_metrics(),
                    "history": self.history
                },
                f,
                indent=4
            )

        print("\nExecution report saved:", filename)


