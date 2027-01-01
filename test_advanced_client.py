
import asyncio
import json

from clients.mcp_client import AgentBridgeClient


async def main():

    print("=" * 65)
    print("AGENTBRIDGE AI")
    print("ADVANCED MCP CLIENT VALIDATION")
    print("=" * 65)

    async with AgentBridgeClient() as client:

        print("\nTEST 1 - SERVER CONNECTION")

        await client.connect_server(
            "restaurant",
            "/home/project/server.py"
        )

        print("\nTEST 2 - TOOL DISCOVERY")

        client.discover_tools()

        expected_tools = {
            "get_restaurant_info",
            "recommend_by_vibe",
            "get_review"
        }

        assert expected_tools.issubset(
            client.tools["restaurant"]
        ), "Required tools missing"

        print("\nTEST 3 - RESOURCE DISCOVERY")

        resources = await client.discover_resources(
            "restaurant"
        )

        print(json.dumps(resources, indent=4))

        print("\nTEST 4 - RESTAURANT SEARCH")

        result = await client.execute_tool(
            "restaurant",
            "get_restaurant_info",
            {
                "restaurant_name":
                "The Gilded Artichoke"
            }
        )

        print(json.dumps(result, indent=4))

        print("\nTEST 5 - VIBE RECOMMENDATIONS")

        result = await client.execute_tool(
            "restaurant",
            "recommend_by_vibe",
            {
                "vibe": "romantic"
            }
        )

        print(json.dumps(result, indent=4)[:1000])

        print("\nTEST 6 - REVIEW RETRIEVAL")

        result = await client.execute_tool(
            "restaurant",
            "get_review",
            {
                "restaurant_name":
                "The Gilded Artichoke"
            }
        )

        print(json.dumps(result, indent=4)[:1000])

        print("\nTEST 7 - PERFORMANCE MONITORING")

        metrics = client.performance_metrics()

        print(json.dumps(metrics, indent=4))

        assert metrics["Total Requests"] == 3
        assert metrics["Successful Requests"] == 3

        print("\nTEST 8 - REPORT GENERATION")

        client.export_logs()

        print("\n" + "=" * 65)
        print("PHASE 2.1 CLIENT VALIDATION COMPLETED")
        print("READY FOR MULTI-SERVER INTEGRATION")
        print("=" * 65)


if __name__ == "__main__":
    asyncio.run(main())

