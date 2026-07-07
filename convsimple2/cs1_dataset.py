import os
import json

def load_cs1_dataset(question_dir: str, testcases_dir: str):
    dataset = {}
    
    if not os.path.exists(question_dir) or not os.path.exists(testcases_dir):
        print(f"Warning: CS1 dataset directories not found: {question_dir} or {testcases_dir}")
        return dataset
        
    for filename in os.listdir(question_dir):
        if not filename.endswith(".json"):
            continue
            
        task_id_num = filename[:-5]
        task_id = f"CS1/{task_id_num}"
        
        q_path = os.path.join(question_dir, filename)
        t_path = os.path.join(testcases_dir, filename)
        
        if not os.path.exists(t_path):
            continue
            
        with open(q_path, "r", encoding="utf-8") as f:
            q_data = json.load(f)
            
        with open(t_path, "r", encoding="utf-8") as f:
            t_data = json.load(f)
            
        pd = q_data.get("problemDesc") or ""
        inp_d = q_data.get("inputDesc") or ""
        out_d = q_data.get("outputDesc") or ""

        prompt = f'"""\n问题描述: {pd}\n\n'
        prompt += f'输入描述: {inp_d}\n\n'
        prompt += f'输出描述: {out_d}\n'

        io_samples = q_data.get("inputOutputSamples") or {}
        if io_samples:
            si = io_samples.get("sampleInput") or ""
            so = io_samples.get("sampleOutput") or ""
            if si or so:
                prompt += f'\n示例输入:\n{si}\n'
                prompt += f'\n示例输出:\n{so}\n'

        prompt += '"""\n\n请实现 def solve(): 函数来读取输入并输出结果。'
        
        # Build test code
        test_code = "import unittest\nimport sys\nimport io\n\nclass TestCases(unittest.TestCase):\n"
        
        test_idx = 1
        for k, v_in in t_data.items():
            if k.startswith("in_"):
                idx = k[3:]
                out_k = "out_" + idx
                if out_k in t_data:
                    v_out = t_data[out_k]
                    # We need to properly escape the strings
                    v_in_escaped = repr(v_in)
                    v_out_escaped = repr(v_out)
                    
                    test_code += f"    def test_{test_idx}(self):\n"
                    test_code += f"        sys.stdin = io.StringIO({v_in_escaped})\n"
                    test_code += f"        sys.stdout = io.StringIO()\n"
                    test_code += f"        try:\n"
                    test_code += f"            solve()\n"
                    test_code += f"        except EOFError:\n"
                    test_code += f"            pass\n"
                    test_code += f"        self.assertEqual(sys.stdout.getvalue().strip(), {v_out_escaped}.strip())\n\n"
                    test_idx += 1
        
        code_only = "def solve():\n"

        dataset[task_id] = {
            "task_id": task_id,
            "complete_prompt": code_only,
            "instruct_prompt": prompt,
            "code_prompt": code_only,
            "canonical_solution": "    pass\n",
            "test": test_code,
            "entry_point": "solve"
        }
        
    return dataset

def get_cs1_hash():
    return "cs1_dataset_v1"
