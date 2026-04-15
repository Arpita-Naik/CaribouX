'''import os
import shutil
import yaml
import sys

BASE_DIR = os.path.expanduser("~/hpl-2.3")
RUN_DIR = os.path.expanduser("~/hpc_runs/hpl")
CONFIG_PATH = os.path.expanduser("~/frame/framework/config/benchmark_config.yaml")

def load_config():
    with open(CONFIG_PATH, "r") as f:
        data = yaml.safe_load(f)
    return data["hpl"]

def is_built():
    return os.path.exists(f"{BASE_DIR}/bin/myarch/xhpl")

def build(force=False):
    if force:
        os.system("rm -rf ~/hpl-2.3")

    if is_built():
        print("HPL already built → skipping build")
        return

    os.system("cd ~ && rm -rf hpl-2.3")
    os.system("cd ~ && wget -nc https://www.netlib.org/benchmark/hpl/hpl-2.3.tar.gz")
    os.system("cd ~ && tar -xzf hpl-2.3.tar.gz")

    os.chdir(BASE_DIR)

    os.system("cp setup/Make.Linux_PII_CBLAS Make.myarch")
    os.system("sed -i 's/^ARCH.*/ARCH = myarch/' Make.myarch")
    os.system(f"sed -i 's|^TOPdir.*|TOPdir = {BASE_DIR}|' Make.myarch")
    os.system("sed -i 's/^CC.*/CC = mpicc -I$(TOPdir)\\/include/' Make.myarch")
    os.system("sed -i 's/^LINKER.*/LINKER = mpicc/' Make.myarch")
    os.system("sed -i 's/^LAlib.*/LAlib = -lopenblas/' Make.myarch")
    os.system("sed -i '/mpich/d' Make.myarch")
    os.system("echo 'ARCHIVER = ar' >> Make.myarch")
    os.system("echo 'ARFLAGS = r' >> Make.myarch")

    result = os.system("make arch=myarch")
    if result != 0:
        raise RuntimeError("HPL build failed")

def setup():
    if not os.path.exists(f"{BASE_DIR}/bin/myarch/xhpl"):
        raise RuntimeError("Build failed → xhpl not found")

    shutil.rmtree(RUN_DIR, ignore_errors=True)

    os.makedirs(f"{RUN_DIR}/bin", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/lib", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/config", exist_ok=True)

    shutil.copy(f"{BASE_DIR}/bin/myarch/xhpl", f"{RUN_DIR}/bin/")
    shutil.copy(f"{BASE_DIR}/lib/myarch/libhpl.a", f"{RUN_DIR}/lib/")

def generate_config(cfg):
    Ns = cfg["problem"]["Ns"]
    NB = cfg["problem"]["NB"]
    P = cfg["process_grid"]["P"]
    Q = cfg["process_grid"]["Q"]

    content = f"""HPLinpack benchmark input file
Innovative Computing Laboratory, University of Tennessee
HPL.out      output file name (if any)
6            device out (6=stdout)
1            # of problems sizes (N)
{Ns}         Ns
1            # of NBs
{NB}         NBs
0            PMAP process mapping (0=Row-major)
1            # of process grids (P x Q)
{P}          Ps
{Q}          Qs
16.0         threshold
1            # of panel fact
2            PFACTs (0=left, 1=Crout, 2=Right)
1            # of recursive stopping criterium
4            NBMINs (>= 1)
1            # of panels in recursion
2            NDIVs
1            # of recursive panel fact.
2            RFACTs (0=left, 1=Crout, 2=Right)
1            # of broadcast
1            BCASTs (0=1rg,1=1rM,2=2rg,3=2rM)
1            # of lookahead depth
0            DEPTHs (>=0)
2            SWAP (0=bin-exch,1=long,2=mix)
64           swapping threshold
0            L1 in (0=transposed,1=no-transposed)
0            U  in (0=transposed,1=no-transposed)
1            Equilibration (0=no,1=yes)
8            memory alignment in double (> 0)
"""

    path = f"{RUN_DIR}/config/HPL.dat"
    with open(path, "w") as f:
        f.write(content)

    return path

def generate_sbatch(cfg):
    ntasks = cfg["runtime"]["ntasks"]
    time = cfg["runtime"]["time"]

    script = f"""#!/bin/bash
#SBATCH --job-name=hpl_job
#SBATCH --output={RUN_DIR}/hpl.out
#SBATCH --ntasks={ntasks}
#SBATCH --time={time}
#SBATCH --partition=debug

cd {RUN_DIR}/bin

mpirun --oversubscribe -np {ntasks} ./xhpl
"""

    with open(f"{RUN_DIR}/run.sbatch", "w") as f:
        f.write(script)

def execute():
    force = "--force" in sys.argv
    cfg = load_config()

    build(force)
    setup()

    config_path = generate_config(cfg)
    shutil.copy(config_path, f"{RUN_DIR}/bin/")

    generate_sbatch(cfg)

    print("HPL setup ready")
    print(RUN_DIR)

def execute():
    cfg = load_config()

    if not is_built():
        print("Build not found → building...")
        build()
    else:
        print("Build exists → skipping build")

    setup()  

    config_path = generate_config(cfg)
    shutil.copy(config_path, f"{RUN_DIR}/bin/")

    generate_sbatch(cfg)

    print("Ready to run")
    print(RUN_DIR)

if __name__ == "__main__":
    execute()'''

