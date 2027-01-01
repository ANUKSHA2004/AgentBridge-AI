import sqlite3

from pathlib import Path
from contextlib import closing


ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "database" / "agentbridge.db"


class GroundingEvaluator:

    def __init__(self, db_path=DB_PATH):

        self.db_path = Path(db_path)

        if not self.db_path.is_file():
            raise FileNotFoundError("Database unavailable")

    def query(self, sql, params=()):

        uri = self.db_path.as_uri() + "?mode=ro"

        with closing(
            sqlite3.connect(uri, uri=True)
        ) as conn:

            conn.row_factory = sqlite3.Row

            conn.execute("PRAGMA query_only = ON")

            return [
                dict(row)
                for row in conn.execute(sql, params)
            ]

    def get_evidence(self):

        summary = self.query("""
            SELECT
                SUM(quantity * unit_price) AS revenue,
                COUNT(*) AS transactions,
                COUNT(DISTINCT customer_id) AS customers,
                SUM(quantity) AS units
            FROM sales
        """)[0]

        products = self.query("""
            SELECT
                p.product_name,
                SUM(s.quantity * s.unit_price) AS revenue
            FROM sales s
            JOIN products p
              ON s.product_id = p.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY revenue DESC, p.product_id
        """)

        regions = self.query("""
            SELECT
                c.region,
                SUM(s.quantity * s.unit_price) AS revenue
            FROM sales s
            JOIN customers c
              ON s.customer_id = c.customer_id
            GROUP BY c.region
            ORDER BY revenue DESC, c.region
        """)

        months = self.query("""
            SELECT
                strftime('%Y-%m', sale_date) AS month,
                SUM(quantity * unit_price) AS revenue
            FROM sales
            GROUP BY month
            ORDER BY month
        """)

        if not products or not regions or not months:
            raise ValueError("Insufficient database evidence")

        peak_month = max(
            months,
            key=lambda row: row["revenue"]
        )

        lowest_region = min(
            regions,
            key=lambda row: row["revenue"]
        )

        evidence = {
            "total_revenue_inr": summary["revenue"],
            "total_transactions": summary["transactions"],
            "active_customers": summary["customers"],
            "total_units": summary["units"],

            "highest_revenue_product":
                products[0]["product_name"],

            "highest_product_revenue_inr":
                products[0]["revenue"],

            "highest_revenue_region":
                regions[0]["region"],

            "lowest_revenue_region":
                lowest_region["region"],

            "regional_revenue_gap_inr":
                regions[0]["revenue"]
                - lowest_region["revenue"],

            "peak_revenue_month":
                peak_month["month"],

            "peak_month_revenue_inr":
                peak_month["revenue"]
        }

        if summary["revenue"]:

            evidence["leading_product_share_percent"] = round(
                products[0]["revenue"]
                / summary["revenue"] * 100,
                2
            )

        if months[0]["revenue"]:

            evidence["first_to_last_month_change_percent"] = round(
                (
                    months[-1]["revenue"]
                    - months[0]["revenue"]
                ) / months[0]["revenue"] * 100,
                2
            )

        return evidence

    def verify_claim(self, key, value, evidence):

        if key not in evidence:

            return {
                "metric": key,
                "claimed": value,
                "expected": None,
                "status": "UNSUPPORTED",
                "verified": False
            }

        expected = evidence[key]

        if isinstance(expected, str):

            correct = (
                isinstance(value, str)
                and value.strip().casefold()
                == expected.strip().casefold()
            )

        elif key.endswith("_percent"):

            correct = (
                type(value) in (int, float)
                and abs(expected - value) < 0.005
            )

        else:

            correct = (
                type(value) in (int, float)
                and expected == value
            )

        return {
            "metric": key,
            "claimed": value,
            "expected": expected,
            "status": "VERIFIED" if correct else "REJECTED",
            "verified": correct
        }

    def evaluate(self, claims):

        evidence = self.get_evidence()

        results = [
            self.verify_claim(key, value, evidence)
            for key, value in claims.items()
        ]

        total = len(results)

        verified = sum(
            row["verified"]
            for row in results
        )

        rejected = sum(
            row["status"] == "REJECTED"
            for row in results
        )

        unsupported = sum(
            row["status"] == "UNSUPPORTED"
            for row in results
        )

        return {
            "total_claims": total,
            "verified_claims": verified,
            "rejected_claims": rejected,
            "unsupported_claims": unsupported,
            "structured_claim_accuracy": (
                round(verified / total * 100, 2)
                if total else None
            ),
            "results": results
        }

    def verified_response(self, evaluation):

        lines = ["Verified Business Insights", ""]

        for item in evaluation["results"]:

            if not item["verified"]:
                continue

            key = item["metric"]

            label = key.replace("_", " ").title()

            value = item["expected"]

            if key.endswith("_inr"):
                value = f"INR {value:,.0f}"

            elif key.endswith("_percent"):
                value = f"{value:.2f}%"

            elif isinstance(value, int):
                value = f"{value:,}"

            lines.append(f"- {label}: {value}")

        if not evaluation["verified_claims"]:
            return "No verified business claims available."

        return "\n".join(lines)
