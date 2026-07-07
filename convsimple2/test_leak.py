import multiprocessing
import time
import psutil
import os

def test_leak():
    manager = multiprocessing.Manager()
    d = manager.dict()
    d['a'] = 1

if __name__ == '__main__':
    print("Initial processes:", len(psutil.Process(os.getpid()).children()))
    for _ in range(5):
        test_leak()
    print("Processes after 5 leaks:", len(psutil.Process(os.getpid()).children()))
