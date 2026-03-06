import subprocess
import os
import shutil
from system_check.detect_os import OSDetector


class SlurmInstaller:

    VERSION = "24.11.1"
    WORKDIR = "/root"
    PREFIX = "/opt/hpc/slurm"

    # -----------------------------
    # Utility Runner
    # -----------------------------
    def run(self, command):
        print("Running:", " ".join(command))
        subprocess.run(command, check=True)

    # -----------------------------
    # Install Dependencies
    # -----------------------------
    def install_dependencies(self, pkg_manager):
        print("==== Installing Required Packages ====")

        if pkg_manager == "apt":
            self.run(["sudo", "apt", "update"])
            packages = [
                "build-essential", "munge", "libmunge-dev",
                "libssl-dev", "libpam0g-dev", "libmariadb-dev",
                "libjson-c-dev", "libhwloc-dev", "libbpf-dev",
                "libdbus-1-dev", "libsystemd-dev", "libnuma-dev",
                "pkg-config", "bison", "flex",
                "mariadb-server", "curl", "wget"
            ]
            self.run(["sudo", "apt", "install", "-y"] + packages)

        elif pkg_manager in ["dnf", "yum"]:
            packages = [
                "gcc", "gcc-c++", "make",
                "munge", "munge-devel",
                "openssl-devel", "pam-devel",
                "mariadb-devel", "json-c-devel",
                "hwloc-devel", "libbpf-devel",
                "dbus-devel", "systemd-devel",
                "numactl-devel", "pkgconfig",
                "readline-devel",
                "bison", "flex",
                "mariadb-server", "curl", "wget"
            ]
            self.run(["sudo", pkg_manager, "install", "-y"] + packages)

        else:
            raise Exception("Unsupported package manager.")

    # -----------------------------
    # Enable Munge
    # -----------------------------
    def enable_munge(self):
        print("==== Enabling Munge ====")

        key_path = "/etc/munge/munge.key"

        if not os.path.exists(key_path):
            if shutil.which("create-munge-key"):
                self.run(["sudo", "create-munge-key"])
            elif shutil.which("mungekey"):
                self.run(["sudo", "mungekey", "--create"])
            else:
                raise Exception("No munge key tool found.")

            self.run(["sudo", "chown", "munge:munge", key_path])
            self.run(["sudo", "chmod", "400", key_path])

        self.run(["sudo", "systemctl", "enable", "munge"])
        self.run(["sudo", "systemctl", "restart", "munge"])

    # -----------------------------
    # Download & Build Slurm
    # -----------------------------
    def download_and_build(self):
        print("==== Downloading Slurm Source ====")

        os.chdir(self.WORKDIR)

        tar_file = f"slurm-{self.VERSION}.tar.bz2"
        source_dir = f"slurm-{self.VERSION}"

        if not os.path.exists(tar_file):
            self.run([
                "sudo", "wget",
                f"https://download.schedmd.com/slurm/{tar_file}"
            ])

        if os.path.exists(source_dir):
            self.run(["sudo", "rm", "-rf", source_dir])

        self.run(["sudo", "tar", "-xjf", tar_file])
        os.chdir(os.path.join(self.WORKDIR, source_dir))

        print("==== Configuring Slurm ====")
        self.run([
            "sudo",
            "./configure",
            f"--prefix={self.PREFIX}",
            "--sysconfdir=/etc/slurm"
        ])

        print("==== Building Slurm ====")
        self.run(["sudo", "make", f"-j{os.cpu_count()}"])

        print("==== Installing Slurm ====")
        self.run(["sudo", "make", "install"])

        # Register library path
        with open("/tmp/slurm_lib.conf", "w") as f:
            f.write(f"{self.PREFIX}/lib\n")

        self.run(["sudo", "mv", "/tmp/slurm_lib.conf", "/etc/ld.so.conf.d/slurm.conf"])
        self.run(["sudo", "ldconfig"])

    # -----------------------------
    # Configure PATH
    # -----------------------------
    def configure_path(self):
        print("==== Configuring PATH ====")

        path_export = f"{self.PREFIX}/bin:{self.PREFIX}/sbin"

        with open("/tmp/slurm.sh", "w") as f:
            f.write(f'export PATH="{path_export}:$PATH"\n')

        self.run(["sudo", "mv", "/tmp/slurm.sh", "/etc/profile.d/slurm.sh"])
        self.run(["sudo", "chmod", "755", "/etc/profile.d/slurm.sh"])

        # Make available inside current Python process
        #os.environ["PATH"] = f"{path_export}:" + os.environ["PATH"]
        bashrc = os.path.expanduser("~/.bashrc")
        line = f'export PATH="{path_export}:$PATH"'
        with open(bashrc, "r") as f:
            if line not in f.read():
                with open(bashrc, "a") as f2:
                    f2.write(f"\n# Slurm PATH\n{line}\n")
        os.environ["PATH"] = f"{path_export}:" + os.environ["PATH"]
       

    def create_command_symlinks(self):
        print("==== Creating Slurm command symlinks ====")
        binaries = ["sinfo","squeue","sbatch","scancel","scontrol"]
        for cmd in binaries:
            target = f"{self.PREFIX}/bin/{cmd}"
            link = f"/usr/local/bin/{cmd}"
            if os.path.exists(target):
                if not os.path.exists(link):
                    self.run(["sudo", "ln", "-s", target, link])
    # -----------------------------
    # Create Slurm User
    # -----------------------------
    def create_slurm_user(self):
        if subprocess.run(["id", "slurm"],
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode != 0:
            self.run(["sudo", "useradd", "-r", "-m", "slurm"])

    # -----------------------------
    # Setup Directories
    # -----------------------------
    def setup_directories(self):
        dirs = [
            "/etc/slurm",
            "/var/spool/slurmctld",
            "/var/spool/slurmd",
            "/var/log/slurm",
            "/run/slurm"
        ]

        for d in dirs:
            self.run(["sudo", "mkdir", "-p", d])

        self.run(["sudo", "chown", "-R", "slurm:slurm", "/var/spool/slurmctld"])
        self.run(["sudo", "chown", "-R", "slurm:slurm", "/var/spool/slurmd"])
        self.run(["sudo", "chown", "-R", "slurm:slurm", "/var/log/slurm"])
        self.run(["sudo", "chown", "-R", "slurm:slurm", "/run/slurm"])

    # -----------------------------
    # Create slurm.conf
    # -----------------------------
    def create_slurm_conf(self):
        hostname = subprocess.check_output(["hostname"], text=True).strip()
        cpu_count = os.cpu_count()

        config = f"""
ClusterName=cluster
SlurmctldHost={hostname}

SlurmUser=slurm
StateSaveLocation=/var/spool/slurmctld
SlurmdSpoolDir=/var/spool/slurmd

AuthType=auth/munge
ProctrackType=proctrack/linuxproc

SlurmctldPidFile=/run/slurm/slurmctld.pid
SlurmdPidFile=/run/slurm/slurmd.pid

SlurmctldLogFile=/var/log/slurm/slurmctld.log
SlurmdLogFile=/var/log/slurm/slurmd.log

SelectType=select/cons_tres
SchedulerType=sched/backfill

NodeName={hostname} CPUs={cpu_count} State=UNKNOWN
PartitionName=caribou_node Nodes={hostname} Default=YES MaxTime=INFINITE State=UP
"""

        with open("/tmp/slurm.conf", "w") as f:
            f.write(config)

        self.run(["sudo", "mv", "/tmp/slurm.conf", "/etc/slurm/slurm.conf"])
        self.run(["sudo", "chown", "slurm:slurm", "/etc/slurm/slurm.conf"])

    # -----------------------------
    # Install systemd service files
    # -----------------------------
    def install_systemd_services(self):
        print("==== Installing systemd service files ====")

        source_dir = f"{self.WORKDIR}/slurm-{self.VERSION}"

        self.run([
            "sudo", "cp",
            f"{source_dir}/etc/slurmctld.service",
            "/etc/systemd/system/"
        ])

        self.run([
            "sudo", "cp",
            f"{source_dir}/etc/slurmd.service",
            "/etc/systemd/system/"
        ])

        self.run(["sudo", "systemctl", "daemon-reload"])

    # -----------------------------
    # Enable Services
    # -----------------------------
    def enable_services(self):
        self.run(["sudo", "systemctl", "enable", "slurmctld"])
        self.run(["sudo", "systemctl", "enable", "slurmd"])
        self.run(["sudo", "systemctl", "restart", "munge"])
        self.run(["sudo", "systemctl", "start", "slurmctld"])
        self.run(["sudo", "systemctl", "start", "slurmd"])

    # -----------------------------
    # Verify
    # -----------------------------
    def verify(self):
        result = subprocess.run(
            [f"{self.PREFIX}/bin/sinfo"],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("✔ Slurm Installed Successfully")
            print(result.stdout)
        else:
            print(result.stderr)
            raise Exception("Slurm verification failed")

    # -----------------------------
    # Main Flow
    # -----------------------------
    def install(self):
        detector = OSDetector()
        pkg_manager = detector.detect()["package_manager"]

        self.install_dependencies(pkg_manager)
        self.enable_munge()
        self.download_and_build()
        self.configure_path()
        self.create_command_symlinks()
        self.create_slurm_user()
        self.setup_directories()
        self.create_slurm_conf()
        self.install_systemd_services()   # FIXED HERE
        self.enable_services()
        self.verify()

        print("==== Slurm Installation Complete ====")


if __name__ == "__main__":
    installer = SlurmInstaller()
    installer.install()