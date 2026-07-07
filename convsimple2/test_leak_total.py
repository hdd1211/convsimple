import multiprocessing
import time
import psutil
import os

def child_func():
    manager = multiprocessing.Manager()
    l = manager.list()
    time.sleep(100)

def test_leak():
    p = multiprocessing.Process(target=child_func)
    p.start()
    time.sleep(1)
    p.terminate()
    p.join()

if __name__ == '__main__':
    initial_python = len([p for p in psutil.process_iter(['name']) if 'python' in p.info['name'].lower()])
    print("Initial python processes:", initial_python)
    for _ in range(5):
        test_leak()
    final_python = len([p for p in psutil.process_iter(['name']) if 'python' in p.info['name'].lower()])
    print("Final python processes:", final_python)
