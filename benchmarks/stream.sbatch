#!/bin/bash
#SBATCH --job-name=stream_test
#SBATCH --output=stream_test.out
#SBATCH --ntasks=1
#SBATCH --time=00:05:00
#SBATCH --partition=debug

set -e

echo "===== STREAM JOB START ====="

cd ~
rm -f stream stream.c
wget -nc https://www.cs.virginia.edu/stream/FTP/Code/stream.c

gcc -O3 -fopenmp stream.c -o stream

export OMP_NUM_THREADS=1

echo "===== RUNNING STREAM ====="

./stream | tee stream_output.txt

echo "===== STREAM JOB END ====="