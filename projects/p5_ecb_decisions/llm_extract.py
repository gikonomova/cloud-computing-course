"""Project 5 — let a language model read every ECB decision and check it against official data.

Needs a model deployment in Azure (Microsoft Foundry / Azure OpenAI). Set:
  export AZURE_OPENAI_ENDPOINT=https://<your-resource>.cognitiveservices.azure.com
  export AZURE_OPENAI_KEY=<key from the portal: resource -> Keys and Endpoint>   # never commit it
  export AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
Run from the repository root:  python projects/p5_ecb_decisions/llm_extract.py
Writes projects/p5_ecb_decisions/output/llm_vs_official.csv and prints the accuracy.
Standard library only.
"""
import csv, json, os, time, urllib.request, urllib.error
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW, OUT = ROOT / "data" / "raw", Path(__file__).parent / "output"
API = "2024-10-21"

PROMPT = """You read one ECB press release on monetary policy decisions.
Answer ONLY with JSON: {"decision": "raise" | "cut" | "hold" | "other",
"deposit_facility_rate": <new rate in % as a number, or null if the text does not state it>,
"evidence": "<one sentence copied exactly from the text that supports the decision>"}
Use only the TEXT. "other" = no change of key rates is the main decision but something else is (e.g. asset purchases).

TEXT:
"""

def ask(text):
    url = f"{os.environ['AZURE_OPENAI_ENDPOINT'].rstrip('/')}/openai/deployments/{os.environ.get('AZURE_OPENAI_DEPLOYMENT', 'gpt-4.1-mini')}/chat/completions?api-version={API}"
    body = json.dumps({"messages": [{"role": "user", "content": PROMPT + text}], "temperature": 0,
                       "max_tokens": 300, "response_format": {"type": "json_object"}}).encode()
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json", "api-key": os.environ["AZURE_OPENAI_KEY"]})
            d = json.load(urllib.request.urlopen(req, timeout=120))
            return json.loads(d["choices"][0]["message"]["content"]), d["usage"]["total_tokens"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):  # rate limit of a small deployment or a busy service
                time.sleep(15 * (attempt + 1)); continue
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):  # network hiccup: retry
            time.sleep(10 * (attempt + 1)); continue
    raise RuntimeError("too many retries — check the deployment's quota and your network")

def official():
    """Deposit facility rate changes, keyed by effective date."""
    return {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in csv.DictReader(open(RAW / "p5_ecb_deposit_facility_rate.csv", encoding="utf-8")) if r["OBS_VALUE"]}

def truth(announced, dfr):
    """A change announced on day d takes effect within 10 days (e.g. 10 Sep -> 16 Sep)."""
    d = date.fromisoformat(announced)
    before = [v for k, v in sorted(dfr.items()) if date.fromisoformat(k) <= d]
    prev = before[-1] if before else None
    for k, v in sorted(dfr.items()):
        if d < date.fromisoformat(k) <= d + timedelta(days=10):
            return ("raise" if v > prev else "cut"), v
    return "hold", prev

def main():
    OUT.mkdir(exist_ok=True)
    dfr = official()
    rows, tokens = [], 0
    for r in csv.DictReader(open(RAW / "p5_ecb_decisions_text.csv", encoding="utf-8")):
        ans, t = ask(r["text"]); tokens += t
        true_dec, true_rate = truth(r["announcement_date"], dfr)
        model_dec = ans.get("decision")
        rows.append({
            "announcement_date": r["announcement_date"],
            "official_decision": true_dec, "official_dfr": true_rate,
            "model_decision": model_dec, "model_dfr": ans.get("deposit_facility_rate"),
            "decision_ok": model_dec == true_dec or (true_dec == "hold" and model_dec == "other"),
            "rate_ok": ans.get("deposit_facility_rate") is not None and abs(float(ans["deposit_facility_rate"]) - true_rate) < 1e-9,
            "evidence_in_text": bool(ans.get("evidence")) and ans["evidence"].strip() in r["text"],
            "evidence": ans.get("evidence", ""),
        })
        print(r["announcement_date"], true_dec, true_rate, "| model:", model_dec, ans.get("deposit_facility_rate"))
    with open(OUT / "llm_vs_official.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    n = len(rows)
    pct = lambda k: 100 * sum(x[k] for x in rows) / n
    print(f"\n{n} press releases, {tokens:,} tokens")
    print(f"decision correct: {pct('decision_ok'):.0f}% | deposit rate correct: {pct('rate_ok'):.0f}% | evidence copied exactly: {pct('evidence_in_text'):.0f}%")

if __name__ == "__main__":
    main()