'''import os
import shutil
import yaml
import sys
import subprocess
import time
from core.sbatch_generator import generate_sbatch_script
from hpc_apps.hpl.config_generator import generate_hpl_dat
from hpc_apps.hpl.post_run import extract_results, compute_efficiency, show_summary, store_results
BASE_DIR = os.path.expanduser("~/hpl-2.3")
RUN_DIR = os.path.expanduser("~/hpc_runs/hpl")
CONFIG_PATH = os.path.expanduser("~/frame/framework/config/benchmark_config.yaml")


def color(text, c):
    colors = {
        "green": "\033[92m",
        "blue": "\033[94m",
        "yellow": "\033[93m",
        "cyan": "\033[96m",
        "bold": "\033[1m",
        "end": "\033[0m"
    }
    return colors[c] + text + colors["end"]


def load_config():
    with open(CONFIG_PATH, "r") as f:
        data = yaml.safe_load(f)
    return data["hpl"]


def is_built():
    return os.path.exists(f"{BASE_DIR}/bin/myarch/xhpl")


def build():
    if is_built():
        print(color("✔ HPL already built → skipping build", "yellow"))
        return

    print(color(" Building HPL...", "blue"))

    os.system("cd ~ && rm -rf hpl-2.3")
    os.system("cd ~ && wget -nc https://www.netlib.org/benchmark/hpl/hpl-2.3.tar.gz")
    os.system("cd ~ && tar -xzf hpl-2.3.tar.gz")

    os.chdir(BASE_DIR)

    os.system("cp setup/Make.Linux_PII_CBLAS Make.myarch")
    os.system("sed -i 's/^ARCH.*/ARCH = myarch/' Make.myarch")
    os.system(f"sed -i 's|^TOPdir.*|TOPdir = {BASE_DIR}|' Make.myarch")
    os.system("sed -i 's/^CC.*/CC = mpicc -I$(TOPdir)\\/include/' Make.myarch")
    os.system("sed -i 's/^LINKER.*/LINKER = mpicc/' Make.myarch")
    os.system("sed -i 's/^LAlib.*/LAlib = -lopenblas/' Make.myarch")
    os.system("sed -i '/mpich/d' Make.myarch")
    os.system("echo 'ARCHIVER = ar' >> Make.myarch")
    os.system("echo 'ARFLAGS = r' >> Make.myarch")

    result = os.system("make arch=myarch")
    if result != 0:
        raise RuntimeError("HPL build failed")

    print(color("✔ Build completed", "green"))


def setup():
    if not os.path.exists(f"{BASE_DIR}/bin/myarch/xhpl"):
        raise RuntimeError("Build failed → xhpl not found")

    print(color(" Preparing runtime folder...", "blue"))

    shutil.rmtree(RUN_DIR, ignore_errors=True)

    os.makedirs(f"{RUN_DIR}/bin", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/lib", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/config", exist_ok=True)

    shutil.copy(f"{BASE_DIR}/bin/myarch/xhpl", f"{RUN_DIR}/bin/")
    shutil.copy(f"{BASE_DIR}/lib/myarch/libhpl.a", f"{RUN_DIR}/lib/")

def generate_sbatch(cfg):
    ntasks = cfg["runtime"]["ntasks"]
    time = cfg["runtime"]["time"]

    print(color(" Creating run.sbatch...", "blue"))

    script = generate_sbatch_script(
        job_name="hpl_job",
        output=f"{RUN_DIR}/hpl.out",
        ntasks=ntasks,
        time=time,
        command=f"mpirun --oversubscribe -np {ntasks} ./xhpl",
        workdir=f"{RUN_DIR}/bin"
    )

    with open(f"{RUN_DIR}/run.sbatch", "w") as f:
        f.write(script)


def show_final_output(cfg):
    cmd = f"sbatch {RUN_DIR}/run.sbatch"

    print("\n" + color("══════════════════════════════════════════", "cyan"))
    print(color(" HPL SETUP COMPLETE", "bold"))
    print(color(f" {RUN_DIR}", "yellow"))
    print("")
    print(color(" Run Command:", "bold"))
    print(color(cmd, "green"))
    print(color("══════════════════════════════════════════\n", "cyan"))

def dry_run(cfg):
    ntasks = cfg["runtime"]["ntasks"]
    time = cfg["runtime"]["time"]

    cmd = f"mpirun --oversubscribe -np {ntasks} ./xhpl"
    script = f"{RUN_DIR}/run.sbatch"

    print("\n" + color("════════════ DRY RUN ════════════", "cyan"))
    if is_built():
        print(color("✔ Build: already exists (will skip)", "green"))
    else:
        print(color(" Build: will compile HPL", "yellow"))

    print("\nSetup:")
    print(f"→ Create folder : {RUN_DIR}")
    print("→ Copy binaries")

    print("\nConfig:")
    print("→ Generate HPL.dat")
    print("\nExecution:")
    print(f"Job Name : hpl_job")
    print(f"ntasks   : {ntasks}")
    print(f"time     : {time}")
    print(f"Command  : {cmd}")
    print(f"Script   : {script}")

    print(color("\n(No execution performed)", "yellow"))
    print(color("══════════════════════════════════\n", "cyan"))


def submit_job():
    result = subprocess.run(
        ["sbatch", f"{RUN_DIR}/run.sbatch"],
        capture_output=True,
        text=True
    )

    output = result.stdout.strip()
    job_id = output.split()[-1] if output else "Unknown"

    print("\n" + color("══════════════════════════════════════════", "cyan"))
    print(color(" HPL JOB SUBMITTED SUCCESSFULLY", "bold"))

    print(color(f"\n Job ID        : {job_id}", "green"))
    print(color(f" Output Folder : {RUN_DIR}", "yellow"))
    print(color(f" Output File   : {RUN_DIR}/hpl.out", "yellow"))

    print("\n" + color(" View Output:", "bold"))
    print(color(f" tail -f {RUN_DIR}/hpl.out", "green"))

    print(color("══════════════════════════════════════════\n", "cyan"))

def execute():
    import sys

    cfg = load_config()
    dry = "--dry-run" in sys.argv

    if dry:
        dry_run(cfg)

        choice = input("Do you want to execute? (y/n): ").strip().lower()
        if choice != "y":
            print(" Execution cancelled")
            return

        print(" Submitting job...")
        submit_job()
        return


    if not is_built():
        print("Build not found → building...")
        build()
    else:
        print("Build exists → skipping build")

    setup()

    config_path = f"{RUN_DIR}/config/HPL.dat"
    generate_hpl_dat(cfg, config_path)
    shutil.copy(config_path, f"{RUN_DIR}/bin/HPL.dat")

    generate_sbatch(cfg)

    print(color(" Submitting job...", "blue"))
    submit_job()

if __name__ == "__main__":
    execute()'''




