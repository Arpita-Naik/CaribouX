import os
import json


def extract_results(output_file):
    if not os.path.exists(output_file):
        return {"gflops": 0}

    gflops = 0.0

    with open(output_file, "r") as f:
        for line in f:
            # HPL result line usually contains WR... and ends with Gflops value
            if "WR" in line and "Gflops" not in line:
                parts = line.split()
                try:
                    gflops = float(parts[-1])
                except (ValueError, IndexError):
                    continue

    return {"gflops": gflops}


def show_summary_all(all_results):
    print("\n")
    print("╔══════════════════════════════════════╗")
    print("║         HPL PERFORMANCE             ║")
    print("╠══════╦══════════════════════════════╣")
    print("║ Iter ║ GFLOPS                       ║")
    print("╠══════╬══════════════════════════════╣")

    for i, r in enumerate(all_results, 1):
        print(f"║ {str(i).ljust(4)} ║ {str(r['gflops']).ljust(28)} ║")

    print("╚══════════════════════════════════════╝\n")


def append_hpl_history(gflops):
    FILE = "performance/data/hpl_history.json"

    if os.path.exists(FILE):
        with open(FILE, "r") as f:
            history = json.load(f)
    else:
        history = []

    history.append({"gflops": gflops})

    with open(FILE, "w") as f:
        json.dump(history, f, indent=4)


def append_iteration_run(values):
    FILE = "performance/data/hpl_iterations.json"

    if os.path.exists(FILE):
        with open(FILE, "r") as f:
            data = json.load(f)
    else:
        data = []

    data.append({"values": values})

    with open(FILE, "w") as f:
        json.dump(data, f, indent=4)


def append_hpl_avg(avg):
    FILE = "performance/data/hpl_avg.json"

    if os.path.exists(FILE):
        with open(FILE, "r") as f:
            data = json.load(f)
    else:
        data = []

    data.append({"avg": avg})

    with open(FILE, "w") as f:
        json.dump(data, f, indent=4)

def append_hpl_history(gflops):
    FILE = "performance/data/hpl_history.json"

    if os.path.exists(FILE):
        with open(FILE) as f:
            history = json.load(f)
    else:
        history = []

    history.append({"gflops": gflops})

    with open(FILE, "w") as f:
        json.dump(history, f, indent=4)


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

def store_results(run_dir, results, job_ids):
    results_dir = os.path.join(run_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    with open(f"{results_dir}/job_id.json", "w") as f:
        json.dump(job_ids, f, indent=4)

    with open(f"{results_dir}/summary.json", "w") as f:
        json.dump(results, f, indent=4)