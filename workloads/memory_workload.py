import time

print("Memory workload started...")

data = []

while True:
    data.extend([0] * 1000000)

    if len(data) > 10000000:
        data = []
    
    time.sleep(0.1)