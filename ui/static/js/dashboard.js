const terminal = document.getElementById("terminal");


// RUN COMMAND
async function runCommand(command) {

    terminal.innerHTML = "";

    await fetch("/execute", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            command: command
        })

    });

}



// UPDATE DASHBOARD
async function updateDashboard() {

    const response = await fetch("/status");

    const data = await response.json();

    // STATUS
    document.getElementById("statusBadge").innerText =
        data.status;

    document.getElementById("execState").innerText =
        data.status;

    // COMMAND
    document.getElementById("commandText").innerText =
        data.current_command || "None";

    // JOB ID
    document.getElementById("jobId").innerText =
        data.job_id || "0";

    // GFLOPS
    document.getElementById("gflops").innerText =
        data.gflops || "-";

    // TERMINAL
    terminal.innerHTML = data.logs.join("\n");

    terminal.scrollTop = terminal.scrollHeight;

}



// LOAD RUNS
async function loadRuns() {

    const response = await fetch("/runs");

    const runs = await response.json();

    const panel = document.getElementById("runsPanel");

    panel.innerHTML = "";

    runs.forEach(run => {

        panel.innerHTML += `

            <div
                onclick="openRun('${run}')"

                class="bg-slate-900 p-3 rounded-xl border border-slate-800 hover:border-blue-500 cursor-pointer transition">

                <div class="flex justify-between items-center">

                    <div>

                        <p class="text-green-400 text-sm">

                            SUCCESS

                        </p>

                        <p class="mt-1 text-sm break-all">

                            ${run}

                        </p>

                    </div>

                </div>

            </div>

        `;

    });

}



// OPEN SPECIFIC RUN
async function openRun(runName) {

    const response = await fetch(`/run/${runName}`);

    const data = await response.json();

    document.getElementById("selectedRunName").innerText =
        runName;

    const details = document.getElementById("runDetails");

    details.innerHTML = "";

    if (data.logs.length === 0) {

        details.innerHTML = `

            <p class="text-red-400">

                No logs found.

            </p>

        `;

        return;
    }

    data.logs.forEach(log => {

        details.innerHTML += `

            <div class="mb-6 border-b border-slate-800 pb-5">

                <h3 class="text-blue-400 mb-3 font-bold">

                    ${log.file}

                </h3>

                <pre class="text-green-400 text-sm whitespace-pre-wrap">

${log.content}

                </pre>

            </div>

        `;

    });

}



// CHART
const ctx = document.getElementById('usageChart');

new Chart(ctx, {

    type: 'line',

    data: {

        labels: ['1', '2', '3', '4', '5', '6'],

        datasets: [

            {
                label: 'CPU %',
                data: [12, 19, 8, 15, 10, 17],
                borderColor: '#3b82f6'
            },

            {
                label: 'Memory %',
                data: [20, 25, 18, 22, 19, 30],
                borderColor: '#a855f7'
            }

        ]

    }

});



// AUTO UPDATE
setInterval(updateDashboard, 1000);

setInterval(loadRuns, 3000);