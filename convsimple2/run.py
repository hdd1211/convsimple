import argparse
import json
import os
import shutil
import sys


def _task_sort_key(line: str) -> int:
    try:
        entry = json.loads(line)
        tid = entry["task_id"]
        return int(tid.split("/")[-1])
    except (json.JSONDecodeError, KeyError, ValueError):
        return -1


def sort_jsonl_by_task_id(filepath: str):
    if not os.path.exists(filepath):
        return
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    if not lines:
        return
    lines.sort(key=_task_sort_key)
    with open(filepath, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="ConvCodeWorld initial code generation pipeline (Windows, OpenAI only)"
    )
    parser.add_argument(
        "model_name",
        type=str,
        help="Model name (e.g., gpt-4o, openai/gpt-5.4-mini)",
    )
    parser.add_argument(
        "--api_key",
        type=str,
        default="sk-yxQdvNmaxJ9vHDzFsLc3jYFV43Nmz8oppNZh7iQVdtphLxrv",
        help="OpenAI API key",
    )
    parser.add_argument(
        "--base_url",
        type=str,
        default="https://88996.cloud/v1",
        help="OpenAI API base URL",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0,
        help="Sampling temperature (default: 0 = greedy)",
    )
    parser.add_argument(
        "--n_samples",
        type=int,
        default=1,
        help="Number of samples per task (default: 1)",
    )
    parser.add_argument(
        "--subset",
        type=str,
        default="instruct",
        choices=["instruct", "complete"],
        help="BigCodeBench subset (default: instruct)",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="sanitized_calibrated_samples",
        help="Output directory for results (default: sanitized_calibrated_samples)",
    )

    parser.add_argument(
        "--dataset",
        type=str,
        default="bigcodebench",
        choices=["bigcodebench", "cs1"],
        help="Dataset to use (default: bigcodebench)",
    )

    args = parser.parse_args()
    model_name = args.model_name
    api_key = args.api_key
    base_url = args.base_url
    subset = args.subset
    temperature = args.temperature
    n_samples = args.n_samples
    output_dir = args.output_dir

    if args.dataset == "cs1":
        from cs1_dataset import load_cs1_dataset, get_cs1_hash
        q_dir = r"..\questionCS1"
        t_dir = r"..\testcasesCS1"
        _cs1_cache = load_cs1_dataset(q_dir, t_dir)
        def patched_get_bigcodebench(*a, **kw): return _cs1_cache
        def patched_get_bigcodebench_hash(*a, **kw): return get_cs1_hash()
        
        import bigcodebench.data.bigcodebench
        import bigcodebench.data
        bigcodebench.data.bigcodebench.get_bigcodebench = patched_get_bigcodebench
        bigcodebench.data.bigcodebench.get_bigcodebench_hash = patched_get_bigcodebench_hash
        bigcodebench.data.get_bigcodebench = patched_get_bigcodebench
        bigcodebench.data.get_bigcodebench_hash = patched_get_bigcodebench_hash

    backend = "openai"
    bs = 1

    if "/" in model_name:
        org, base_model = model_name.split("/", 1)
        org = org + "--"
    else:
        org = ""
        base_model = model_name

    if args.dataset == "cs1":
        file_header = f"{org}{base_model}--cs1-{subset}--{backend}-{temperature}-{n_samples}"
    else:
        file_header = f"{org}{base_model}--bigcodebench-{subset}--{backend}-{temperature}-{n_samples}"
    print(f"[INFO] FILE_HEADER = {file_header}")
    print(f"[INFO] base_url    = {base_url}")

    generated_file = f"{file_header}.jsonl"

    # Step 1: Generate code (with resume support)
    print(f"\n{'='*60}")
    print(f"[STEP] 1/3: Generating code via OpenAI API")
    print(f"{'='*60}")

    resume_file = generated_file
    if os.path.exists(resume_file):
        cleaned = []
        removed = 0
        with open(resume_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    removed += 1
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    removed += 1
                    continue
                sol = entry.get("solution", "")
                if sol == "" or sol is None:
                    removed += 1
                    continue
                cleaned.append(line)
        if removed > 0:
            with open(resume_file, "w", encoding="utf-8") as f:
                for line in cleaned:
                    f.write(line + "\n")
            print(f"[RESUME] Removed {removed} empty/invalid entries, kept {len(cleaned)} valid entries")
        else:
            print(f"[RESUME] All {len(cleaned)} existing entries are valid")

    sys.argv = [
        "bigcodebench.generate",
        "--model", model_name,
        "--bs", str(bs),
        "--temperature", str(temperature),
        "--n_samples", str(n_samples),
        "--resume",
        "--subset", subset,
        "--backend", backend,
        "--api_key", api_key,
        "--base_url", base_url,
    ]

    from bigcodebench.generate import main as generate_main
    generate_main()

    if not os.path.exists(generated_file):
        print(f"[ERROR] Generated file not found: {generated_file}")
        sys.exit(1)

    sort_jsonl_by_task_id(generated_file)
    print(f"[SORT] Sorted {generated_file} by task_id")

    print(f"[DONE] 1/3: Generated -> {generated_file}")

    # Step 2: Sanitize
    print(f"\n{'='*60}")
    print(f"[STEP] 2/3: Sanitizing and calibrating generated code")
    print(f"{'='*60}")

    sys.argv = [
        "bigcodebench.sanitize",
        "--samples", generated_file,
        "--calibrate",
    ]

    from bigcodebench.sanitize import main as sanitize_main
    sanitize_main()

    sanitized_file = generated_file.replace(".jsonl", "-sanitized-calibrated.jsonl")
    if not os.path.exists(sanitized_file):
        print(f"[ERROR] Sanitized file not found: {sanitized_file}")
        sys.exit(1)

    print(f"[DONE] 2/3: Sanitized -> {sanitized_file}")

    # Step 3: Evaluate
    print(f"\n{'='*60}")
    print(f"[STEP] 3/3: Evaluating sanitized code")
    print(f"{'='*60}")

    sys.argv = [
        "bigcodebench.evaluate",
        "--subset", subset,
        "--samples", sanitized_file,
        "--no-gt",
        "--decision", "n",
    ]

    from bigcodebench.evaluate import main as evaluate_main
    evaluate_main()

    eval_results_file = sanitized_file.replace(".jsonl", "_eval_results.json")

    print(f"[DONE] 3/3: Evaluated -> {eval_results_file}")

    # Step 4: Copy results
    dest_dir = os.path.join(output_dir, subset)
    os.makedirs(dest_dir, exist_ok=True)

    if os.path.exists(sanitized_file):
        shutil.copy2(sanitized_file, os.path.join(dest_dir, os.path.basename(sanitized_file)))
        print(f"[INFO] Copied {sanitized_file} -> {dest_dir}/")

    if os.path.exists(eval_results_file):
        shutil.copy2(eval_results_file, os.path.join(dest_dir, os.path.basename(eval_results_file)))
        print(f"[INFO] Copied {eval_results_file} -> {dest_dir}/")

    print(f"\n{'='*60}")
    print("[SUCCESS] Pipeline completed!")
    print(f"  Generated:  {generated_file}")
    print(f"  Sanitized:  {sanitized_file}")
    print(f"  Eval:       {eval_results_file}")
    print(f"  Copies in:  {dest_dir}/")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()