import re
import ast
from eval_utils import TaskState

def format_as_comment(text: str) -> str:
    if not text:
        return "# (Empty)"
    return "\n".join(f"# {line}" for line in text.split("\n"))

SIMILARITY_HINT = (
    "If the error messages across attempts are highly similar, "
    "consider changing your implementation approach."
)

def parse_traceback(error_text: str):
    error_type = "Unknown"
    faulty_line = "Unknown"
    lines = error_text.strip().split('\n')
    
    if lines:
        last_line = lines[-1]
        match = re.match(r'^([a-zA-Z0-9_]+Error)', last_line)
        if match:
            error_type = match.group(1)
        elif "AssertionError" in error_text:
            error_type = "AssertionError"
            
    for i in range(len(lines)-1, -1, -1):
        if lines[i].strip().startswith('File "') and 'line' in lines[i]:
            if i + 1 < len(lines):
                faulty_line = lines[i+1].strip()
                break
                
    return error_type, faulty_line

def get_localized_suggestion(error_type: str) -> str:
    if error_type == "IndexError":
        return "检查列表长度，访问索引应为 len(list)-1，或者检查循环边界条件。"
    elif error_type == "NameError":
        return "检查变量是否在函数作用域内定义，或是否存在拼写错误。"
    elif error_type == "AssertionError":
        return "预期值与实际值不符，检查核心逻辑分支（if-else）中的计算。"
    elif error_type == "TypeError":
        return "检查变量的数据类型是否匹配，例如字符串与整数的拼接，或函数参数类型。"
    elif error_type == "SyntaxError":
        return "检查代码语法，如括号是否闭合，冒号是否缺失，缩进是否正确。"
    elif error_type == "AttributeError":
        return "检查对象是否具有该属性或方法，可能是类型错误或拼写错误。"
    else:
        return "请仔细检查报错行及其上下文逻辑。"

def compute_jaccard(prev_error: str, curr_error: str) -> float:
    prev_words = set(prev_error.split())
    curr_words = set(curr_error.split())
    union_len = len(prev_words | curr_words)
    return len(prev_words & curr_words) / union_len if union_len > 0 else 0

# --- J-Pro AST Analyzer ---
def analyze_ast_blocks(code: str) -> dict:
    blocks = {
        "Block A: Data Parsing/Prep": [],
        "Block B: Core Algorithm/Logic": [],
        "Block C: Output Formatting": []
    }
    try:
        tree = ast.parse(code)
        lines = code.split('\n')
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                body = node.body
                total_nodes = len(body)
                if total_nodes == 0:
                    continue
                
                # Simple heuristic block tagging
                for i, stmt in enumerate(body):
                    start_lineno = stmt.lineno
                    end_lineno = stmt.end_lineno if hasattr(stmt, 'end_lineno') else start_lineno
                    
                    if i < total_nodes * 0.2:
                        blocks["Block A: Data Parsing/Prep"].extend(range(start_lineno, end_lineno + 1))
                    elif i > total_nodes * 0.8 or isinstance(stmt, ast.Return):
                        blocks["Block C: Output Formatting"].extend(range(start_lineno, end_lineno + 1))
                    else:
                        blocks["Block B: Core Algorithm/Logic"].extend(range(start_lineno, end_lineno + 1))
    except Exception:
        pass # Fallback if code is not parsable
    return blocks

def determine_faulty_block(blocks: dict, faulty_line_str: str, code: str) -> str:
    if not faulty_line_str or faulty_line_str == "Unknown":
        return "Block B: Core Algorithm/Logic" # Default fallback
        
    lines = code.split('\n')
    faulty_lineno = -1
    for i, line in enumerate(lines):
        if faulty_line_str.strip() in line:
            faulty_lineno = i + 1
            break
            
    if faulty_lineno != -1:
        for block_name, line_nums in blocks.items():
            if faulty_lineno in line_nums:
                return block_name
                
    return "Block B: Core Algorithm/Logic" # Default fallback

