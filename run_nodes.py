import subprocess
import sys
import time
from config import NODES

def main():
    processes = []
    try:
        for name in NODES:
            p = subprocess.Popen([sys.executable, "node.py", "--name", name])
            processes.append(p)
        print("Started nodes:")
        for i, name in enumerate(NODES):
            print(f"  {name}: {NODES[name]}")
        print("Press Ctrl+C to stop all nodes.")
        while True:
            time.sleep(1)
            if any(p.poll() is not None for p in processes):
                print("A node process exited. Check its terminal output.")
    except KeyboardInterrupt:
        print("\\nStopping nodes...")
    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
        for p in processes:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()

if __name__ == "__main__":
    main()
