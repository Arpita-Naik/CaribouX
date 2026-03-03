import os
import subprocess
class SlurmRemover:

    PREFIX = "/opt/hpc/slurm"

    # -----------------------------
    # Utility Runner
    # -----------------------------
    def run(self, command, ignore_error=False):
        print("Running:", " ".join(command))
        try:
            subprocess.run(command, check=True)
        except subprocess.CalledProcessError:
            if not ignore_error:
                raise

    # -----------------------------
    # Stop & Disable Services
    # -----------------------------
    def stop_services(self):
        print("==== Stopping Slurm Services ====")

        services = ["slurmctld", "slurmd", "munge"]

        for service in services:
            self.run(["sudo", "systemctl", "stop", service], ignore_error=True)
            self.run(["sudo", "systemctl", "disable", service], ignore_error=True)

    # -----------------------------
    # Remove systemd service files
    # -----------------------------
    def remove_service_files(self):
        print("==== Removing systemd Service Files ====")

        service_files = [
            "/etc/systemd/system/slurmctld.service",
            "/etc/systemd/system/slurmd.service"
        ]

        for file in service_files:
            if os.path.exists(file):
                self.run(["sudo", "rm", "-f", file])

        self.run(["sudo", "systemctl", "daemon-reload"])

    # -----------------------------
    # Remove Installation Directory
    # -----------------------------
    def remove_installation(self):
        print("==== Removing Slurm Installation Directory ====")

        if os.path.exists(self.PREFIX):
            self.run(["sudo", "rm", "-rf", self.PREFIX])

    # -----------------------------
    # Remove Runtime & Config Files
    # -----------------------------
    def remove_runtime_files(self):
        print("==== Removing Slurm Runtime Files ====")

        paths = [
            "/etc/slurm",
            "/var/spool/slurmctld",
            "/var/spool/slurmd",
            "/var/log/slurm",
            "/run/slurm"
        ]

        for path in paths:
            if os.path.exists(path):
                self.run(["sudo", "rm", "-rf", path])

    # -----------------------------
    # Remove PATH Profile Script
    # -----------------------------
    def remove_profile(self):
        print("==== Removing PATH Configuration ====")

        profile_file = "/etc/profile.d/slurm.sh"

        if os.path.exists(profile_file):
            self.run(["sudo", "rm", "-f", profile_file])

    # -----------------------------
    # Remove ldconfig Entry
    # -----------------------------
    def remove_ldconfig(self):
        print("==== Cleaning Linker Cache ====")

        conf_file = "/etc/ld.so.conf.d/slurm.conf"

        if os.path.exists(conf_file):
            self.run(["sudo", "rm", "-f", conf_file])

        self.run(["sudo", "ldconfig"], ignore_error=True)

    # -----------------------------
    # Remove Slurm User
    # -----------------------------
    def remove_slurm_user(self):
        print("==== Removing Slurm User ====")

        self.run(["sudo", "userdel", "-r", "slurm"], ignore_error=True)

    # -----------------------------
    # Main Remove Flow
    # -----------------------------
    def remove(self):
        self.stop_services()
        self.remove_service_files()
        self.remove_installation()
        self.remove_runtime_files()
        self.remove_profile()
        self.remove_ldconfig()
        self.remove_slurm_user()

        print("==== Slurm Fully Removed (/opt/hpc/slurm version) ====")


if __name__ == "__main__":
    remover = SlurmRemover()
    remover.remove()


