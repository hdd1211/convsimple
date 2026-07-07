import json
from typing import List

class TaskState:
    def __init__(self, task_id: str, prompt_data: dict):
        self.task_id = task_id
        self.prompt_data = prompt_data  # the original dataset prompt
        self.turn_count = 0
        self.is_solved = False
        self.history_codes: List[str] = []
        self.history_errors: List[str] = []
        self.solved_turn = -1

def compute_mrr(tasks: List[TaskState]) -> float:
    score = 0.0
    for t in tasks:
        if t.is_solved:
            score += 1.0 / (t.solved_turn + 1)
    return score / len(tasks) if tasks else 0.0

def compute_pass_at_1(tasks: List[TaskState]) -> float:
    solved_at_0 = sum(1 for t in tasks if t.is_solved and t.solved_turn == 0)
    return solved_at_0 / len(tasks) if tasks else 0.0
    
def compute_recall(tasks: List[TaskState]) -> float:
    solved = sum(1 for t in tasks if t.is_solved)
    return solved / len(tasks) if tasks else 0.0
