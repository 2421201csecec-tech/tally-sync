"""Ask from the terminal:  python -m scripts.ask_cli +91XXXXXXXXXX "total payments in March 2017" """
import sys
from app import pipeline

if len(sys.argv) < 3:
    raise SystemExit('usage: python -m scripts.ask_cli +91XXXXXXXXXX "your question"')
r = pipeline.ask(sys.argv[1], " ".join(sys.argv[2:]), debug=True)
print("status:", r["status"])
print("sql   :", r.get("sql"))
print("rows  :", str(r.get("rows"))[:600])
print("\nreply :\n" + r["answer"])
