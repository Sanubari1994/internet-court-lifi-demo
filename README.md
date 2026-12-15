# Internet Court × LI.FI — Cross-Chain Escrow Judge

**GenLayer Mission 101 — Internet Court: Partner Demo Lab**

A buyer agent routes payment cross-chain with [LI.FI](https://li.fi). The seller
delivers off-chain. If the delivery does not match the brief, either side files a
dispute in the `CrossChainCourt` intelligent contract on GenLayer Studio with the
real LI.FI route id, both chains, the exact amount in wei, the brief, and the
delivery. The court judges the delivery against the brief under validator
consensus and returns a verdict plus `split_buyer_pct`; `get_settlement()`
converts that percentage into exact wei amounts — the final cross-chain
settlement instruction.

**LI.FI moves the money across chains; GenLayer decides how it is split.
Neither side can settle unilaterally.**

## Verified end-to-end (2026-12-15)

| Piece | Evidence |
|---|---|
| LI.FI live quote | route `01a27779-c9a2-790f-b5fb-7fa421a9650c:0`, tool Arbitrum Bridge, 0.01 ETH Ethereum → Arbitrum, toAmount `9975000000000000` wei |
| Contract | `0x5dDc3Cf8238d7a74fAcf5B40d2F4673B22952d84` on Studio testnet (chain 61999), deploy tx `0x7502e4acf50b10b70e04ca03919f94d149ed26c04cd52f14fef87d4db7041a6d` |
| Explorer | https://explorer-studio.genlayer.com/address/0x5dDc3Cf8238d7a74fAcf5B40d2F4673B22952d84 |
| Dispute | `lifi-1797300800` — brief: 300-word staking brief, 3 cited sources, APR table, risk section. Delivery: 41 words, no sources, no table |
| Verdict | `buyer_wins`, split_buyer_pct 100 — "The delivery is 41 words instead of 300 and lacks all required elements: cited sources, an APR table, and a risk section." |
| Settlement | buyer `10000000000000000` wei, seller `0` wei, total preserved exactly |
| Tests | `tests/test_split.py` — 4/4 PASS, including percent-vs-amount and total-preservation for every pct 0–100 |

Full machine-readable result: [`demo_result.json`](demo_result.json).

## Architecture

```
Buyer agent ── LI.FI quote/route (Ethereum -> Arbitrum, 0.01 ETH)
     │              route id + exact amount
     ▼
Seller delivers off-chain
     │
     ▼  dispute (brief + delivery + route id)
CrossChainCourt (GenLayer Studio) ── nondet judge + validator
     │
     ▼  verdict + split_buyer_pct
get_settlement() ── exact wei amounts ──> LI.FI settlement instruction
```

## Consensus

The judge runs as a nondeterministic call with a custom validator. The validator
independently re-runs the judgment and accepts only when the verdict label
matches **and** `split_buyer_pct` agrees within 10 points — the whole money
decision, not just the label.

## Run it yourself

```bash
pip install genlayer-py
# deploy (Studio testnet, no real funds)
python deploy.py
# end-to-end: live LI.FI quote -> dispute -> verdict -> settlement
python demo/run_demo.py
# tests
python tests/test_split.py
```

The LI.FI step is a live quote only — no real funds move in the demo. The court
runs on GenLayer Studio testnet.

## Demo video

`video/demo-40s.mp4` (40s, shows Internet Court, GenLayer and LI.FI).
