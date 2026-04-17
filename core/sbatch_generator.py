def generate_sbatch_script(job_name, output, ntasks, time, command, workdir):
    return f"""#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --output={output}
#SBATCH --ntasks={ntasks}
#SBATCH --time={time}
#SBATCH --partition=debug

echo "===== SLURM JOB START ====="

# Load required modules
module purge
module load gcc
module load openmpi
module load openblas

# Optional debug info
echo "Node: $(hostname)"
echo "Cores: $(nproc)"
echo "Working Dir: {workdir}"

# Move to working directory
cd {workdir}

echo "===== EXECUTION START ====="

{command}

echo "===== JOB END ====="
"""