import os
import shutil
import yaml
import subprocess
import sys

from core.sbatch_generator import generate_sbatch_script
from hpc_apps.hpl.config_generator import generate_hpl_dat

BASE_DIR = os.path.expanduser("~/hpl-2.3")
RUN_DIR = os.path.expanduser("~/hpc_runs/hpl")
CONFIG_PATH = os.path.expanduser("~/frame/framework/config/benchmark_config.yaml")


def color(text, c):
    colors = {
        "green": "\033[92m",
        "blue": "\033[94m",
        "yellow": "\033[93m",
        "cyan": "\033[96m",
        "bold": "\033[1m",
        "end": "\033[0m"
    }
    return colors[c] + text + colors["end"]


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)["hpl"]


def is_built():
    return os.path.exists(f"{BASE_DIR}/bin/myarch/xhpl")


def build():
    if is_built():
        print(color("✔ Build exists → skipping", "yellow"))
        return

    print(color("🔨 Building HPL...", "blue"))

    os.system("cd ~ && rm -rf hpl-2.3")
    os.system("cd ~ && wget -nc https://www.netlib.org/benchmark/hpl/hpl-2.3.tar.gz")
    os.system("cd ~ && tar -xzf hpl-2.3.tar.gz")

    os.chdir(BASE_DIR)

    os.system("cp setup/Make.Linux_PII_CBLAS Make.myarch")
    os.system("sed -i 's/^ARCH.*/ARCH = myarch/' Make.myarch")
    os.system(f"sed -i 's|^TOPdir.*|TOPdir = {BASE_DIR}|' Make.myarch")
    os.system("sed -i 's/^CC.*/CC = mpicc -I$(TOPdir)\\/include/' Make.myarch")
    os.system("sed -i 's/^LINKER.*/LINKER = mpicc/' Make.myarch")
    os.system("sed -i 's/^LAlib.*/LAlib = -lopenblas/' Make.myarch")
    os.system("sed -i '/mpich/d' Make.myarch")
    os.system("echo 'ARCHIVER = ar' >> Make.myarch")
    os.system("echo 'ARFLAGS = r' >> Make.myarch")

    if os.system("make arch=myarch") != 0:
        raise RuntimeError("Build failed")

    print(color("✔ Build completed", "green"))


