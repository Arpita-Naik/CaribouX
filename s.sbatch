#!/bin/bash
#SBATCH --job-name=test
#SBATCH --time=02:00:00
#SBATCH --output=output.txt

echo "Hello from Slurm"
sleep 10
