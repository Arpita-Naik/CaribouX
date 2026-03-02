import subprocess
import os
import shutil
from system_check.detect_os import OSDetector


class SlurmInstaller:

    VERSION = "24.11.1"
    WORKDIR = "/root"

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
                "build-essential",
                "munge",
                "libmunge-dev",
                "libssl-dev",
                "libpam0g-dev",
                "libmariadb-dev",
                "libjson-c-dev",
                "libhwloc-dev",
                "libbpf-dev",
                "libdbus-1-dev",
                "libsystemd-dev",
                "libnuma-dev",
                "pkg-config",
                "bison",
                "flex",
                "mariadb-server",
                "curl",
                "wget"
            ]

            self.run(["sudo", "apt", "install", "-y"] + packages)

        elif pkg_manager in ["dnf", "yum"]:
            packages = [
                "gcc",
                "gcc-c++",
                "make",
                "munge",
                "munge-devel",
                "openssl-devel",
                "pam-devel",
                "mariadb-devel",
                "json-c-devel",
                "hwloc-devel",
                "libbpf-devel",
                "dbus-devel",
                "systemd-devel",
                "numactl-devel",
                "pkgconfig",
                "bison",
                "flex",
                "mariadb-server",
                "curl",
                "wget"
            ]

            self.run(["sudo", pkg_manager, "install", "-y"] + packages)

        else:
            raise Exception("Unsupported package manager.")

    # -----------------------------
    # Enable Munge (Fedora Safe)
    # -----------------------------
    def enable_munge(self):
        print("==== Enabling Munge ====")

        key_path = "/etc/munge/munge.key"

        # Create munge key if missing
        if not os.path.exists(key_path):
            print("Munge key not found. Creating munge key...")

            if shutil.which("create-munge-key"):
                self.run(["sudo", "create-munge-key"])
            elif shutil.which("mungekey"):
                self.run(["sudo", "mungekey", "--create"])
            else:
                raise Exception("No munge key creation tool found.")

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

        # Clean previous extracted source
        if os.path.exists(source_dir):
            print("==== Cleaning Old Source Tree ====")
            self.run(["sudo", "rm", "-rf", source_dir])

        self.run(["sudo", "tar", "-xjf", tar_file])
        os.chdir(os.path.join(self.WORKDIR, source_dir))

        print("==== Configuring Slurm ====")
        self.run(["sudo", "./configure", "--sysconfdir=/etc/slurm"])

        print("==== Building Slurm ====")
        self.run(["sudo", "make", f"-j{os.cpu_count()}"])

        print("==== Installing Slurm ====")
        self.run(["sudo", "make", "install"])

        print("==== Verifying cgroup v2 plugin ====")
        if not os.path.exists("/usr/local/lib/slurm/cgroup_v2.so"):
            raise Exception("cgroup_v2 plugin not built! Installation failed.")

    # -----------------------------
    # Create Slurm User
    # -----------------------------
    def create_slurm_user(self):
        print("==== Creating Slurm User ====")

        result = subprocess.run(
            ["id", "slurm"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        if result.returncode != 0:
            self.run(["sudo", "useradd", "-r", "-m", "slurm"])

    # -----------------------------
    # Setup Directories
    # -----------------------------
    def setup_directories(self):
        print("==== Creating Directories ====")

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
        print("==== Creating slurm.conf ====")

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
        self.run(["sudo", "chmod", "644", "/etc/slurm/slurm.conf"])

    # -----------------------------
    # Install systemd services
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
        print("==== Enabling Slurm Services ====")

        self.run(["sudo", "systemctl", "enable", "slurmctld"])
        self.run(["sudo", "systemctl", "enable", "slurmd"])

        self.run(["sudo", "systemctl", "restart", "munge"])
        self.run(["sudo", "systemctl", "start", "slurmctld"])
        self.run(["sudo", "systemctl", "start", "slurmd"])

    # -----------------------------
    # Verify Installation
    # -----------------------------
    def verify(self):
        print("==== Verifying Slurm Installation ====")

        result = subprocess.run(
            ["sinfo"],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("✔ Slurm is responding correctly.\n")
            print(result.stdout)
        else:
            print("✖ Slurm verification failed.")
            print(result.stderr)
            raise Exception("Slurm installation verification failed.")

    # -----------------------------
    # Main Install Flow
    # -----------------------------
    def install(self):
        detector = OSDetector()
        system_info = detector.detect()
        pkg_manager = system_info["package_manager"]

        self.install_dependencies(pkg_manager)
        self.enable_munge()
        self.download_and_build()
        self.create_slurm_user()
        self.setup_directories()
        self.create_slurm_conf()
        self.install_systemd_services()
        self.enable_services()
        self.verify()

        print("==== Slurm Installation Complete ====")


if __name__ == "__main__":
    installer = SlurmInstaller()
    installer.install()