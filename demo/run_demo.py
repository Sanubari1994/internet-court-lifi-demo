"""End-to-end LI.FI + Internet Court demo.

1. Get a live LI.FI quote for a cross-chain payment (Ethereum -> Arbitrum).
2. File a dispute in CrossChainCourt with the LI.FI route evidence.
3. Judge it under validator consensus.
4. Read the exact wei settlement instruction.

No real funds move: the LI.FI step is a live quote, the court runs on
GenLayer Studio testnet.
"""

import json
import os
import time
import urllib.request

from genlayer_py import create_client, create_account
from genlayer_py.chains import studionet
from genlayer_py.types import TransactionStatus

LIFI_QUOTE = (
    "https://li.quest/v1/quote"
    "?fromChain=ETH&toChain=ARB"
    "&fromToken=ETH&toToken=ETH"
    "&fromAmount=10000000000000000"  # 0.01 ETH in wei
    "&fromAddress=0x843271f08C24308FC45A6A72CB4f9326249911ff"
)

BUYER = "0x843271f08C24308FC45A6A72CB4f9326249911ff"   # Wallet 1 (deal buyer)
SELLER = "0x0E6b1b2d8C3E4F5a6B7c8D9e0F1a2B3c4D5e6F70"

BRIEF = (
    "Write a 300-word brief on Ethereum staking: 3 cited sources, "
    "an APR comparison table, and a risk section."
)
DELIVERY = (
    "Staking is good. You lock ETH and earn rewards. Many people do it. "
    "It is popular and the returns are decent. Validators secure the network. "
    "That is basically it."
)


def lifi_quote() -> dict:
    req = urllib.request.Request(LIFI_QUOTE, headers={"User-Agent": "internet-court-demo"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    deployment = json.load(open("deployment.json")) if os.path.exists("deployment.json") else {}
    contract = os.environ.get("CONTRACT_ADDRESS", deployment.get("contract", ""))
    if not contract:
        raise SystemExit("Set CONTRACT_ADDRESS or run deploy.py first")

    print("== 1. LI.FI live quote (Ethereum -> Arbitrum, 0.01 ETH) ==")
    quote = lifi_quote()
    route_id = quote.get("id", "unknown")
    tool = quote.get("tool", "unknown")
    estimate = quote.get("estimate", {})
    from_amount = str(estimate.get("fromAmount", "10000000000000000"))
    to_amount = str(estimate.get("toAmount", ""))
    print(f"route id : {route_id}")
    print(f"tool     : {tool}")
    print(f"from     : {from_amount} wei (ETH)")
    print(f"to       : {to_amount} wei (ARB)")

    client = create_client(chain=studionet, account=create_account())
    dispute_id = f"lifi-{int(time.time())}"

    print(f"\n== 2. File dispute {dispute_id} ==")
    tx = client.write_contract(
        address=contract,
        function_name="file_dispute",
        args=[dispute_id, BUYER, SELLER, route_id, "ETH", "ARB", from_amount, BRIEF, DELIVERY],
    )
    client.wait_for_transaction_receipt(tx, status=TransactionStatus.ACCEPTED)
    print("filed")

    print("\n== 3. Judge under validator consensus ==")
    tx = client.write_contract(
        address=contract, function_name="judge_dispute", args=[dispute_id]
    )
    client.wait_for_transaction_receipt(tx, status=TransactionStatus.ACCEPTED)

    record = json.loads(
        client.read_contract(address=contract, function_name="get_dispute", args=[dispute_id])
    )
    settlement = json.loads(
        client.read_contract(address=contract, function_name="get_settlement", args=[dispute_id])
    )
    print(json.dumps(record, indent=2))
    print("\n== 4. Settlement instruction (exact wei) ==")
    print(json.dumps(settlement, indent=2))

    result = {
        "lifi": {"route_id": route_id, "tool": tool, "from_amount_wei": from_amount, "to_amount_wei": to_amount},
        "contract": contract,
        "dispute": record,
        "settlement": settlement,
    }
    with open("demo_result.json", "w") as fh:
        json.dump(result, fh, indent=2)
    print("\nSaved demo_result.json")


if __name__ == "__main__":
    main()
