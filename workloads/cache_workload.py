import time

print("Cache workload started...")

data = [i for i in range(2_000_000)]

while True:
    total = 0

    for i in range(0, len(data), 16):
        total += data[i]

    time.sleep(0.01)