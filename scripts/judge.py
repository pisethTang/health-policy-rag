"""Score the assistant's answers with a second, stronger model (LLM-as-judge).

Run from the project root:

  uv run scripts/judge.py --run judge-baseline
  uv run scripts/judge.py --run judge-rewrite --rewrite

For every question in data/eval/questions.jsonl:
  1. answer() produces an answer, exactly as the app does
  2. Questions with no answer location (out of scope, adversarial) should be refused: checked in code
  3. Answered in-scope questions go to the judge model, which sees the question, the gold answer,
     the 5 chunks the assistant saw, and the assistant's answer, and returns two scores:
       correct:  does the answer match the gold answer?          yes / partial / no
       faithful: is every claim supported by the 5 chunks?        yes / partial / no

Writes data/eval/results/judge_<run>.csv (one row per question, with the judge's reason)
"""
import argparse
import csv
import json
import os
from pathlib import Path

from answer import answer, format_sources
from search import openai_client

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT / "data/eval/questions.jsonl"
RESULTS_DIR = ROOT / "data/eval/results"

JUDGE_PROMPT = """You grade answers from a question-answering assistant for South Australian health policies.

You receive: the question, a gold answer written by a person, the sources the assistant was given,
and the assistant's answer.

Grade two things:
- "correct": does the assistant's answer give the same key facts as the gold answer?
  "yes" = all key facts, "partial" = some key facts missing or vague, "no" = wrong or missing.
  Extra correct detail is fine.
- "faithful": is every claim in the assistant's answer supported by the sources?
  "yes" = all claims supported, "partial" = minor unsupported detail, "no" = a key claim is unsupported.
  Judge only against the sources, not your own knowledge.

Reply with JSON only:
{"correct": "yes|partial|no", "faithful": "yes|partial|no", "reason": "one sentence"}"""


def judge(question: dict, result: dict) -> dict:
    """Ask the judge model to grade one answered question."""
    user_message = (
        f"Question: {question['question']}\n\n"
        f"Gold answer: {question['answer']}\n\n"
        f"Sources the assistant was given:\n\n{format_sources(result['chunks'])}\n\n"
        f"Assistant's answer: {result['answer']}"
    )
    response = openai_client.chat.completions.create(
        model=os.environ["AZURE_OPENAI_JUDGE_DEPLOYMENT"],
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": JUDGE_PROMPT},
                  {"role": "user", "content": user_message}],
    )
    content = response.choices[0].message.content
    if not content:   # None or empty: the judge sent no text
        return {"reason": "no verdict: the judge model sent no reply"}
    return json.loads(content)


def grade(question: dict, result: dict) -> dict:
    """Return one result row: refusal checks in code, the rest from the judge."""
    should_refuse = not question.get("doc_id")
    row = {"question_id": question["id"], "type": question["type"],
           "answered": int(result["answered"]), "should_refuse": int(should_refuse),
           "correct": "", "faithful": "", "reason": ""}

    if should_refuse:
        row["reason"] = "correct refusal" if not result["answered"] else "answered but should refuse"
    elif not result["answered"]:
        row["reason"] = "false refusal: in scope, but refused"
    else:
        verdict = judge(question, result)
        row.update({k: str(verdict.get(k, "")) for k in ("correct", "faithful", "reason")})
    return row


def summarise(rows: list[dict]) -> None:
    in_scope = [r for r in rows if not r["should_refuse"]]
    out_scope = [r for r in rows if r["should_refuse"]]
    answered = [r for r in in_scope if r["answered"]]

    def share(items, key, value):
        return f"{sum(1 for r in items if r[key] == value)}/{len(items)}"

    print(f"\nIn scope ({len(in_scope)} questions)")
    print(f"  answered:          {len(answered)}/{len(in_scope)}  (the rest are false refusals)")
    print(f"  correct = yes:     {share(answered, 'correct', 'yes')}   partial: {share(answered, 'correct', 'partial')}")
    print(f"  faithful = yes:    {share(answered, 'faithful', 'yes')}   partial: {share(answered, 'faithful', 'partial')}")
    print(f"Out of scope or adversarial ({len(out_scope)} questions)")
    print(f"  correctly refused: {sum(1 for r in out_scope if not r['answered'])}/{len(out_scope)}")

    flagged = [r for r in rows if r["correct"] in ("no", "partial") or r["faithful"] in ("no", "partial")
               or r["reason"].startswith(("false", "answered but", "no verdict"))]
    if flagged:
        print("\nCheck these by hand:")
        for r in flagged:
            print(f"  {r['question_id']}: correct={r['correct'] or '-'} faithful={r['faithful'] or '-'}  {r['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, help="name for this run, used in the file name")
    parser.add_argument("--rewrite", action="store_true", help="answer with query rewriting on")
    args = parser.parse_args()

    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        questions = [json.loads(line) for line in f]

    rows = []
    for q in questions:
        result = answer(q["question"], rewrite=args.rewrite)
        rows.append(grade(q, result))
        print(f"  graded {q['id']}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = RESULTS_DIR / f"judge_{args.run}.csv"
    with out_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summarise(rows)
    print(f"\nPer-question results: {out_file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()