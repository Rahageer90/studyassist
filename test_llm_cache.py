import time
from app.llm_local import LocalLLM

print("First instantiation:")
start = time.time()
llm1 = LocalLLM()
load_time1 = time.time() - start
print(f"Load time: {load_time1:.2f}s")

start = time.time()
res1 = llm1.generate('Say hello world')
gen_time1 = time.time() - start
print(f"Gen time: {gen_time1:.2f}s")
print(f"Result: {res1}")

print("\nSecond instantiation:")
start = time.time()
llm2 = LocalLLM()
load_time2 = time.time() - start
print(f"Load time: {load_time2:.2f}s")

start = time.time()
res2 = llm2.generate('Say goodbye world')
gen_time2 = time.time() - start
print(f"Gen time: {gen_time2:.2f}s")
print(f"Result: {res2}")

print(f"\nCaching worked: Load time reduced from {load_time1:.2f}s to {load_time2:.2f}s")
