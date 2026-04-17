import re
import json
import os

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

    if gflops == 0:
        efficiency = 0
    else:
        efficiency = (gflops / theoretical) * 100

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


# =========================
# STORE RESULTS (STRUCTURED)
# =========================
def store_results(run_dir, results, theoretical, efficiency, job_ids):
    results_dir = os.path.join(run_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    # Job IDs
    with open(f"{results_dir}/job_id.json", "w") as f:
        json.dump(job_ids, f, indent=4)

    # GFLOPS
    with open(f"{results_dir}/gflops.json", "w") as f:
        json.dump({"gflops": results["gflops"]}, f, indent=4)

    # Efficiency
    with open(f"{results_dir}/efficiency.json", "w") as f:
        json.dump({"efficiency": efficiency}, f, indent=4)

    # Summary
    summary = {
        "gflops": results["gflops"],
        "time": results["time"],
        "theoretical": theoretical,
        "efficiency": efficiency
    }

    with open(f"{results_dir}/summary.json", "w") as f:
        json.dump(summary, f, indent=4)