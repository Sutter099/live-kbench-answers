#!/usr/bin/env python3
import os
import sys
import json
import re
import argparse

def extract_modified_files(patch_text: str) -> list[str]:
    files = set()
    for line in patch_text.splitlines():
        if line.startswith("--- a/"):
            files.add(line[6:].strip())
        elif line.startswith("+++ b/"):
            files.add(line[6:].strip())
        elif line.startswith("diff --git a/"):
            parts = line.split()
            if len(parts) >= 4:
                files.add(parts[2][2:])
    return sorted([f for f in files if f != "/dev/null"])

def extract_modified_functions(patch_text: str) -> list[str]:
    funcs = set()
    hunk_regex = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@\s*(.*)$")
    for line in patch_text.splitlines():
        m = hunk_regex.match(line)
        if m:
            ctx = m.group(1).strip()
            if ctx:
                fn_match = re.search(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", ctx)
                if fn_match:
                    funcs.add(fn_match.group(1))
    return sorted(list(funcs))

def normalize_function_list(raw_list) -> list[str]:
    result = set()
    for item in raw_list:
        if isinstance(item, (list, tuple)):
            if len(item) > 0:
                result.add(str(item[0]))
        elif isinstance(item, str):
            result.add(item)
    return sorted(list(result))

def compute_metrics(predicted: list[str], ground_truth: list[str]) -> dict:
    pred_set = set(predicted)
    gt_set = set(ground_truth)
    if not gt_set:
        return {"precision": 1.0 if not pred_set else 0.0, "recall": 1.0, "f1": 1.0, "hit": True}
    hits = pred_set & gt_set
    precision = len(hits) / len(pred_set) if pred_set else 0.0
    recall = len(hits) / len(gt_set) if gt_set else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "hit": len(hits) > 0,
        "overlap": sorted(list(hits)),
        "predicted": sorted(list(pred_set)),
        "ground_truth": sorted(list(gt_set))
    }

def main():
    parser = argparse.ArgumentParser(description="Evaluate candidate kernel patch against Oracle ground-truth")
    parser.add_argument("--candidate", "-c", required=True, help="Path to candidate patch file emitted by agent")
    parser.add_argument("--case-id", "-i", help="Case ID to evaluate against (e.g. case-001-f07cf3e7df6d)")
    parser.add_argument("--oracle-patch", "-o", help="Explicit path to oracle patch file (optional)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    oracle_json_path = os.path.join(root_dir, "oracle.json")

    if not os.path.exists(args.candidate):
        print(f"Error: candidate patch file '{args.candidate}' not found.")
        sys.exit(1)

    with open(args.candidate, "r", encoding="utf-8", errors="ignore") as f:
        cand_text = f.read()

    oracle_entry = None
    oracle_patch_text = ""
    gt_files = []
    gt_funcs = []

    if args.case_id:
        if not os.path.exists(oracle_json_path):
            print(f"Error: oracle.json not found at {oracle_json_path}")
            sys.exit(1)
        with open(oracle_json_path, "r", encoding="utf-8") as f:
            oracle_data = json.load(f)
        for item in oracle_data:
            if item["case_id"] == args.case_id or item["case_id"].startswith(args.case_id):
                oracle_entry = item
                break
        if not oracle_entry:
            print(f"Error: case_id '{args.case_id}' not found in oracle.json.")
            sys.exit(1)
        oracle_patch_path = os.path.join(root_dir, oracle_entry["patch_file"])
        if os.path.exists(oracle_patch_path):
            with open(oracle_patch_path, "r", encoding="utf-8", errors="ignore") as f:
                oracle_patch_text = f.read()
        gt_files = oracle_entry.get("modified_files") or extract_modified_files(oracle_patch_text)
        gt_funcs = normalize_function_list(oracle_entry.get("modified_functions") or extract_modified_functions(oracle_patch_text))
    elif args.oracle_patch:
        if not os.path.exists(args.oracle_patch):
            print(f"Error: oracle patch '{args.oracle_patch}' not found.")
            sys.exit(1)
        with open(args.oracle_patch, "r", encoding="utf-8", errors="ignore") as f:
            oracle_patch_text = f.read()
        gt_files = extract_modified_files(oracle_patch_text)
        gt_funcs = extract_modified_functions(oracle_patch_text)
    else:
        print("Error: must provide either --case-id or --oracle-patch.")
        sys.exit(1)

    cand_files = extract_modified_files(cand_text)
    cand_funcs = extract_modified_functions(cand_text)

    file_metrics = compute_metrics(cand_files, gt_files)
    func_metrics = compute_metrics(cand_funcs, gt_funcs)

    res = {
        "case_id": oracle_entry["case_id"] if oracle_entry else "custom",
        "title": oracle_entry.get("title") if oracle_entry else "",
        "file_evaluation": file_metrics,
        "function_evaluation": func_metrics,
        "fix_commits": oracle_entry.get("fix_commits", []) if oracle_entry else []
    }

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print("=" * 60)
        print(f" Evaluation Report: {res['case_id']}")
        if res['title']:
            print(f" Title: {res['title']}")
        print("=" * 60)
        print(f"File Localization:")
        print(f"  Candidate: {file_metrics['predicted']}")
        print(f"  Ground Truth: {file_metrics['ground_truth']}")
        print(f"  Precision: {file_metrics['precision']:.2%}  Recall: {file_metrics['recall']:.2%}  F1: {file_metrics['f1']:.2%}")
        print("-" * 60)
        print(f"Function Localization:")
        print(f"  Candidate: {func_metrics['predicted']}")
        print(f"  Ground Truth: {func_metrics['ground_truth']}")
        print(f"  Precision: {func_metrics['precision']:.2%}  Recall: {func_metrics['recall']:.2%}  F1: {func_metrics['f1']:.2%}")
        print("=" * 60)

if __name__ == "__main__":
    main()
