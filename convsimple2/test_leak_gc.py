import multiprocessing
import time
import psutil
import os
import gc

def test_leak():
    manager = multiprocessing.Manager()
    details = manager.dict()
    # return details

if __name__ == '__main__':
    initial_python = len([p for p in psutil.process_iter(['name']) if 'python' in p.info['name'].lower()])
    print("Initial python processes:", initial_python)
    for _ in range(5):
        test_leak()
    gc.collect()
    time.sleep(1)
    final_python = len([p for p in psutil.process_iter(['name']) if 'python' in p.info['name'].lower()])
    print("Final python processes:", final_python)
