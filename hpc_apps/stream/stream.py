import os
import shutil
import subprocess
import time
from datetime import datetime

from core.config_loader import load_all_configs
from core.sbatch_generator import generate_sbatch_script
from hpc_apps.stream.post_run import extract_results, show_summary, store_results

BASE_DIR = os.path.expanduser("~/STREAM")


# -------------------------
# UI
# -------------------------
def case_banner(case, stage, color_code="\033[96m"):
    text = f"{case}  |  {stage}"
    width = len(text) + 10
    line = "*" * width

    print("\n" + color_code + line)
    print("*" + text.center(width - 2) + "*")
    print(line + "\033[0m\n")


# -------------------------
# DIR
# -------------------------
def get_run_dir():
    base = os.path.expanduser("~/hpc_runs/stream")
    os.makedirs(base, exist_ok=True)

    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir = os.path.join(base, f"case_setup_{ts}")

    os.makedirs(run_dir, exist_ok=True)
    return run_dir


def setup(run_dir):
    os.makedirs(f"{run_dir}/bin", exist_ok=True)
    os.makedirs(f"{run_dir}/results", exist_ok=True)


def is_binary_present():
    return os.path.exists(f"{BASE_DIR}/stream")


# -------------------------
# BUILD
# -------------------------
def generate_build_sbatch(run_dir):
    cmd = """
echo "===== BUILD START ====="

cd ~

if [ ! -d "STREAM" ]; then
    git clone https://github.com/jeffhammond/STREAM.git
fi

cd ~/STREAM

if [ ! -f "stream" ]; then
    echo "Building STREAM..."
    gcc -O3 -fopenmp stream.c -o stream
else
    echo "✔ Binary exists → skipping build"
fi

cp ~/STREAM/stream {run_dir}/bin/

echo "===== BUILD END ====="
""".replace("{run_dir}", run_dir)

    script = generate_sbatch_script(
        "stream_build",
        f"{run_dir}/build.out",
        1,
        "00:02:00",
        cmd,
        "~"
    )

    path = f"{run_dir}/build.sbatch"
    with open(path, "w") as f:
        f.write(script)

    return path


# -------------------------
# RUN
# -------------------------
def generate_run_sbatch(cfg, run_dir):
    threads = cfg["stream"]["runtime"]["threads"]

    cmd = f"""
echo "===== RUN START ====="
export OMP_NUM_THREADS={threads}
./stream
echo "===== RUN END ====="
"""

    script = generate_sbatch_script(
        "stream_run",
        f"{run_dir}/stream.out",
        1,
        cfg["stream"]["runtime"]["time"],
        cmd,
        f"{run_dir}/bin"
    )

    path = f"{run_dir}/run.sbatch"
    with open(path, "w") as f:
        f.write(script)

    return path


# -------------------------
# SLURM
# -------------------------
def submit(script):
    res = subprocess.run(["sbatch", script], capture_output=True, text=True)
    return res.stdout.strip().split()[-1]


def wait_for_job(job_id):
    while True:
        res = subprocess.run(
            ["squeue", "-j", job_id],
            capture_output=True,
            text=True
        )

        if job_id not in res.stdout:
            break

        time.sleep(1)


def collect_logs(run_dir):
    results_dir = os.path.join(run_dir, "results")

    if os.path.exists(f"{run_dir}/build.out"):
        shutil.copy(f"{run_dir}/build.out", f"{results_dir}/build.log")

    if os.path.exists(f"{run_dir}/stream.out"):
        shutil.copy(f"{run_dir}/stream.out", f"{results_dir}/run.log")

def print_build_config(cfg):
    b = cfg["build"]

    print("\n" + "="*50)
    print(" BUILD CONFIGURATION (YAML)")
    print("="*50)

    print("Modules   :", ", ".join(b["environment"]["modules"]))
    print("Node      :", b["execution"]["node"])
    print("Workdir   :", b["execution"]["workdir"])
    print("Compiler  :", b["compile"]["compiler"])
    print("BLAS      :", b["compile"]["blas"])

    if "metadata" in b:
        print("Scheduler :", b["metadata"].get("scheduler", "NA"))

    print("="*50 + "\n")

def print_stream_config(cfg):
    s = cfg["stream"]

    print("\n" + "="*50)
    print(" STREAM CONFIGURATION (YAML)")
    print("="*50)

    print("Benchmark :", s["benchmark"]["name"], f"(v{s['benchmark']['version']})")
    print("Threads   :", s["runtime"]["threads"])
    print("Array Size:", s["problem"]["array_size"])
    print("NTIMES    :", s["problem"]["ntimes"])
    print("Time      :", s["runtime"]["time"])

    print("="*50 + "\n")

def execute():
    cfg = load_all_configs("stream")
    print_build_config(cfg)
    print_stream_config(cfg)

    run_dir = get_run_dir()
    setup(run_dir)

    case = os.path.basename(run_dir)
    shortcut = os.path.join(os.getcwd(), case)

    if os.path.exists(shortcut):
        if os.path.islink(shortcut):
            os.remove(shortcut)

    os.symlink(run_dir, shortcut)

    print(f"Shortcut created: ./{case}\n")

    case_banner(case, "SETUP")
    print(f"{run_dir}\n")

    build_id = None

    if not is_binary_present():
        case_banner(case, "BUILD")

        build_script = generate_build_sbatch(run_dir)
        build_id = submit(build_script)

        print(f"Job Submitted: {build_id}\n")

        wait_for_job(build_id)
        print("✔ BUILD COMPLETED\n")

    else:
        case_banner(case, "BUILD")
        print("✔ Binary exists → Skipping build\n")
        shutil.copy(f"{BASE_DIR}/stream", f"{run_dir}/bin/")

    case_banner(case, "RUN")

    run_script = generate_run_sbatch(cfg, run_dir)
    run_id = submit(run_script)

    print(f"Job Submitted: {run_id}\n")

    wait_for_job(run_id)
    print("✔ RUN COMPLETED\n")

    collect_logs(run_dir)
    print("Logs stored in results/\n")

    results = extract_results(f"{run_dir}/stream.out")

    show_summary(results)

    store_results(
        run_dir,
        results,
        {
            "build_job_id": build_id,
            "run_job_id": run_id
        }
    )


if __name__ == "__main__":
    execute()