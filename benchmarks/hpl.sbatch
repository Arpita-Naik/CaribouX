#!/bin/bash
#SBATCH --job-name=hpl_test
#SBATCH --output=hpl_test1.out
#SBATCH --ntasks=1
#SBATCH --time=00:10:00
#SBATCH --partition=debug

set -e

echo "===== HPL JOB START ====="

cd ~
rm -rf hpl-2.3

wget -nc https://www.netlib.org/benchmark/hpl/hpl-2.3.tar.gz
tar -xzf hpl-2.3.tar.gz

cd hpl-2.3

cp setup/Make.Linux_PII_CBLAS Make.myarch

sed -i 's/^ARCH.*/ARCH = myarch/' Make.myarch
sed -i "s|^TOPdir.*|TOPdir = $HOME/hpl-2.3|" Make.myarch
sed -i 's/^CC.*/CC = mpicc -I$(TOPdir)\/include/' Make.myarch
sed -i 's/^LINKER.*/LINKER = mpicc/' Make.myarch
sed -i 's/^LAlib.*/LAlib = -lopenblas/' Make.myarch
sed -i '/mpich/d' Make.myarch

echo "ARCHIVER = ar" >> Make.myarch
echo "ARFLAGS = r" >> Make.myarch

make arch=myarch

cd bin/myarch

cat > HPL.dat <<EOF
HPLinpack benchmark input file
Innovative Computing Laboratory, University of Tennessee
HPL.out      output file name (if any)
6            device out (6=stdout)
1            # of problems sizes (N)
10000        Ns
1            # of NBs
256          NBs
0            PMAP process mapping (0=Row-major)
1            # of process grids (P x Q)
1            Ps
2            Qs
16.0         threshold
1            # of panel fact
2            PFACTs (0=left, 1=Crout, 2=Right)
1            # of recursive stopping criterium
4            NBMINs (>= 1)
1            # of panels in recursion
2            NDIVs
1            # of recursive panel fact.
2            RFACTs (0=left, 1=Crout, 2=Right)
1            # of broadcast
1            BCASTs (0=1rg,1=1rM,2=2rg,3=2rM)
1            # of lookahead depth
0            DEPTHs (>=0)
2            SWAP (0=bin-exch,1=long,2=mix)
64           swapping threshold
0            L1 in (0=transposed,1=no-transposed)
0            U  in (0=transposed,1=no-transposed)
1            Equilibration (0=no,1=yes)
8            memory alignment in double (> 0)
EOF

mpirun --oversubscribe -np 2 ./xhpl
echo "===== HPL JOB END ====="