import os
import shutil


class OpenMPIRemover:

    def __init__(self):
        self.install_dir = "/opt/openmpi"
        self.src_dir = "/opt/openmpi_sources"

    # -----------------------------
    def remove_installation(self):
        print("Removing /opt OpenMPI installation...")

        if os.path.exists(self.install_dir):
            shutil.rmtree(self.install_dir, ignore_errors=True)
            print("✔ Removed /opt/openmpi")
        else:
            print("/opt/openmpi not found. Skipping.")

    # -----------------------------
    def remove_sources(self):
        if os.path.exists(self.src_dir):
            shutil.rmtree(self.src_dir, ignore_errors=True)
            print("✔ Removed /opt/openmpi_sources")
        else:
            print("/opt/openmpi_sources not found.")

    # -----------------------------
    def remove_symlinks(self):
        print("Removing symlinks...")

        paths = [
            "/usr/local/bin/mpirun",
            "/usr/local/bin/mpicc"
        ]

        for path in paths:
            if os.path.exists(path):
                os.remove(path)
                print(f"✔ Removed {path}")

    # -----------------------------
    def remove(self):
        print("===== Removing System OpenMPI =====")

        self.remove_installation()
        self.remove_sources()
        self.remove_symlinks()

        print("===== OpenMPI completely removed =====")


if __name__ == "__main__":
    remover = OpenMPIRemover()
    remover.remove()