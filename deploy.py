import json,os
from genlayer_py import create_client,create_account
from genlayer_py.chains import studionet
from genlayer_py.types import TransactionStatus
key=open(os.path.expanduser("~/.config/genlayer/key1.txt")).read().strip()
client=create_client(chain=studionet,account=create_account(account_private_key=key))
code=open("contracts/cross_chain_court.py").read()
print("deploying...")
tx=client.deploy_contract(code=code,args=[])
print("tx",tx)
receipt=client.wait_for_transaction_receipt(tx,status=TransactionStatus.ACCEPTED,retries=60,interval=5000)
print(json.dumps(receipt,indent=2,default=str)[:4000])
addr=receipt.get("data",{}).get("contract_address") or receipt.get("contract_address") or receipt.get("to")
print("CONTRACT",addr)
json.dump({"contract":addr,"deploy_tx":tx},open("deployment.json","w"),indent=2)