def setup():
    print(color("📦 Preparing runtime folder...", "blue"))

    shutil.rmtree(RUN_DIR, ignore_errors=True)

    os.makedirs(f"{RUN_DIR}/bin", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/lib", exist_ok=True)
    os.makedirs(f"{RUN_DIR}/config", exist_ok=True)

    shutil.copy(f"{BASE_DIR}/bin/myarch/xhpl", f"{RUN_DIR}/bin/")
    shutil.copy(f"{BASE_DIR}/lib/myarch/libhpl.a", f"{RUN_DIR}/lib/")


def generate_sbatch(cfg):
    ntasks = cfg["runtime"]["ntasks"]
    time_limit = cfg["runtime"]["time"]

    script = generate_sbatch_script(
        job_name="hpl_job",
        output=f"{RUN_DIR}/hpl.out",
        ntasks=ntasks,
        time=time_limit,
        command=f"mpirun --oversubscribe -np {ntasks} ./xhpl",
        workdir=f"{RUN_DIR}/bin"
    )

    with open(f"{RUN_DIR}/run.sbatch", "w") as f:
        f.write(script)


def submit_job():
    result = subprocess.run(
        ["sbatch", f"{RUN_DIR}/run.sbatch"],
        capture_output=True,
        text=True
    )

    job_id = result.stdout.strip().split()[-1]

    print("\n" + color("══════════════════════════════════════════", "cyan"))
    print(color("🎉 JOB SUBMITTED SUCCESSFULLY", "bold"))
    print(color(f"Job ID        : {job_id}", "green"))
    print(color(f"Output Folder : {RUN_DIR}", "yellow"))
    print(color(f"Output File   : {RUN_DIR}/hpl.out", "yellow"))
    print(color("══════════════════════════════════════════\n", "cyan"))


def execute():
    cfg = load_config()

    if not is_built():
        build()
    else:
        print(color("✔ Using existing build", "yellow"))

    setup()

    config_path = f"{RUN_DIR}/config/HPL.dat"
    generate_hpl_dat(cfg, config_path)

    shutil.copy(config_path, f"{RUN_DIR}/bin/HPL.dat")

    generate_sbatch(cfg)

    submit_job()


if __name__ == "__main__":
    execute()