import sys
import os
import json
import argparse
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from copy import deepcopy

# Add convsimple2 to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../convsimple2')))

from eval_utils import TaskState, compute_mrr, compute_pass_at_1, compute_recall
from context_manager import build_next_prompt

import bigcodebench.data
import bigcodebench.data.bigcodebench
import bigcodebench.generate
import bigcodebench.sanitize
import bigcodebench.evaluate
import bigcodebench.model

original_get_bigcodebench = bigcodebench.data.bigcodebench.get_bigcodebench

CURRENT_TASKS: Dict[str, TaskState] = {}
CURRENT_STRATEGY = ""

def patched_get_bigcodebench(*args, **kwargs):
    dataset = original_get_bigcodebench(*args, **kwargs)
    filtered_dataset = {}
    for task_id, task in dataset.items():
        if task_id in CURRENT_TASKS and not CURRENT_TASKS[task_id].is_solved:
            new_task = deepcopy(task)
            new_task["instruct_prompt"] = build_next_prompt(CURRENT_TASKS[task_id], CURRENT_STRATEGY)
            filtered_dataset[task_id] = new_task
    return filtered_dataset

# Patch everywhere it might have been imported
bigcodebench.data.bigcodebench.get_bigcodebench = patched_get_bigcodebench
bigcodebench.data.get_bigcodebench = patched_get_bigcodebench
if hasattr(bigcodebench.generate, 'get_bigcodebench'):
    bigcodebench.generate.get_bigcodebench = patched_get_bigcodebench
if hasattr(bigcodebench.sanitize, 'get_bigcodebench'):
    bigcodebench.sanitize.get_bigcodebench = patched_get_bigcodebench
if hasattr(bigcodebench.evaluate, 'get_bigcodebench'):
    bigcodebench.evaluate.get_bigcodebench = patched_get_bigcodebench

