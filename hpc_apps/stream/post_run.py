import json
import os


def parse_stream_output(file_path):
    results = {}

    if not os.path.exists(file_path):
        return results

    with open(file_path) as f:
        for line in f:
            line = line.strip()

            if line.startswith("Copy"):
                results["Copy"] = float(line.split()[1])

            elif line.startswith("Scale"):
                results["Scale"] = float(line.split()[1])

            elif line.startswith("Add"):
                results["Add"] = float(line.split()[1])

            elif line.startswith("Triad"):
                results["Triad"] = float(line.split()[1])

    return results


def compute_summary(results, cfg):
    if not results:
        print(" No STREAM results parsed")
        return {}

    triad = results.get("Triad")

    peak = cfg["system"].get("memory_bandwidth_peak", 0)

    efficiency = (triad / peak) * 100 if triad and peak else 0

    summary = {
        "Copy": results.get("Copy"),
        "Scale": results.get("Scale"),
        "Add": results.get("Add"),
        "Triad": triad,
        "Peak_Bandwidth": peak,
        "Efficiency(%)": round(efficiency, 2)
    }

    return summary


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