from flask import Flask, render_template, request, jsonify
from threading import Thread

import subprocess
import os
import socket

app = Flask(
    __name__,
    template_folder="ui/templates",
    static_folder="ui/static"
)


# =========================================================
# GLOBAL SYSTEM STATE
# =========================================================

system_state = {

    "status": "IDLE",

    "current_command": "",

    "logs": [],

    "job_id": "",

    "gflops": ""

}


# =========================================================
# EXECUTION ENGINE
# =========================================================

def execute(command):

    system_state["status"] = "RUNNING"

    system_state["current_command"] = command

    system_state["logs"] = []

    system_state["gflops"] = ""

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


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/")
def dashboard():

    return render_template(

        "dashboard.html",

        hostname=socket.gethostname()

    )


# =========================================================
# EXECUTE COMMAND
# =========================================================

@app.route("/execute", methods=["POST"])
def run_command():

    data = request.json

    command = data.get("command")

    thread = Thread(

        target=execute,

        args=(command,)

    )

    thread.start()

    return jsonify({

        "message": "Execution Started"

    })


# =========================================================
# LIVE STATUS
# =========================================================

@app.route("/status")
def status():

    return jsonify(system_state)


# =========================================================
# RUN HISTORY
# =========================================================

@app.route("/runs")
def runs():

    base_dir = os.path.expanduser("~/hpc_runs")

    all_runs = []

    if os.path.exists(base_dir):

        for item in os.listdir(base_dir):

            path = os.path.join(base_dir, item)

            if os.path.isdir(path):

                all_runs.append(item)

    all_runs.sort(reverse=True)

    return jsonify(all_runs)


# =========================================================
# RUN DETAILS PAGE
# =========================================================

@app.route("/run/<run_name>")
def run_details(run_name):

    base_dir = os.path.expanduser("~/hpc_runs")

    run_path = os.path.join(base_dir, run_name)

    files = []

    if os.path.exists(run_path):

        for root, dirs, filenames in os.walk(run_path):

            for file in filenames:

                file_path = os.path.join(root, file)

                try:

                    relative_path = os.path.relpath(

                        file_path,
                        run_path

                    )

                    files.append({

                        "name": relative_path

                    })

                except Exception as e:

                    print(e)

    return render_template(

        "run_details.html",

        run_name=run_name,

        files=files

    )


# =========================================================
# FILE VIEWER
# =========================================================

@app.route("/file/<run_name>/<path:filename>")
def open_file(run_name, filename):

    base_dir = os.path.expanduser("~/hpc_runs")

    file_path = os.path.join(

        base_dir,
        run_name,
        filename

    )

    try:

        with open(

            file_path,

            "r",

            errors="ignore"

        ) as f:

            content = f.read()

    except Exception as e:

        content = str(e)

    return f"""

    <!DOCTYPE html>

    <html>

    <head>

        <title>{filename}</title>

        <script src="https://cdn.tailwindcss.com"></script>

    </head>

    <body class="bg-[#050B18] text-white">

        <div class="flex flex-col h-screen">

            <!-- TOPBAR -->
            <div class="h-20 bg-[#081120] border-b border-slate-800 flex items-center justify-between px-8">

                <div>

                    <h1 class="text-2xl font-bold text-blue-400">

                        {filename}

                    </h1>

                    <p class="text-sm text-slate-400 mt-1">

                        HPC File Viewer

                    </p>

                </div>

                <a
                    href="/run/{run_name}"
                    class="bg-blue-600 hover:bg-blue-700 px-5 py-2 rounded-xl">

                    Back

                </a>

            </div>

            <!-- CONTENT -->
            <div class="flex-1 overflow-y-auto bg-black p-6">

                <pre class="text-green-400 text-sm whitespace-pre-wrap">

{content}

                </pre>

            </div>

        </div>

    </body>

    </html>

    """


# =========================================================
# CLUSTER METRICS
# =========================================================

@app.route("/metrics")
def metrics():

    try:

        cpu = subprocess.getoutput(

            "top -bn1 | grep 'Cpu(s)'"

        )

        memory = subprocess.getoutput(

            "free -h"

        )

        disk = subprocess.getoutput(

            "df -h /"

        )

        uptime = subprocess.getoutput(

            "uptime -p"

        )

        sinfo = subprocess.getoutput(

            "sinfo"

        )

        squeue = subprocess.getoutput(

            "squeue"

        )

        return jsonify({

            "cpu": cpu,

            "memory": memory,

            "disk": disk,

            "uptime": uptime,

            "sinfo": sinfo,

            "squeue": squeue

        })

    except Exception as e:

        return jsonify({

            "error": str(e)

        })


# =========================================================
# MONITORING PAGE
# =========================================================

@app.route("/monitoring")
def monitoring():

    return render_template("monitoring.html")


# =========================================================
# MODULES PAGE
# =========================================================

@app.route("/modules")
def modules():

    return render_template("modules.html")


# =========================================================
# BENCHMARKS PAGE
# =========================================================

@app.route("/benchmarks")
def benchmarks():

    return render_template("benchmarks.html")


# =========================================================
# SLURM PAGE
# =========================================================

@app.route("/slurm")
def slurm():

    sinfo = subprocess.getoutput("sinfo")

    squeue = subprocess.getoutput("squeue")

    return render_template(

        "slurm.html",

        sinfo=sinfo,

        squeue=squeue

    )

@app.route("/nagios_metrics")
def nagios_metrics():

    cpu = subprocess.getoutput(

        "/usr/local/nagios/libexec/check_load -w 5,4,3 -c 10,6,4"

    )

    memory = subprocess.getoutput(

        "free -h"

    )

    disk = subprocess.getoutput(

        "/usr/local/nagios/libexec/check_disk -w 20% -c 10% -p /"

    )

    ssh = subprocess.getoutput(

        "/usr/local/nagios/libexec/check_ssh localhost"

    )

    slurm = subprocess.getoutput(

        "systemctl is-active slurmctld"

    )

    mpi = subprocess.getoutput(

        "mpirun --version | head -1"

    )

    node = subprocess.getoutput(

        "sinfo -h -o '%T'"

    )

    return jsonify({

        "cpu": cpu,

        "memory": memory,

        "disk": disk,

        "ssh": ssh,

        "slurm": slurm,

        "mpi": mpi,

        "node": node

    })
# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    app.run(

        debug=True,

        host="0.0.0.0",

        port=5000

    )