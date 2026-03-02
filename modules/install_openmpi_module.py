import subprocess
import os


class OpenMPIInstaller:

    def __init__(self):
        self.install_dir = "/opt/openmpi"
        self.src_dir = "/opt/openmpi_sources"

        self.VERSION = self.find_working_version()

        self.tar_name = f"openmpi-{self.VERSION}.tar.gz"
        self.src_folder = f"openmpi-{self.VERSION}"

    # -------------------------------------------------
    # Try known recent versions (no scraping)
    # -------------------------------------------------
    def find_working_version(self):
        print("Searching for downloadable OpenMPI version...")

        # Add recent versions here (newest first)
        candidate_versions = [
            "5.0.3",
            "5.0.2",
            "5.0.1",
            "4.1.6",
            "4.1.5",
            "4.1.4"
        ]

        base_url = "https://download.open-mpi.org/release/open-mpi"

        for version in candidate_versions:
            major_minor = ".".join(version.split(".")[:2])
            url = f"{base_url}/v{major_minor}/openmpi-{version}.tar.gz"

            print(f"Trying {version}...")

            result = subprocess.run(
                ["wget", "--spider", "-q", url]
            )

            if result.returncode == 0:
                print(f"✔ Found working version: {version}")
                return version

        raise Exception("No downloadable OpenMPI version found.")

    # -------------------------------------------------
    def run(self, command):
        subprocess.run(command, check=True)

    # -------------------------------------------------
    def detect_package_manager(self):
        if subprocess.run(["which", "apt"], stdout=subprocess.DEVNULL).returncode == 0:
            return "apt"
        elif subprocess.run(["which", "dnf"], stdout=subprocess.DEVNULL).returncode == 0:
            return "dnf"
        else:
            raise Exception("Unsupported Linux distribution.")

    # -------------------------------------------------
    def install_dependencies(self, pkg_manager):
        print("Installing build dependencies...")

        if pkg_manager == "apt":
            self.run(["apt", "update"])
            self.run([
                "apt", "install", "-y",
                "build-essential", "gcc", "g++",
                "make", "wget"
            ])

        elif pkg_manager == "dnf":
            self.run([
                "dnf", "install", "-y",
                "gcc", "gcc-c++", "make",
                "wget"
            ])

    # -------------------------------------------------
    def download_source(self):
        print("Downloading source...")

        os.makedirs(self.src_dir, exist_ok=True)
        os.chdir(self.src_dir)

        major_minor = ".".join(self.VERSION.split(".")[:2])
        url = f"https://download.open-mpi.org/release/open-mpi/v{major_minor}/{self.tar_name}"

        self.run(["wget", url])

    # -------------------------------------------------
    def build_and_install(self):
        print("Extracting...")
        os.chdir(self.src_dir)
        self.run(["tar", "-xf", self.tar_name])
        os.chdir(self.src_folder)

        print("Running ./configure...")
        self.run(["./configure", f"--prefix={self.install_dir}"])

        print("Running make...")
        self.run(["make", f"-j{os.cpu_count()}"])

        print("Running make install...")
        self.run(["make", "install"])

        print("Creating symlinks...")
        self.run(["ln", "-sf", "/opt/openmpi/bin/mpirun", "/usr/local/bin/mpirun"])
        self.run(["ln", "-sf", "/opt/openmpi/bin/mpicc", "/usr/local/bin/mpicc"])

    # -------------------------------------------------
    def verify(self):
        result = subprocess.run(
            ["mpirun", "--version"],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("✔ OpenMPI Installed Successfully")
            print(result.stdout.splitlines()[0])
        else:
            raise Exception("Verification failed.")

    # -------------------------------------------------
    def install(self):
        pkg_manager = self.detect_package_manager()
        self.install_dependencies(pkg_manager)
        self.download_source()
        self.build_and_install()
        self.verify()

        print("OpenMPI installation complete.")


if __name__ == "__main__":
    OpenMPIInstaller().install()