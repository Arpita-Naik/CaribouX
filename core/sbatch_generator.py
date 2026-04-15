def generate_sbatch_script(job_name, output, ntasks, time, command, workdir):
    return f"""#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --output={output}
#SBATCH --ntasks={ntasks}
#SBATCH --time={time}
#SBATCH --partition=debug

cd {workdir}

{command}
"""