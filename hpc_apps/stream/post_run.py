import os
import json

from performance.tracker import load_history, save_history, analyze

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

def analyze_and_display_stream(results):

    FILE = "performance/data/stream_history.json"

    history = load_history(FILE)

    triad = results["Triad"]

    baseline, delta, status = analyze(triad, history, "triad")

    history.append({"triad": triad})
    save_history(FILE, history)

    show_summary_stream(results, baseline, delta, status)

def show_summary_stream(results, baseline, delta, status):

    print("\n")
    print("╔══════════════════════════════════════════════╗")
    print("║          STREAM PERFORMANCE SUMMARY          ║")
    print("╠══════════════════════════════════════════════╣")

    print(f"║ Copy         : {str(results['Copy']).ljust(28)}║")
    print(f"║ Scale        : {str(results['Scale']).ljust(28)}║")
    print(f"║ Add          : {str(results['Add']).ljust(28)}║")
    print(f"║ Triad        : {str(results['Triad']).ljust(28)}║")

    print(f"║ Baseline     : {str(round(baseline, 2)) + ' MB/s':<28}║")
    status_line = f"{status} ({delta:+.1f}%)"
    print(f"║ Status       : {status_line.ljust(28)}║")

    print("╚══════════════════════════════════════════════╝\n")

def store_results(run_dir, results, job_ids):
    results_dir = os.path.join(run_dir, "results")
    os.makedirs(results_dir, exist_ok=True)

    with open(f"{results_dir}/job_id.json", "w") as f:
        json.dump(job_ids, f, indent=4)

    with open(f"{results_dir}/summary.json", "w") as f:
        json.dump(results, f, indent=4)