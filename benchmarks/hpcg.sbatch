#!/bin/bash
#SBATCH --job-name=hpcg_test
#SBATCH --output=hpcg_test.out
#SBATCH --ntasks=1
#SBATCH --time=00:10:00
#SBATCH --partition=debug

set -e

echo "===== HPCG JOB START ====="
cd ~
rm -rf hpcg-master master.zip
wget -nc https://github.com/hpcg-benchmark/hpcg/archive/refs/heads/master.zip
unzip -o master.zip

cd hpcg-master

mkdir -p build
cd build

../configure Linux_MPI
make -j
echo "===== CHECKING BUILD OUTPUT ====="
ls -l ~/hpcg-master/build/bin
cd ~/hpcg-master/build/bin

chmod +x xhpcg

echo "===== RUNNING HPCG ====="

./xhpcg

echo "===== HPCG JOB END ====="