def compute_median(lengths: List[int]) -> float:
    if not lengths:
        return 0
    sorted_lens = sorted(lengths)
    n = len(sorted_lens)
    if n % 2 == 1:
        return sorted_lens[n // 2]
    return (sorted_lens[n // 2 - 1] + sorted_lens[n // 2]) / 2

def write_msg_stats_md(path: str, stats: Dict[str, Dict[int, List[int]]], dataset: str, model: str, strategies: List[str]):
    lines = []
    lines.append("# Message Length Statistics\n")
    lines.append(f"**Dataset**: {dataset}  \n")
    lines.append(f"**Model**: {model}  \n")
    lines.append(f"**Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  \n\n")

    for strategy in strategies:
        lines.append(f"## {strategy}\n")
        lines.append("| Turn | Samples | Mean (chars) | Median (chars) |\n")
        lines.append("|------|---------|-------------|----------------|\n")
        if strategy in stats:
            for turn in sorted(stats[strategy].keys()):
                lengths = stats[strategy][turn]
                n = len(lengths)
                if n > 0:
                    mean_val = sum(lengths) / n
                    med_val = compute_median(lengths)
                    lines.append(f"| {turn} | {n} | {mean_val:.1f} | {med_val:.0f} |\n")
        lines.append("\n")

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)

def run_turn(turn: int, strategy: str, args, output_dir: str) -> Tuple[str, Optional[List[int]]]:
    if turn == 0:
        prefix = "common_turn0"
    else:
        prefix = f"{strategy}_turn{turn}"
        
    generated_file = os.path.join(output_dir, f"{prefix}.jsonl")
    sanitized_file = os.path.join(output_dir, f"{prefix}-sanitized-calibrated.jsonl")
    eval_results_file = os.path.join(output_dir, f"{prefix}-sanitized-calibrated_eval_results.json")
    
    # If sanitized file is newer than eval results, discard stale eval results
    if os.path.exists(eval_results_file) and os.path.exists(sanitized_file):
        if os.path.getmtime(sanitized_file) > os.path.getmtime(eval_results_file):
            print(f"[Turn {turn}] Sanitized file updated, removing stale eval results...")
            os.remove(eval_results_file)
    
    msg_lengths = None

    if not os.path.exists(eval_results_file):
        if not os.path.exists(generated_file):
            print(f"[Turn {turn}] Generating code...")
            sys.argv = [
                "bigcodebench.generate",
                "--model", args.model,
                "--bs", "1",
                "--temperature", "0",
                "--n_samples", "1",
                "--subset", "instruct",
                "--backend", args.backend,
                "--api_key", args.api_key or "none",
                "--base_url", args.base_url,
                "--save_path", generated_file
            ]
            bigcodebench.generate.main()
            msg_lengths = bigcodebench.model.get_and_reset_message_lengths()
        
        if not os.path.exists(sanitized_file) or \
           os.path.getmtime(generated_file) > os.path.getmtime(sanitized_file):
            print(f"[Turn {turn}] Sanitizing code...")
            sys.argv = [
                "bigcodebench.sanitize",
                "--samples", generated_file,
                "--calibrate",
            ]
            bigcodebench.sanitize.main()
        
        print(f"[Turn {turn}] Evaluating code...")
        sys.argv = [
            "bigcodebench.evaluate",
            "--subset", "instruct",
            "--samples", sanitized_file,
            "--no-gt",
            "--decision", "n",
        ]
        bigcodebench.evaluate.main()
        
    return eval_results_file, msg_lengths

def main():
    global original_get_bigcodebench
    parser = argparse.ArgumentParser(description="Multi-turn code generation evaluation")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of tasks for testing")
    parser.add_argument("--max_turns", type=int, default=10, help="Maximum number of turns")
    parser.add_argument("--backend", type=str, default="openai", choices=["openai", "ollama"], help="LLM backend (openai or ollama)")
    parser.add_argument("--api_key", type=str, default="sk-zCyscjiVCAU4Xgjnhl7dcECyGQk6Q057FWwKXMlvKkOBvSw6", help="OpenAI API key (not needed for ollama)")
    parser.add_argument("--base_url", type=str, default="https://api.ikuncode.cc/v1", help="API base URL (for ollama, e.g. http://localhost:11434)")
    parser.add_argument("--model", type=str, default="gpt-5.5", help="Model name")
    parser.add_argument("--output_dir", type=str, default="output", help="Output directory")
    parser.add_argument("--dataset", type=str, default="bigcodebench", choices=["bigcodebench", "cs1"], help="Dataset to use")
    args = parser.parse_args()
    
    os.makedirs(args.output_dir, exist_ok=True)
    
    if args.dataset == "cs1":
        from cs1_dataset import load_cs1_dataset, get_cs1_hash
        q_dir = r"..\questionCS1"
        t_dir = r"..\testcasesCS1"
        _cs1_cache = load_cs1_dataset(q_dir, t_dir)
        def patched_base_get_bigcodebench(*a, **kw): return _cs1_cache
        def patched_get_bigcodebench_hash(*a, **kw): return get_cs1_hash()
        
        bigcodebench.data.bigcodebench.get_bigcodebench = patched_base_get_bigcodebench
        bigcodebench.data.bigcodebench.get_bigcodebench_hash = patched_get_bigcodebench_hash
        bigcodebench.data.get_bigcodebench = patched_base_get_bigcodebench
        bigcodebench.data.get_bigcodebench_hash = patched_get_bigcodebench_hash
        
        original_get_bigcodebench = patched_base_get_bigcodebench

    # Load dataset to initialize tasks
    # Temporarily unpatch to get the full dataset
    full_dataset = original_get_bigcodebench()
    task_ids = list(full_dataset.keys())
    
    if args.limit:
        task_ids = task_ids[:args.limit]
        print(f"Limiting to {args.limit} tasks.")
        
    strategies = [
        'baseline', 
        'code_only', 
        'dynamic_pruning', 
        'baseline_with_hint', 
        'two_turn_window',
        'structured_diagnosis',
        'adaptive_subgoal',
        'forced_cot',
        'smart_adaptive_diagnoser',
        'j_pro'
    ]
    results = {}
    
    result_md_path = os.path.join(args.output_dir, f"result_{args.dataset}_{args.model.replace('/', '--')}.md")
    msg_stats: Dict[str, Dict[int, List[int]]] = {}
    
    for strategy in strategies:
        print(f"\n{'='*60}\nRunning strategy: {strategy}\n{'='*60}")
        global CURRENT_STRATEGY
        CURRENT_STRATEGY = strategy
        
        global CURRENT_TASKS
        CURRENT_TASKS = {tid: TaskState(tid, full_dataset[tid]) for tid in task_ids}
        
        msg_stats[strategy] = {}
        
        for turn in range(args.max_turns):
            unsolved_count = sum(1 for t in CURRENT_TASKS.values() if not t.is_solved)
            if unsolved_count == 0:
                print(f"All tasks solved at turn {turn}!")
                break
                
            print(f"\n--- Turn {turn} ({unsolved_count} tasks remaining) ---")
            
            eval_results_file, turn_lengths = run_turn(turn, strategy, args, args.output_dir)
            if turn_lengths is not None:
                msg_stats[strategy][turn] = turn_lengths
                write_msg_stats_md(result_md_path, msg_stats, args.dataset, args.model, strategies)
            
            # Parse eval results
            with open(eval_results_file, "r", encoding="utf-8") as f:
                eval_data = json.load(f)
                
            # Parse sanitized code
            sanitized_file = eval_results_file.replace("_eval_results.json", ".jsonl")
            code_by_task = {}
            if os.path.exists(sanitized_file):
                with open(sanitized_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if not line.strip(): continue
                        entry = json.loads(line)
                        code_by_task[entry["task_id"]] = entry["solution"]
                    
            # Update task states
            for task_id, res_list in eval_data.get("eval", {}).items():
                if task_id not in CURRENT_TASKS or CURRENT_TASKS[task_id].is_solved:
                    continue
                    
                task_state = CURRENT_TASKS[task_id]
                res = res_list[0]
                status = res["status"]
                
                # Extract error
                error_text = ""
                if status != "pass":
                    details = res.get("details", {})
                    if details:
                        error_text = "\n".join(str(v) for v in details.values())
                    else:
                        error_text = "Unknown error or timeout"
                    
                code = code_by_task.get(task_id, res.get("solution", ""))
                
                if status == "pass":
                    task_state.is_solved = True
                    task_state.solved_turn = turn
                else:
                    task_state.history_codes.append(code)
                    task_state.history_errors.append(error_text)
                    task_state.turn_count += 1
                    
        # Collect results
        results[strategy] = {
            "mrr": compute_mrr(list(CURRENT_TASKS.values())),
            "pass@1": compute_pass_at_1(list(CURRENT_TASKS.values())),
            "recall": compute_recall(list(CURRENT_TASKS.values()))
        }
        
    # Print Markdown table
    print("\n\n# Evaluation Results\n")
    print("| Strategy | Pass@1 | Recall | MRR |")
    print("|---|---|---|---|")
    for strategy in strategies:
        res = results[strategy]
        print(f"| {strategy} | {res['pass@1']:.2%} | {res['recall']:.2%} | {res['mrr']:.4f} |")

if __name__ == "__main__":
    main()
