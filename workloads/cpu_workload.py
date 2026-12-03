import time

print("CPU workload started...")

while True:
    result = 0

    for i in range(1000000):
        result += i * i