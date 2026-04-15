import re
import json
import os


def extract_results(output_file):
    if not os.path.exists(output_file):
        return {"gflops": None, "time": None}

    with open(output_file, "r") as f:
        data = f.read()

    # Robust pattern for HPL WR line
    match = re.search(r"WR\S*\s+\d+\s+\d+\s+[\d\.]+\s+([\d\.]+)\s+([\d\.]+)", data)

    if match:
        gflops = float(match.group(1))
        time = float(match.group(2))
    else:
        gflops = None
        time = None

    return {"gflops": gflops, "time": time}


def compute_efficiency(gflops, system_cfg):
    cores = system_cfg.get("cores", 1)
    freq = system_cfg.get("frequency", 2.5)
    flops = system_cfg.get("flops_per_cycle", 4)

    theoretical = cores * freq * flops

    if gflops is not None:
        efficiency = (gflops / theoretical) * 100
    else:
        efficiency = 0

    return round(theoretical, 2), round(efficiency, 2)


def show_summary(results, theoretical, efficiency):
    print("\n\033[96m" + "═" * 55 + "\033[0m")
    print("\033[1m        🚀 HPL PERFORMANCE SUMMARY\033[0m")
    print("\033[96m" + "═" * 55 + "\033[0m")

    gflops = results["gflops"] if results["gflops"] is not None else "N/A"
    time = results["time"] if results["time"] is not None else "N/A"

    print(f"\033[92m GFLOPS        : {gflops}\033[0m")
    print(f"\033[92m Time (sec)    : {time}\033[0m")
    print(f"\033[93m Theo Peak     : {theoretical} GFLOPS\033[0m")
    print(f"\033[93m Efficiency    : {efficiency} %\033[0m")

    print("\033[96m" + "═" * 55 + "\033[0m\n")


def store_results(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                existing = json.load(f)
        except:
            existing = []
    else:
        existing = []

    existing.append(data)

    with open(path, "w") as f:
        json.dump(existing, f, indent=4)