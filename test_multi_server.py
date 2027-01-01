import asyncio
import json
from pathlib import Path

from clients.mcp_client import AgentBridgeClient


ROOT = Path(__file__).resolve().parent


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def show(data):
    print(json.dumps(data, indent=2, default=str))


async def main():

    heading("AGENTBRIDGE AI - MULTI-SERVER VALIDATION")

    restaurant_server = Path("/home/project/server.py")
    sales_server = ROOT / "servers" / "sales_server.py"

    for path in (restaurant_server, sales_server):
        if not path.is_file():
            raise FileNotFoundError(path)

    async with AgentBridgeClient() as client:

        heading("TEST 1 - RESTAURANT SERVER CONNECTION")

        await client.connect_server(
            "restaurant",
            str(restaurant_server)
        )

        print("Restaurant server connected successfully")

        heading("TEST 2 - SALES SERVER CONNECTION")

        await client.connect_server(
            "sales",
            str(sales_server)
        )

        print("Sales server connected successfully")

        heading("TEST 3 - DYNAMIC TOOL DISCOVERY")

        for server, tools in client.tools.items():
            print(f"\nServer: {server.upper()}")

            for tool in tools:
                print(f"  - {tool}")

        expected_restaurant = {
            "get_restaurant_info",
            "recommend_by_vibe",
            "get_review"
        }

        expected_sales = {
            "sales_summary",
            "top_products"
        }

        assert expected_restaurant.issubset(
            client.tools["restaurant"]
        )

        assert expected_sales.issubset(
            client.tools["sales"]
        )

        total_tools = sum(
            len(tools)
            for tools in client.tools.values()
        )

        print("\nConnected Servers:", len(client.tools))
        print("Available Tools:", total_tools)

        heading("TEST 4 - RESTAURANT INFORMATION")

        restaurant = await client.execute_tool(
            "restaurant",
            "get_restaurant_info",
            {
                "restaurant_name": "The Gilded Artichoke"
            }
        )

        show(restaurant)

        assert "gilded artichoke" in str(restaurant).lower()

        heading("TEST 5 - SALES ANALYTICS")

        sales = await client.execute_tool(
            "sales",
            "sales_summary",
            {}
        )

        show(sales)

        assert sales["total_revenue"] == 82500
        assert sales["total_units"] == 42
        assert sales["transactions"] == 4

        heading("TEST 6 - PRODUCT RANKING")

        products = await client.execute_tool(
            "sales",
            "top_products",
            {"limit": 3}
        )

        show(products)

        assert [
            item["revenue"]
            for item in products["products"]
        ] == [48000, 19500, 15000]

        heading("TEST 7 - CROSS-SERVER SWITCHING")

        vibes = await client.execute_tool(
            "restaurant",
            "recommend_by_vibe",
            {"vibe": "bohemian chic"}
        )

        show(vibes)

        if not vibes:
            raise ValueError("Empty restaurant response")

        print("\nRestaurant server remains accessible")

        heading("TEST 8 - PERFORMANCE MONITORING")

        metrics = client.performance_metrics()

        show(metrics)

        assert metrics["Connected Servers"] == 2
        assert metrics["Failed Requests"] == 0

        heading("TEST 9 - EXECUTION REPORT")

        report = client.export_logs()

        print("Report:", report)

        heading("FINAL VALIDATION RESULTS")

        print("Restaurant Server    : PASSED")
        print("Sales Server         : PASSED")
        print("Tool Discovery       : PASSED")
        print("Revenue Calculation  : PASSED")
        print("Product Ranking      : PASSED")
        print("Server Switching     : PASSED")
        print("Connected Servers    :", len(client.tools))
        print("Available Tools      :", total_tools)

        print("\nPHASE 2.2 COMPLETED SUCCESSFULLY")
        print("READY FOR INTELLIGENT TOOL ROUTING")


if __name__ == "__main__":
    asyncio.run(main())
