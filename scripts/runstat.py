import json,sys
d=json.load(sys.stdin)
runs=d.get("workflow_runs") or d.get("data") or []
r=runs[0] if runs else {}
print(r.get("status","none"), "|", r.get("conclusion") or "-", "|", "run", r.get("run_number","?"), "|", r.get("html_url",""))
