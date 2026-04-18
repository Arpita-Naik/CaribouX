import os
import json


def extract_results(output_file):
    if not os.path.exists(output_file):
        return {"Copy": 0, "Scale": 0, "Add": 0, "Triad": 0}

    results = {}

    with open(output_file) as f:
        for line in f:
            if "Copy:" in line:
                results["Copy"] = float(line.split()[1])
            elif "Scale:" in line:
                results["Scale"] = float(line.split()[1])
            elif "Add:" in line:
                results["Add"] = float(line.split()[1])
            elif "Triad:" in line:
                results["Triad"] = float(line.split()[1])

    return results


def show_summary(results):
    print("\n")
    print("╔══════════════════════════════════════════════╗")
    print("║          STREAM PERFORMANCE SUMMARY          ║")
    print("╠══════════════════════════════════════════════╣")

    for k, v in results.items():
        print(f"║ {k:<13}: {str(v).ljust(28)}║")

    print("╚══════════════════════════════════════════════╝\n")


def store_results(run_dir, results, job_ids):
    results_dir = os.path.join(run_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    with open(f"{results_dir}/job_id.json", "w") as f:
        json.dump(job_ids, f, indent=4)

    with open(f"{results_dir}/summary.json", "w") as f:
        json.dump(results, f, indent=4)