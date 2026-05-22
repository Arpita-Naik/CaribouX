const terminal =
    document.getElementById("terminal");

const runsPanel =
    document.getElementById("runsPanel");



// ======================================================
// RUN COMMAND
// ======================================================

async function runCommand(command) {

    terminal.innerHTML = `

[INFO] Starting execution...

`;

    try {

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

    catch (error) {

        terminal.innerHTML = `

[ERROR] Failed to start execution.

`;

        console.error(error);

    }

}



// ======================================================
// UPDATE LIVE TERMINAL
// ======================================================

async function updateDashboard() {

    try {

        const response =
            await fetch("/status");

        const data =
            await response.json();

        // TERMINAL
        terminal.innerHTML =
            (data.logs || []).join("\n");

        terminal.scrollTop =
            terminal.scrollHeight;

        // STATUS BADGE
        const statusElement =
            document.getElementById("statusBadge");

        if (statusElement) {

            statusElement.innerText =
                data.status || "IDLE";

            if (data.status === "RUNNING") {

                statusElement.className =
                    "text-yellow-400 font-bold";

            }

            else if (data.status === "SUCCESS") {

                statusElement.className =
                    "text-green-400 font-bold";

            }

            else if (data.status === "FAILED") {

                statusElement.className =
                    "text-red-400 font-bold";

            }

            else {

                statusElement.className =
                    "text-slate-400 font-bold";

            }

        }

    }

    catch (error) {

        console.error(error);

    }

}



// ======================================================
// LOAD RUN EXPLORER
// ======================================================

async function loadRuns() {

    try {

        const response =
            await fetch("/runs");

        const runs =
            await response.json();

        runsPanel.innerHTML = "";

        if (runs.length === 0) {

            runsPanel.innerHTML = `

                <div class="text-slate-400 text-sm">

                    No execution runs found.

                </div>

            `;

            return;

        }

        runs.forEach(run => {

            const card =
                document.createElement("div");

            card.className = `

                bg-slate-900
                hover:bg-slate-800
                border
                border-slate-800
                rounded-xl
                p-4
                cursor-pointer
                transition
                duration-200

            `;

            card.onclick = function () {

                window.location.href =
                    `/run/${run}`;

            };

            card.innerHTML = `

                <div class="flex justify-between items-center">

                    <div>

                        <p class="text-green-400 text-sm font-bold">

                            SUCCESS

                        </p>

                        <p class="mt-2 text-sm break-all">

                            ${run}

                        </p>

                    </div>

                    <div>

                        <i class="fa-solid fa-arrow-up-right-from-square text-slate-500"></i>

                    </div>

                </div>

            `;

            runsPanel.appendChild(card);

        });

    }

    catch (error) {

        console.error(error);

    }

}



// ======================================================
// NAGIOS METRICS
// ======================================================

async function loadNagiosMetrics() {

    try {

        const response =
            await fetch("/nagios_metrics");

        const data =
            await response.json();

        // CPU
        const cpu =
            document.getElementById("cpuMetric");

        if (cpu) {

            cpu.innerText =
                data.cpu || "N/A";

        }

        // MEMORY
        const memory =
            document.getElementById("memoryMetric");

        if (memory) {

            memory.innerText =
                data.memory || "N/A";

        }

        // DISK
        const disk =
            document.getElementById("diskMetric");

        if (disk) {

            disk.innerText =
                data.disk || "N/A";

        }

        // SSH
        const ssh =
            document.getElementById("sshMetric");

        if (ssh) {

            ssh.innerText =
                data.ssh || "N/A";

        }

        // SLURM
        const slurm =
            document.getElementById("slurmMetric");

        if (slurm) {

            slurm.innerText =
                data.slurm || "N/A";

        }

        // OPENMPI
        const mpi =
            document.getElementById("mpiMetric");

        if (mpi) {

            mpi.innerText =
                data.mpi || "N/A";

        }

        // NODE
        const node =
            document.getElementById("nodeMetric");

        if (node) {

            node.innerText =
                data.node || "ONLINE";

        }

    }

    catch (error) {

        console.error(error);

    }

}



// ======================================================
// LIVE CLOCK
// ======================================================

function updateClock() {

    const clock =
        document.getElementById("liveClock");

    if (clock) {

        const now =
            new Date();

        clock.innerText =
            now.toLocaleTimeString();

    }

}



// ======================================================
// INITIAL LOAD
// ======================================================

loadRuns();

updateDashboard();

loadNagiosMetrics();

updateClock();



// ======================================================
// AUTO REFRESH
// ======================================================

setInterval(updateDashboard, 1000);

setInterval(loadRuns, 5000);

setInterval(loadNagiosMetrics, 3000);

setInterval(updateClock, 1000);