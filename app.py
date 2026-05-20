from flask import Flask, render_template, request, jsonify
from threading import Thread

import subprocess
import os

app = Flask(
    __name__,
    template_folder="ui/templates",
    static_folder="ui/static"
)


# GLOBAL STATE
system_state = {
    "status": "IDLE",
    "current_command": "",
    "logs": [],
    "job_id": "",
    "gflops": "",
}


# EXECUTION ENGINE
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

        # JOB ID
        if "Job Submitted" in clean:

            system_state["job_id"] = clean.split(":")[-1].strip()

        # GFLOPS
        if "GFLOPS" in clean:

            system_state["gflops"] = clean.split(":")[-1].strip()

    process.wait()

    if process.returncode == 0:

        system_state["status"] = "SUCCESS"

    else:

        system_state["status"] = "FAILED"



# DASHBOARD
@app.route("/")
def dashboard():

    return render_template("dashboard.html")



# EXECUTE COMMAND
@app.route("/execute", methods=["POST"])
def run_command():

    data = request.json

    command = data.get("command")

    thread = Thread(target=execute, args=(command,))

    thread.start()

    return jsonify({
        "message": "Execution Started"
    })



# LIVE STATUS
@app.route("/status")
def status():

    return jsonify(system_state)



# RUN HISTORY
@app.route("/runs")
def runs():

    base_dir = "/home/arpita/hpc_runs"

    all_runs = []

    if os.path.exists(base_dir):

        for item in os.listdir(base_dir):

            path = os.path.join(base_dir, item)

            if os.path.isdir(path):

                all_runs.append(item)

    all_runs.sort(reverse=True)

    return jsonify(all_runs)


@app.route("/run/<run_name>")
def get_run(run_name):

    base_dir = "/home/arpita/hpc_runs"

    run_path = os.path.join(base_dir, run_name)

    logs = []

    if not os.path.exists(run_path):

        return jsonify({
            "run": run_name,
            "logs": []
        })

    # WALK THROUGH ENTIRE CASE DIRECTORY
    for root, dirs, files in os.walk(run_path):

        for file in files:

            file_path = os.path.join(root, file)

            # ONLY TEXT-LIKE FILES
            allowed = (
                ".txt",
                ".log",
                ".out",
                ".err",
                ".yaml",
                ".conf",
                ".dat",
                ".sh"
            )

            if not file.endswith(allowed):

                continue

            try:

                with open(file_path, "r", errors="ignore") as f:

                    content = f.read()

                relative_path = os.path.relpath(
                    file_path,
                    run_path
                )

                logs.append({

                    "file": relative_path,

                    "content": content

                })

            except Exception as e:

                print(e)

    return jsonify({

        "run": run_name,

        "logs": logs

    })


if __name__ == "__main__":

    app.run(debug=True)