# --------------------------

def build_next_prompt(task_state: TaskState, strategy: str) -> str:
    base_prompt = task_state.prompt_data["instruct_prompt"]
    
    if task_state.turn_count == 0:
        return base_prompt
        
    if strategy == "baseline":
        prompt = base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Previous Failed Attempts ---\n"
        for i in range(task_state.turn_count):
            prompt += f"# ## Attempt {i+1}:\n"
            prompt += format_as_comment(task_state.history_codes[i]) + "\n"
            prompt += f"# Error/Traceback:\n"
            prompt += format_as_comment(task_state.history_errors[i]) + "\n"
        prompt += "# Please fix the above errors and provide a correct solution.\n"
        prompt += "#" * 40 + "\n"
        return prompt
        
    elif strategy == "code_only":
        prompt = base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Previous Attempt ---\n"
        prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
        prompt += "# This code failed the tests. Please try again and fix the issue.\n"
        prompt += "#" * 40 + "\n"
        return prompt
        
    elif strategy == "dynamic_pruning":
        prompt = base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Latest Attempt ---\n"
        prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
        prompt += "# Error/Traceback:\n"
        prompt += format_as_comment(task_state.history_errors[-1]) + "\n"
        
        if task_state.turn_count > 1:
            prev_error = task_state.history_errors[-2]
            curr_error = task_state.history_errors[-1]
            
            # Simple similarity: Jaccard on words
            prev_words = set(prev_error.split())
            curr_words = set(curr_error.split())
            union_len = len(prev_words | curr_words)
            sim = len(prev_words & curr_words) / union_len if union_len > 0 else 0
            
            if prev_error == curr_error or sim > 0.8:
                prompt += "# ⚠️ [系统警告]：你上一次的修改导致了完全相同的错误。当前的方法是一条死路。你必须彻底改变算法或核心逻辑，不要在之前的思路上微调。\n"
        
        prompt += "# Please fix the error and provide a correct solution.\n"
        prompt += "#" * 40 + "\n"
        return prompt

    elif strategy == "baseline_with_hint":
        prompt = "# HINT: " + SIMILARITY_HINT + "\n"
        prompt += base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Previous Failed Attempts ---\n"
        for i in range(task_state.turn_count):
            prompt += f"# ## Attempt {i+1}:\n"
            prompt += format_as_comment(task_state.history_codes[i]) + "\n"
            prompt += f"# Error/Traceback:\n"
            prompt += format_as_comment(task_state.history_errors[i]) + "\n"
        prompt += "# Please fix the above errors and provide a correct solution.\n"
        prompt += "#" * 40 + "\n"
        return prompt

    elif strategy == "two_turn_window":
        prompt = "# HINT: " + SIMILARITY_HINT + "\n"
        prompt += base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Previous Failed Attempts (last 2) ---\n"
        start = max(0, task_state.turn_count - 2)
        for i in range(start, task_state.turn_count):
            prompt += f"# ## Attempt {i+1}:\n"
            prompt += format_as_comment(task_state.history_codes[i]) + "\n"
            prompt += f"# Error/Traceback:\n"
            prompt += format_as_comment(task_state.history_errors[i]) + "\n"
        prompt += "# Please fix the error and provide a correct solution.\n"
        prompt += "#" * 40 + "\n"
        return prompt
        
    elif strategy == "structured_diagnosis":
        prompt = base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Latest Attempt ---\n"
        prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
        prompt += "# Error/Traceback:\n"
        prompt += format_as_comment(task_state.history_errors[-1]) + "\n\n"
        
        error_type, faulty_line = parse_traceback(task_state.history_errors[-1])
        suggestion = get_localized_suggestion(error_type)
        
        prompt += "# --- Structured Diagnosis ---\n"
        prompt += f"# 1. Error Type: {error_type}\n"
        prompt += f"# 2. Faulty Line: {faulty_line}\n"
        prompt += f"# 3. Localized Suggestion: {suggestion}\n"
        prompt += "# Please fix the error based on the diagnosis and provide a correct solution.\n"
        prompt += "#" * 40 + "\n"
        return prompt

    elif strategy == "adaptive_subgoal":
        curr_error = task_state.history_errors[-1]
        is_stuck = False
        if task_state.turn_count >= 3:
            prev_error = task_state.history_errors[-2]
            sim = compute_jaccard(prev_error, curr_error)
            if prev_error == curr_error or sim > 0.8:
                is_stuck = True
                
        if is_stuck:
            # Hard reset
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- Latest Error ---\n"
            prompt += format_as_comment(curr_error) + "\n\n"
            prompt += "# INSTRUCTION: You have been stuck on the same error. Do NOT modify the existing code line-by-line. "
            prompt += "Please rewrite the core function using a different data structure (e.g., replace list with dict, or replace recursion with iteration). "
            prompt += "Write the complete new function from scratch.\n"
            prompt += "#" * 40 + "\n"
            return prompt
        else:
            # Fallback to dynamic pruning behavior if not stuck or Turn < 3
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- Latest Attempt ---\n"
            prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
            prompt += "# Error/Traceback:\n"
            prompt += format_as_comment(task_state.history_errors[-1]) + "\n"
            prompt += "# Please fix the error and provide a correct solution.\n"
            prompt += "#" * 40 + "\n"
            return prompt

    elif strategy == "forced_cot":
        prompt = base_prompt + "\n\n"
        prompt += "#" * 40 + "\n"
        prompt += "# --- Latest Attempt ---\n"
        prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
        prompt += "# Error/Traceback:\n"
        prompt += format_as_comment(task_state.history_errors[-1]) + "\n\n"
        
        prompt += "# Based on the error, fill in the blanks:\n"
        prompt += "# 1. Expected behavior: [what should the program do?]\n"
        prompt += "# 2. Actual output/error: [what went wrong?]\n"
        prompt += "# 3. Root cause: [which line/logic caused the mismatch?]\n"
        prompt += "# 4. Fix plan: [change variable x to y, or add condition z]\n"
        prompt += "#\n"
        prompt += "# After the reasoning, provide the complete fixed code.\n"
        prompt += "#" * 40 + "\n"
        return prompt

    elif strategy == "smart_adaptive_diagnoser":
        curr_error = task_state.history_errors[-1]
        is_stuck = False
        if task_state.turn_count >= 3:
            prev_error = task_state.history_errors[-2]
            sim = compute_jaccard(prev_error, curr_error)
            if prev_error == curr_error or sim > 0.8:
                is_stuck = True
                
        if is_stuck:
            # Hard reset + Subgoal
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- Latest Error ---\n"
            prompt += format_as_comment(curr_error) + "\n\n"
            prompt += "# INSTRUCTION: You have been stuck on the same error. Do NOT modify the existing code line-by-line. "
            prompt += "Please rewrite the core function using a different data structure (e.g., replace list with dict, or replace recursion with iteration). "
            prompt += "Write the complete new function from scratch.\n"
            prompt += "#" * 40 + "\n"
            return prompt
        else:
            # Structured Diagnosis
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- Latest Attempt ---\n"
            prompt += format_as_comment(task_state.history_codes[-1]) + "\n"
            prompt += "# Error/Traceback:\n"
            prompt += format_as_comment(task_state.history_errors[-1]) + "\n\n"
            
            error_type, faulty_line = parse_traceback(task_state.history_errors[-1])
            suggestion = get_localized_suggestion(error_type)
            
            prompt += "# --- Structured Diagnosis ---\n"
            prompt += f"# 1. Error Type: {error_type}\n"
            prompt += f"# 2. Faulty Line: {faulty_line}\n"
            prompt += f"# 3. Localized Suggestion: {suggestion}\n"
            prompt += "# Please fix the error based on the diagnosis and provide a correct solution.\n"
            prompt += "#" * 40 + "\n"
            return prompt
        
    elif strategy == "j_pro":
        curr_error = task_state.history_errors[-1]
        curr_code = task_state.history_codes[-1]
        
        # Module 1: Context & State Manager
        error_type, faulty_line = parse_traceback(curr_error)
        
        is_cognitive_loop = False
        is_stuck_on_same_line = False
        
        if task_state.turn_count >= 2:
            prev_error = task_state.history_errors[-2]
            prev_error_type, prev_faulty_line = parse_traceback(prev_error)
            sim = compute_jaccard(prev_error, curr_error)
            
            if prev_error == curr_error or sim > 0.8:
                is_cognitive_loop = True
            if prev_faulty_line == faulty_line and prev_error_type == error_type and faulty_line != "Unknown":
                is_stuck_on_same_line = True
                
        if task_state.turn_count >= 5:
            is_cognitive_loop = True # Hard trigger on turn 5
            
        # Module 4: Strategy Router & State Machine
        if is_cognitive_loop:
            # 场景 C：破局期 (Hard Reset & Dimensionality Reduction)
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- CRITICAL ERROR SNAPSHOT ---\n"
            prompt += format_as_comment(curr_error) + "\n\n"
            prompt += "# CRITICAL: HARD RESET TRIGGERED. Your previous algorithmic approach is fundamentally flawed.\n"
            prompt += "# DO NOT reuse any previous logic.\n"
            prompt += "# Subgoal: Solve this using a completely different, simpler approach (e.g., use itertools, collections, or brute-force).\n"
            prompt += "# Write the complete new function from scratch.\n"
            prompt += "#" * 40 + "\n"
            return prompt
            
        elif is_stuck_on_same_line:
            # 场景 B：僵局期 (Hybrid Execution Tracer - Stuck on same line)
            blocks = analyze_ast_blocks(curr_code)
            faulty_block = determine_faulty_block(blocks, faulty_line, curr_code)
            
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += f"# --- ISOLATED FAULTY BLOCK: [{faulty_block}] ---\n"
            # Just showing the full code here, but highlighting the block conceptually
            prompt += format_as_comment(curr_code) + "\n\n"
            prompt += "# --- REAL TRACEBACK STATE ---\n"
            prompt += format_as_comment(curr_error) + "\n\n"
            
            prompt += "# WARNING: You are stuck. Your previous mental simulation was wrong.\n"
            prompt += "# Look at the REAL error states from the sandbox above.\n"
            prompt += "# Compare this with your previous logic. Why did it fail exactly at this line?\n"
            prompt += "# Rewrite the logic to handle this specific edge case.\n"
            prompt += "#" * 40 + "\n"
            return prompt
            
        else:
            # 场景 A：探索期 (Exploration - AST Slicing & Hierarchical CoT)
            blocks = analyze_ast_blocks(curr_code)
            faulty_block = determine_faulty_block(blocks, faulty_line, curr_code)
            
            prompt = base_prompt + "\n\n"
            prompt += "#" * 40 + "\n"
            prompt += "# --- Latest Attempt ---\n"
            prompt += format_as_comment(curr_code) + "\n"
            prompt += "# Error/Traceback:\n"
            prompt += format_as_comment(curr_error) + "\n\n"
            
            prompt += f"# The error is localized in [{faulty_block}].\n"
            prompt += f"# Please perform a step-by-step dry run ONLY for {faulty_block}.\n"
            prompt += "# Fill in the Hierarchical CoT:\n"
            prompt += f"# 1. Expected state at faulty line: [...]\n"
            prompt += f"# 2. Actual state from Traceback: [...]\n"
            prompt += "# 3. Logic mismatch: [...]\n"
            prompt += f"# 4. Fix plan for {faulty_block}: [...]\n"
            prompt += "#\n"
            prompt += "# After the reasoning, provide the complete fixed code.\n"
            prompt += "#" * 40 + "\n"
            return prompt

    else:
        raise ValueError(f"Unknown strategy: {strategy}")
