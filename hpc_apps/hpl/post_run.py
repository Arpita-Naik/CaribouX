import os
import json
import re


def extract_results(output_file):
    if not os.path.exists(output_file):
        return {"gflops": 0, "time": 0}

    with open(output_file, "r") as f:
        data = f.read()

    match = re.search(
        r"WR\S+\s+\d+\s+\d+\s+\d+\s+\d+\s+([\d\.]+)\s+([\d\.e\+\-]+)",
        data
    )

    if match:
        time_val = float(match.group(1))
        gflops_val = float(match.group(2))
    else:
        time_val = 0
        gflops_val = 0

    return {
        "gflops": gflops_val,
        "time": time_val
    }


def compute_efficiency(gflops, system_cfg):
    cores = system_cfg["cores"]
    freq = system_cfg["frequency"]
    flops = system_cfg["flops_per_cycle"]

    theoretical = cores * freq * flops

    efficiency = (gflops / theoretical) * 100 if gflops else 0

    return round(theoretical, 2), round(efficiency, 2)


def show_summary(results, theoretical, efficiency):

    print("\n")
    print("╔══════════════════════════════════════════════╗")
    print("║            HPL PERFORMANCE SUMMARY           ║")
    print("╠══════════════════════════════════════════════╣")

    print(f"║ GFLOPS        : {str(results['gflops']).ljust(28)}║")
    print(f"║ Time (sec)    : {str(results['time']).ljust(28)}║")
    print(f"║ Theo Peak     : {str(theoretical) + ' GFLOPS':<28}║")
    print(f"║ Efficiency    : {str(efficiency) + ' %':<28}║")

    print("╚══════════════════════════════════════════════╝\n")


def append_hpl_avg(avg):

    FILE = "performance/data/hpl_avg.json"

    if os.path.exists(FILE):
        with open(FILE) as f:
            data = json.load(f)
    else:
        data = []

    data.append({"avg": avg})

    with open(FILE, "w") as f:
        json.dump(data, f, indent=4)

def append_hpl_iterations(values):

    FILE = "performance/data/hpl_iterations.json"

    if os.path.exists(FILE):
        with open(FILE) as f:
            data = json.load(f)
    else:
        data = []

    data.append({"values": values})

    with open(FILE, "w") as f:
        json.dump(data, f, indent=4)

        
def store_results(run_dir, results, job_ids):

    results_dir = os.path.join(run_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    with open(f"{results_dir}/job_id.json", "w") as f:
        json.dump(job_ids, f, indent=4)

    with open(f"{results_dir}/summary.json", "w") as f:
        json.dump(results, f, indent=4)