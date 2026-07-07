import multiprocessing
import os
import sys

def worker():
    d = {}
    code = 'x = 1\ndef f(): return x'
    exec(code, d)
    print('exec works, x=', d.get('x'))

if __name__ == '__main__':
    multiprocessing.set_start_method('spawn', force=True)
    p = multiprocessing.Process(target=worker)
    p.start()
    p.join()
    print('subprocess done')
