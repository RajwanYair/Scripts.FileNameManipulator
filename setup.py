import sys
import subprocess
import platform
from pathlib import Path

REQUIRED_PACKAGES = [
    'tqdm',
    'pyyaml',
]


def check_and_install():
    missing = []
    for pkg in REQUIRED_PACKAGES:
        try:
            __import__(pkg.split('[')[0])
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"Installing missing dependencies: {missing}")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing)
    else:
        print("All dependencies are already installed.")

    # Generate requirements.txt
    with open('requirements.txt', 'w') as f:
        for pkg in REQUIRED_PACKAGES:
            f.write(pkg + '\n')
    print("requirements.txt generated.")

    # Platform info
    print(f"Detected platform: {platform.system()} {platform.release()}")
    if platform.system() == 'Windows':
        print("Windows detected. Use scripts/install.bat for setup.")
    else:
        print("Unix-like OS detected. Use scripts/install.sh for setup.")

if __name__ == '__main__':
    check_and_install()
