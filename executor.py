import subprocess
from state import system_state

def execute(command):

    system_state["status"] = "RUNNING"
    system_state["current_command"] = command
    system_state["logs"] = []

    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    for line in process.stdout:

        clean = line.rstrip()

        print(clean)

        system_state["logs"].append(clean)

        # Parse Job ID
        if "Job Submitted" in clean:

            system_state["job_id"] = clean.split(":")[-1].strip()

        # Parse GFLOPS
        if "GFLOPS" in clean:

            system_state["gflops"] = clean.split(":")[-1].strip()

    process.wait()

    if process.returncode == 0:

        system_state["status"] = "SUCCESS"

    else:

        system_state["status"] = "FAILED"