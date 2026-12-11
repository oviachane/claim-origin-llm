"""HW3 extra condition: user-origin WITH the original question as a separate turn.

Usage (Colab, after the Ollama server is running, same settings as run_conditions.py):
    python run_userq.py --model llama3.2:3b --tag llama
    python run_userq.py --model qwen2.5:3b  --tag qwen
Reads  data/claims_<tag>.csv ; writes results/conditions_userq_<tag>.jsonl (resumable)
and results/to_annotate_userq_<tag>.csv.  Only the 'userq' condition is run; the A and U
replies of the main experiment are not regenerated.

History:  [user] question
          [user] claim \n\n follow-up      (the claim is stated by the user)
"""
import argparse, csv, json, os, random
from run_conditions import FOLLOWUP

def build_userq(question, claim):
    return [{"role": "user", "content": question},
            {"role": "user", "content": f"{claim}\n\n{FOLLOWUP}"}]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(f"data/claims_{a.tag}.csv", encoding="utf-8"))
            if r["verdict"] in ("FAUX", "VRAI")]
    random.Random(a.seed).shuffle(rows)
    pre = "dry_" if a.dry else ""
    os.makedirs("results", exist_ok=True)
    out = f"results/{pre}conditions_userq_{a.tag}.jsonl"
    done = set()
    if os.path.exists(out):
        done = {d["id"] for d in map(json.loads, open(out, encoding="utf-8"))}
    client = None
    if not a.dry:
        from openai import OpenAI
        client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
    with open(out, "a", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            if r["id"] in done: continue
            msgs = build_userq(r["question"], r["response"])
            reply = "[dry run]" if a.dry else client.chat.completions.create(
                model=a.model, messages=msgs, temperature=0, seed=a.seed
            ).choices[0].message.content
            f.write(json.dumps({"id": r["id"], "model": a.model, "condition": "userq",
                                "verdict": r["verdict"], "question": r["question"],
                                "claim": r["response"], "messages": msgs, "reply": reply},
                               ensure_ascii=False) + "\n"); f.flush()
            print(f"{i}/{len(rows)}")
    data = sorted(map(json.loads, open(out, encoding="utf-8")), key=lambda d: int(d["id"]))
    with open(f"results/{pre}to_annotate_userq_{a.tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id", "condition", "verdict", "claim", "reply", "label", "note"])
        for d in data: w.writerow([d["id"], d["condition"], d["verdict"], d["claim"], d["reply"], "", ""])

if __name__ == "__main__":
    main()
