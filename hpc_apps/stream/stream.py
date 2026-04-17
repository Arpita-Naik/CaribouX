import os
import shutil
import yaml
import subprocess
import time

from core.sbatch_generator import generate_sbatch_script
from hpc_apps.stream.config_generator import generate_stream_env
from hpc_apps.stream.post_run import parse_stream_output, compute_summary, store_results

BASE_DIR = os.path.expanduser("~/STREAM")
BUILD_DIR = os.path.join(BASE_DIR, "build")
INSTALL_DIR = os.path.join(BASE_DIR, "install")
RUN_DIR = os.path.expanduser("~/hpc_runs/stream")
CONFIG_PATH = os.path.expanduser("~/frame/framework/config/benchmark_config.yaml")


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)["stream"]


def is_built():
    return os.path.exists(f"{INSTALL_DIR}/bin/stream")


def build():
    if is_built():
        print("✔ STREAM already built & installed")
        return

    print("🔧 Building STREAM (CMake + Install)...")

    if not os.path.exists(BASE_DIR):
        os.system("cd ~ && git clone https://github.com/jeffhammond/STREAM.git")

    os.chdir(BASE_DIR)

    cmake_file = os.path.join(BASE_DIR, "CMakeLists.txt")

    if not os.path.exists(cmake_file):
        with open(cmake_file, "w") as f:
            f.write("""cmake_minimum_required(VERSION 3.10)
project(STREAM C)

find_package(OpenMP REQUIRED)

add_executable(stream stream.c)

target_link_libraries(stream OpenMP::OpenMP_C)

install(TARGETS stream DESTINATION bin)
""")

    os.makedirs(BUILD_DIR, exist_ok=True)
    os.chdir(BUILD_DIR)

    if os.system(f"cmake -DCMAKE_INSTALL_PREFIX={INSTALL_DIR} ..") != 0:
        raise RuntimeError("CMake failed")

    if os.system("make") != 0:
        raise RuntimeError("Make failed")

    if os.system("make install") != 0:
        raise RuntimeError("Install failed")

    print("✔ STREAM build + install complete")


def setup():
    shutil.rmtree(RUN_DIR, ignore_errors=True)
    os.makedirs(f"{RUN_DIR}/bin", exist_ok=True)

    shutil.copy(f"{INSTALL_DIR}/bin/stream", f"{RUN_DIR}/bin/")


# ✅ FIXED sbatch generation
def generate_sbatch(cfg, env):
    threads = cfg["runtime"]["threads"]

    script = generate_sbatch_script(
        job_name="stream_job",
        output=f"{RUN_DIR}/stream.out",
        ntasks=1,
        time=cfg["runtime"]["time"],
        command=f"./stream",
        workdir=f"{RUN_DIR}/bin"
    )

    lines = script.splitlines()

    with open(f"{RUN_DIR}/run.sbatch", "w") as f:
        f.write(lines[0] + "\n")  # shebang
        f.write(f"export OMP_NUM_THREADS={threads}\n\n")
        f.write("\n".join(lines[1:]))


# ✅ FIXED submit (returns job_id properly)
def submit_job():
    result = subprocess.run(
        ["sbatch", f"{RUN_DIR}/run.sbatch"],
        capture_output=True,
        text=True
    )

    stdout = result.stdout.strip()
    stderr = result.stderr.strip()

    print("STDOUT:", stdout)
    print("STDERR:", stderr)

    if result.returncode != 0 or "Submitted batch job" not in stdout:
        print("❌ Slurm failed → running locally")

        os.system(f"cd {RUN_DIR}/bin && ./stream > {RUN_DIR}/stream.out")
        return None

    job_id = stdout.split()[-1]
    print(f"✅ STREAM Job Submitted: {job_id}")

    return job_id


# ✅ FIXED (handles slurm output properly)
def wait_and_process(cfg, job_id):
    print("⏳ Waiting for output...")

    # If ran locally
    if job_id is None:
        output_file = f"{RUN_DIR}/stream.out"
    else:
        output_file = f"slurm-{job_id}.out"

    timeout = 30
    waited = 0

    while not os.path.exists(output_file):
        time.sleep(1)
        waited += 1

        if waited >= timeout:
            print("⚠️ No output from Slurm → running locally fallback")
            os.system(f"cd {RUN_DIR}/bin && ./stream > {RUN_DIR}/stream.out")
            output_file = f"{RUN_DIR}/stream.out"
            break

    results = parse_stream_output(output_file)

    summary = compute_summary(results)

    store_results(summary, f"{RUN_DIR}/results.json")

    print("\n🚀 STREAM RESULTS:", summary)


def execute():
    cfg = load_config()

    build()
    setup()

    env = generate_stream_env(cfg)

    generate_sbatch(cfg, env)

    job_id = submit_job()

    wait_and_process(cfg, job_id)


if __name__ == "__main__":
    execute()