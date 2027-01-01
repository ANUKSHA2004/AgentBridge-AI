import json
import time

from pathlib import Path
from datetime import datetime, timezone

from evaluation.grounding import GroundingEvaluator


ROOT = Path(__file__).resolve().parent


def heading(title):

    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)


def main():

    start = time.perf_counter()

    heading("AGENTBRIDGE AI - GROUNDED RESPONSE EVALUATION")

    evaluator = GroundingEvaluator()

    source = ROOT / "reports" / "multi_tool_reasoning.json"

    if not source.is_file():
        raise FileNotFoundError(
            "Phase 5.4 execution report missing"
        )

    previous = json.loads(
        source.read_text(encoding="utf-8")
    )

    claims = previous["execution"]["insights"]

    if not claims:
        raise ValueError("No structured insights found")

    heading("STEP 1 - INDEPENDENT DATABASE EVIDENCE")

    evidence = evaluator.get_evidence()

    for key, value in evidence.items():

        print(f"{key:40} : {value}")

    heading("STEP 2 - STRUCTURED CLAIM VERIFICATION")

    evaluation = evaluator.evaluate(claims)

    for item in evaluation["results"]:

        print(
            f"{item['metric']:40} : "
            f"{item['status']}"
        )

    heading("STEP 3 - INCORRECT CLAIM DETECTION")

    incorrect_claims = {
        "total_revenue_inr":
            evidence["total_revenue_inr"] + 1000000,

        "total_transactions":
            evidence["total_transactions"] + 500,

        "active_customers":
            evidence["active_customers"] + 50,

        "highest_revenue_product":
            "Nonexistent Product",

        "highest_revenue_region":
            "Unknown Region",

        "peak_revenue_month":
            "2099-12",

        "net_profit_inr":
            9000000,

        "customer_satisfaction_percent":
            99.9
    }

    negative = evaluator.evaluate(
        incorrect_claims
    )

    for item in negative["results"]:

        print(
            f"{item['metric']:40} : "
            f"{item['status']}"
        )

    heading("STEP 4 - VERIFIED RESPONSE GENERATION")

    response = evaluator.verified_response(
        evaluation
    )

    print(response)

    heading("STEP 5 - VALIDATION CHECKS")

    required = {
        "total_revenue_inr",
        "total_transactions",
        "active_customers",
        "highest_revenue_product",
        "highest_product_revenue_inr",
        "highest_revenue_region",
        "lowest_revenue_region",
        "regional_revenue_gap_inr",
        "peak_revenue_month",
        "peak_month_revenue_inr",
        "leading_product_share_percent",
        "first_to_last_month_change_percent"
    }

    checks = {
        "Database Evidence Available":
            len(evidence) > 0,

        "Required Metrics Present":
            required.issubset(claims),

        "All Structured Claims Verified":
            evaluation["verified_claims"]
            == evaluation["total_claims"],

        "Incorrect Claims Rejected":
            negative["rejected_claims"] == 6,

        "Unsupported Claims Detected":
            negative["unsupported_claims"] == 2,

        "No False Acceptance":
            negative["verified_claims"] == 0,

        "Empty Claims Handling":
            evaluator.evaluate({})[
                "structured_claim_accuracy"
            ] is None,

        "Verified Response Generated":
            evaluation["verified_claims"] > 0
            and bool(response),

        "Revenue Consistency":
            claims.get("total_revenue_inr")
            == evidence["total_revenue_inr"],

        "Customer Count Consistency":
            claims.get("active_customers")
            == evidence["active_customers"]
    }

    for name, passed in checks.items():

        print(
            f"{name:40} : "
            f"{'PASSED' if passed else 'FAILED'}"
        )

    passed = sum(checks.values())

    total = len(checks)

    elapsed = round(
        (time.perf_counter() - start) * 1000,
        3
    )

    report = {
        "project": "AgentBridge-AI",
        "phase": "5.6",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "evaluation_type":
            "Structured numerical and categorical grounding",
        "dataset": "Synthetic sales dataset",
        "positive_evaluation": evaluation,
        "negative_evaluation": negative,
        "checks": checks,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(
            passed / total * 100, 2
        ),
        "execution_time_ms": elapsed,
        "additional_llm_calls": 0,
        "verified_response": response
    }

    path = ROOT / "reports" / "grounding_evaluation.json"

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    heading("FINAL GROUNDING EVALUATION RESULTS")

    print("Total Validation Checks:", total)
    print("Passed:", passed)
    print("Failed:", total - passed)

    print(
        "Validation Pass Rate:",
        report["pass_rate"], "%"
    )

    print(
        "Structured Claims:",
        evaluation["total_claims"]
    )

    print(
        "Verified Claims:",
        evaluation["verified_claims"]
    )

    print(
        "Structured Claim Accuracy:",
        evaluation["structured_claim_accuracy"],
        "%"
    )

    print(
        "Incorrect Claims Rejected:",
        negative["rejected_claims"]
    )

    print(
        "Unsupported Claims Detected:",
        negative["unsupported_claims"]
    )

    print("Additional LLM Calls: 0")
    print("Execution Time:", elapsed, "ms")
    print("Report:", path)

    if all(checks.values()):

        print("\nPHASE 5.6 COMPLETED SUCCESSFULLY")
        print("READY FOR MULTI-AGENT ORCHESTRATION")

    else:

        print("\nGROUNDING REVIEW REQUIRED")


if __name__ == "__main__":
    main()
