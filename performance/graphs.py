import json
import os
import matplotlib.pyplot as plt

def plot_performance(file_path, key, title):

    if not os.path.exists(file_path):
        print("No history found")
        return

    with open(file_path, "r") as f:
        data = json.load(f)

    if len(data) == 0:
        print("No data to plot")
        return

    values = [entry[key] for entry in data]
    runs = list(range(1, len(values) + 1))

    plt.figure()
    plt.plot(runs, values, marker='o')

    plt.title(title)
    plt.xlabel("Run Number")
    plt.ylabel(key.upper())

    plt.grid()
    plt.show()