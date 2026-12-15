# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""CrossChainCourt — Internet Court for LI.FI cross-chain agent payments.

A buyer agent routes payment cross-chain with LI.FI (route id, source chain,
destination chain, exact amount in wei). The seller delivers off-chain. If the
delivery does not match the brief, either side files a dispute here with the
LI.FI route evidence, the brief, and the delivery. The court judges the
delivery against the brief under validator consensus and returns a verdict
plus ``split_buyer_pct``; ``get_settlement`` converts that percentage into
exact wei amounts — the final cross-chain settlement instruction.

LI.FI moves the money across chains; GenLayer decides how it is split.
Neither side can settle unilaterally.
"""

import json

from genlayer import *


VERDICTS = ("buyer_wins", "seller_wins", "split")


def clamp_pct(value: int) -> int:
    if value < 0:
        return 0
    if value > 100:
        return 100
    return value


def split_amounts(total_wei: int, split_buyer_pct: int) -> tuple:
    """Convert a buyer percentage into exact wei amounts.

    The seller receives the remainder so buyer + seller always equals the
    total exactly — no wei is created or lost to rounding.
    """
    pct = clamp_pct(int(split_buyer_pct))
    buyer_wei = (int(total_wei) * pct) // 100
    seller_wei = int(total_wei) - buyer_wei
    return buyer_wei, seller_wei


def normalize_verdict(data: dict) -> dict:
    verdict = str(data.get("verdict", "split")).strip().lower()
    if verdict not in VERDICTS:
        verdict = "split"
    try:
        pct = clamp_pct(int(data.get("split_buyer_pct", 50)))
    except (TypeError, ValueError):
        pct = 50
    if verdict == "buyer_wins":
        pct = 100
    elif verdict == "seller_wins":
        pct = 0
    return {
        "verdict": verdict,
        "split_buyer_pct": pct,
        "reasoning": str(data.get("reasoning", ""))[:1000],
    }


class CrossChainCourt(gl.Contract):
    disputes: TreeMap[str, str]

    def __init__(self):
        self.disputes = TreeMap()

    @gl.public.write
    def file_dispute(
        self,
        dispute_id: str,
        lifi_route_id: str,
        from_chain: str,
        to_chain: str,
        amount_wei: str,
        brief: str,
        delivery: str,
    ) -> None:
        if dispute_id in self.disputes:
            raise gl.UserError("dispute already filed")
        record = {
            "dispute_id": dispute_id,
            "lifi_route_id": lifi_route_id,
            "from_chain": from_chain,
            "to_chain": to_chain,
            "amount_wei": amount_wei,
            "brief": brief,
            "delivery": delivery,
            "status": "filed",
            "verdict": "",
            "split_buyer_pct": -1,
            "reasoning": "",
        }
        self.disputes[dispute_id] = json.dumps(record)

    @gl.public.write
    def resolve_dispute(self, dispute_id: str) -> None:
        if dispute_id not in self.disputes:
            raise gl.UserError("unknown dispute")
        record = json.loads(self.disputes[dispute_id])
        if record["status"] == "resolved":
            raise gl.UserError("dispute already resolved")

        brief = record["brief"]
        delivery = record["delivery"]

        def judge() -> dict:
            prompt = f"""You are the judge of Internet Court, an escrow court for
cross-chain agent payments routed with LI.FI.

The buyer paid for work described in the BRIEF. The seller submitted the
DELIVERY. Decide whether the delivery satisfies the brief.

BRIEF:
{brief}

DELIVERY:
{delivery}

Rules:
- "buyer_wins" if the delivery materially fails the brief (missing required
  elements, far below the requested length, off-topic, or placeholder text).
  split_buyer_pct must be 100.
- "seller_wins" if the delivery fully satisfies the brief.
  split_buyer_pct must be 0.
- "split" if the delivery partially satisfies the brief; split_buyer_pct is
  the percentage of the escrow refunded to the buyer (1-99), proportional to
  how much of the brief was not delivered.

Reply with ONLY a JSON object, no markdown fences:
{{"verdict": "buyer_wins" | "seller_wins" | "split", "split_buyer_pct": <int 0-100>, "reasoning": "<one or two sentences>"}}"""
            result = gl.nondet.exec_prompt(prompt, response_format="json")
            return normalize_verdict(result)

        def validator(leader_result) -> bool:
            if not isinstance(leader_result, gl.vm.Return):
                return False
            leader = normalize_verdict(leader_result.calldata)
            mine = judge()
            # Consensus on the whole money decision: same verdict label and
            # the refund percentage within 10 points.
            return (
                leader["verdict"] == mine["verdict"]
                and abs(leader["split_buyer_pct"] - mine["split_buyer_pct"]) <= 10
            )

        outcome = gl.vm.run_nondet_unsafe(judge, validator)
        record["status"] = "resolved"
        record["verdict"] = outcome["verdict"]
        record["split_buyer_pct"] = outcome["split_buyer_pct"]
        record["reasoning"] = outcome["reasoning"]
        self.disputes[dispute_id] = json.dumps(record)

    @gl.public.view
    def get_dispute(self, dispute_id: str) -> str:
        if dispute_id not in self.disputes:
            return "{}"
        return self.disputes[dispute_id]

    @gl.public.view
    def get_settlement(self, dispute_id: str) -> str:
        """Exact wei settlement instruction for a resolved dispute."""
        if dispute_id not in self.disputes:
            return "{}"
        record = json.loads(self.disputes[dispute_id])
        if record["status"] != "resolved":
            return json.dumps({"status": record["status"]})
        total_wei = int(record["amount_wei"])
        buyer_wei, seller_wei = split_amounts(total_wei, record["split_buyer_pct"])
        return json.dumps(
            {
                "dispute_id": dispute_id,
                "lifi_route_id": record["lifi_route_id"],
                "from_chain": record["from_chain"],
                "to_chain": record["to_chain"],
                "verdict": record["verdict"],
                "split_buyer_pct": record["split_buyer_pct"],
                "total_wei": str(total_wei),
                "buyer_refund_wei": str(buyer_wei),
                "seller_payout_wei": str(seller_wei),
            }
        )
