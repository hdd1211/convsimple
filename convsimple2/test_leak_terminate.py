import multiprocessing
import time
import psutil
import os

def child_func():
    # Inside the child process, create a Manager
    manager = multiprocessing.Manager()
    l = manager.list()
    # Hang forever so the parent has to terminate us
    time.sleep(100)

def test_leak():
    p = multiprocessing.Process(target=child_func)
    p.start()
    time.sleep(1) # Let the manager start
    p.terminate() # Terminate without atexit
    p.join()

if __name__ == '__main__':
    print("Initial processes:", len(psutil.Process(os.getpid()).children()))
    for _ in range(5):
        test_leak()
    print("Processes after 5 leaks:", len(psutil.Process(os.getpid()).children()))
