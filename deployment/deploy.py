#!/usr/bin/env python3
"""
Universal Project - Cross-Platform Deployment Manager
Handles packaging, distribution, and deployment across multiple platforms.
"""
import os
import sys
import json
import shutil
import subprocess
import argparse
import platform
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import zipfile
import tarfile


class DeploymentManager:
    """Manages cross-platform deployment and packaging."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root).resolve()
        self.build_dir = self.project_root / "build"
        self.dist_dir = self.project_root / "dist"
        self.deployment_dir = self.project_root / "deployment"
        
        # Version and metadata
        self.version = self._get_version()
        self.app_name = "universal-project"
        self.description = "Universal Project - Enterprise Filename Manipulator"
        
        # Supported platforms
        self.platforms = {
            "windows": ["win32", "win64"],
            "linux": ["x64", "arm64"],
            "macos": ["x64", "arm64"],
            "docker": ["linux/amd64", "linux/arm64"]
        }
        
    def _get_version(self) -> str:
        """Get version from setup.py or default."""
        setup_py = self.project_root / "setup.py"
        if setup_py.exists():
            try:
                with open(setup_py, 'r') as f:
                    content = f.read()
                    for line in content.split('\n'):
                        if 'version=' in line:
                            return line.split('"')[1]
            except Exception:
                pass
        return "1.0.0"
    
    def clean_build(self):
        """Clean build and dist directories."""
        print("🧹 Cleaning build directories...")
        
        for directory in [self.build_dir, self.dist_dir]:
            if directory.exists():
                shutil.rmtree(directory)
            directory.mkdir(parents=True, exist_ok=True)
        
        print("✅ Build directories cleaned")
    
    def build_python_package(self):
        """Build Python wheel and source distribution."""
        print("🐍 Building Python packages...")
        
        try:
            # Build wheel and source distribution
            subprocess.run([
                sys.executable, "setup.py", 
                "sdist", "bdist_wheel",
                "--dist-dir", str(self.dist_dir)
            ], cwd=self.project_root, check=True)
            
            print("✅ Python packages built successfully")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build Python packages: {e}")
            return False
        
        return True
    
    def build_standalone_executable(self, platform_name: str = None):
        """Build standalone executable using PyInstaller."""
        print(f"📦 Building standalone executable for {platform_name or platform.system()}...")
        
        try:
            # Install PyInstaller if not available
            subprocess.run([
                sys.executable, "-m", "pip", "install", "pyinstaller"
            ], check=True, capture_output=True)
            
            # PyInstaller spec file content
            spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['filename_manipulator.py'],
    pathex=['{self.project_root}'],
    binaries=[],
    datas=[
        ('src', 'src'),
        ('config', 'config'),
        ('web', 'web'),
    ],
    hiddenimports=[
        'uvicorn',
        'fastapi',
        'jinja2',
        'yaml',
        'keyring',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='{self.app_name}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='{self.app_name}',
)
'''
            
            spec_file = self.build_dir / f"{self.app_name}.spec"
            with open(spec_file, 'w') as f:
                f.write(spec_content)
            
            # Run PyInstaller
            subprocess.run([
                "pyinstaller",
                "--clean",
                "--noconfirm", 
                str(spec_file)
            ], cwd=self.project_root, check=True)
            
            # Move executable to dist directory
            exe_source = self.project_root / "dist" / self.app_name
            exe_dest = self.dist_dir / f"{self.app_name}-{self.version}-standalone"
            
            if exe_source.exists():
                if exe_dest.exists():
                    shutil.rmtree(exe_dest)
                shutil.move(str(exe_source), str(exe_dest))
            
            print("✅ Standalone executable built successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build standalone executable: {e}")
            return False
    
    def build_docker_image(self, push: bool = False):
        """Build Docker image."""
        print("🐳 Building Docker image...")
        
        try:
            image_name = f"{self.app_name}:{self.version}"
            
            # Build image
            subprocess.run([
                "docker", "build",
                "-t", image_name,
                "-t", f"{self.app_name}:latest",
                "-f", str(self.deployment_dir / "Dockerfile"),
                str(self.project_root)
            ], check=True)
            
            print(f"✅ Docker image built: {image_name}")
            
            if push:
                self._push_docker_image(image_name)
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build Docker image: {e}")
            return False
    
    def _push_docker_image(self, image_name: str):
        """Push Docker image to registry."""
        print(f"📤 Pushing Docker image: {image_name}")
        
        try:
            subprocess.run(["docker", "push", image_name], check=True)
            print("✅ Docker image pushed successfully")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to push Docker image: {e}")
    
    def create_windows_installer(self):
        """Create Windows MSI installer using WiX (if available)."""
        print("🪟 Creating Windows MSI installer...")
        
        # Check if WiX is available
        try:
            subprocess.run(["candle", "-?"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ WiX Toolset not found. Install from: https://wixtoolset.org/")
            return False
        
        # Create WiX source file
        wxs_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
    <Product Id="*" 
             Name="Universal Project" 
             Language="1033" 
             Version="{self.version}" 
             Manufacturer="Universal Project Team" 
             UpgradeCode="{{12345678-1234-1234-1234-123456789012}}">
        
        <Package InstallerVersion="200" 
                 Compressed="yes" 
                 InstallScope="perMachine" />
        
        <MajorUpgrade DowngradeErrorMessage="A newer version is already installed." />
        <MediaTemplate EmbedCab="yes" />
        
        <Feature Id="ProductFeature" Title="Universal Project" Level="1">
            <ComponentGroupRef Id="ProductComponents" />
        </Feature>
        
        <Directory Id="TARGETDIR" Name="SourceDir">
            <Directory Id="ProgramFilesFolder">
                <Directory Id="INSTALLFOLDER" Name="Universal Project" />
            </Directory>
        </Directory>
        
        <ComponentGroup Id="ProductComponents" Directory="INSTALLFOLDER">
            <!-- Add your application files here -->
        </ComponentGroup>
    </Product>
</Wix>'''
        
        wxs_file = self.build_dir / f"{self.app_name}.wxs"
        with open(wxs_file, 'w') as f:
            f.write(wxs_content)
        
        try:
            # Compile WiX source
            wixobj_file = self.build_dir / f"{self.app_name}.wixobj"
            subprocess.run([
                "candle", str(wxs_file),
                "-out", str(wixobj_file)
            ], check=True)
            
            # Link to create MSI
            msi_file = self.dist_dir / f"{self.app_name}-{self.version}.msi"
            subprocess.run([
                "light", str(wixobj_file),
                "-out", str(msi_file)
            ], check=True)
            
            print(f"✅ Windows MSI installer created: {msi_file}")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create Windows MSI installer: {e}")
            return False
    
    def create_debian_package(self):
        """Create Debian/Ubuntu DEB package."""
        print("📦 Creating Debian package...")
        
        package_dir = self.build_dir / "debian-package"
        
        try:
            # Create directory structure
            debian_dir = package_dir / "DEBIAN"
            usr_dir = package_dir / "usr"
            bin_dir = usr_dir / "bin"
            share_dir = usr_dir / "share" / self.app_name
            
            for directory in [debian_dir, bin_dir, share_dir]:
                directory.mkdir(parents=True, exist_ok=True)
            
            # Control file
            control_content = f'''Package: {self.app_name}
Version: {self.version}
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-pip
Maintainer: Universal Project Team <team@universalproject.com>
Description: {self.description}
 Enterprise-grade filename manipulation tool with web interface,
 API integration, and cross-platform compatibility.
'''
            
            with open(debian_dir / "control", 'w') as f:
                f.write(control_content)
            
            # Copy application files
            shutil.copytree(self.project_root / "src", share_dir / "src")
            shutil.copytree(self.project_root / "config", share_dir / "config")
            shutil.copytree(self.project_root / "web", share_dir / "web")
            shutil.copy(self.project_root / "requirements.txt", share_dir)
            shutil.copy(self.project_root / "filename_manipulator.py", share_dir)
            
            # Create launcher script
            launcher_script = f'''#!/bin/bash
cd /usr/share/{self.app_name}
python3 filename_manipulator.py "$@"
'''
            
            with open(bin_dir / self.app_name, 'w') as f:
                f.write(launcher_script)
            
            os.chmod(bin_dir / self.app_name, 0o755)
            
            # Build package
            deb_file = self.dist_dir / f"{self.app_name}_{self.version}_all.deb"
            subprocess.run([
                "dpkg-deb", "--build", str(package_dir), str(deb_file)
            ], check=True)
            
            print(f"✅ Debian package created: {deb_file}")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create Debian package: {e}")
            return False
    
    def create_rpm_package(self):
        """Create RPM package for RHEL/CentOS/Fedora."""
        print("📦 Creating RPM package...")
        
        try:
            # Check if rpmbuild is available
            subprocess.run(["rpmbuild", "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ rpmbuild not found. Install with: yum install rpm-build")
            return False
        
        # Create RPM build directories
        rpm_root = self.build_dir / "rpm"
        for subdir in ["BUILD", "RPMS", "SOURCES", "SPECS", "SRPMS"]:
            (rpm_root / subdir).mkdir(parents=True, exist_ok=True)
        
        # Create source tarball
        source_dir = rpm_root / "SOURCES"
        tarball_name = f"{self.app_name}-{self.version}.tar.gz"
        tarball_path = source_dir / tarball_name
        
        with tarfile.open(tarball_path, "w:gz") as tar:
            tar.add(self.project_root / "src", arcname=f"{self.app_name}-{self.version}/src")
            tar.add(self.project_root / "config", arcname=f"{self.app_name}-{self.version}/config")
            tar.add(self.project_root / "web", arcname=f"{self.app_name}-{self.version}/web")
            tar.add(self.project_root / "requirements.txt", arcname=f"{self.app_name}-{self.version}/requirements.txt")
            tar.add(self.project_root / "filename_manipulator.py", arcname=f"{self.app_name}-{self.version}/filename_manipulator.py")
        
        # Create spec file
        spec_content = f'''Name:           {self.app_name}
Version:        {self.version}
Release:        1%{{?dist}}
Summary:        {self.description}

License:        MIT
URL:            https://github.com/universalproject/{self.app_name}
Source0:        %{{name}}-%{{version}}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
Requires:       python3 >= 3.8

%description
{self.description}

%prep
%autosetup

%build
# Nothing to build

%install
mkdir -p %{{buildroot}}/usr/share/%{{name}}
mkdir -p %{{buildroot}}/usr/bin
cp -r * %{{buildroot}}/usr/share/%{{name}}/

# Create launcher script
cat > %{{buildroot}}/usr/bin/%{{name}} << 'EOF'
#!/bin/bash
cd /usr/share/%{{name}}
python3 filename_manipulator.py "$@"
EOF
chmod +x %{{buildroot}}/usr/bin/%{{name}}

%files
/usr/share/%{{name}}/*
/usr/bin/%{{name}}

%changelog
* {datetime.now().strftime('%a %b %d %Y')} Universal Project Team <team@universalproject.com> - {self.version}-1
- Initial package
'''
        
        spec_file = rpm_root / "SPECS" / f"{self.app_name}.spec"
        with open(spec_file, 'w') as f:
            f.write(spec_content)
        
        try:
            # Build RPM
            subprocess.run([
                "rpmbuild", 
                "--define", f"_topdir {rpm_root}",
                "-ba", str(spec_file)
            ], check=True)
            
            # Find and copy the built RPM
            rpms_dir = rpm_root / "RPMS" / "noarch"
            for rpm_file in rpms_dir.glob("*.rpm"):
                shutil.copy(rpm_file, self.dist_dir)
                print(f"✅ RPM package created: {rpm_file.name}")
            
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create RPM package: {e}")
            return False
    
    def create_archive_packages(self):
        """Create archive packages (ZIP, TAR.GZ) for manual installation."""
        print("📁 Creating archive packages...")
        
        try:
            # List of files to include
            files_to_include = [
                "src",
                "config", 
                "web",
                "requirements.txt",
                "filename_manipulator.py",
                "README.md",
                "deployment"
            ]
            
            # Create ZIP archive
            zip_file = self.dist_dir / f"{self.app_name}-{self.version}.zip"
            with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zf:
                for item in files_to_include:
                    item_path = self.project_root / item
                    if item_path.is_file():
                        zf.write(item_path, f"{self.app_name}-{self.version}/{item}")
                    elif item_path.is_dir():
                        for file_path in item_path.rglob("*"):
                            if file_path.is_file():
                                arc_path = f"{self.app_name}-{self.version}/{file_path.relative_to(self.project_root)}"
                                zf.write(file_path, arc_path)
            
            # Create TAR.GZ archive
            tar_file = self.dist_dir / f"{self.app_name}-{self.version}.tar.gz"
            with tarfile.open(tar_file, "w:gz") as tf:
                for item in files_to_include:
                    item_path = self.project_root / item
                    if item_path.exists():
                        tf.add(item_path, arcname=f"{self.app_name}-{self.version}/{item}")
            
            print(f"✅ Archive packages created:")
            print(f"   ZIP: {zip_file}")
            print(f"   TAR.GZ: {tar_file}")
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to create archive packages: {e}")
            return False
    
    def generate_deployment_manifest(self):
        """Generate deployment manifest with metadata."""
        print("📋 Generating deployment manifest...")
        
        manifest = {
            "application": {
                "name": self.app_name,
                "version": self.version,
                "description": self.description,
                "build_date": datetime.now().isoformat(),
                "build_platform": platform.platform()
            },
            "packages": [],
            "requirements": {
                "python": ">=3.8",
                "system": ["curl", "python3-pip"]
            },
            "installation": {
                "windows": "run install-windows.bat as Administrator",
                "linux": "run install-linux.sh as root",
                "docker": "docker-compose up -d",
                "manual": "extract archive and run filename_manipulator.py"
            },
            "urls": {
                "web_interface": "http://localhost:8000",
                "api_endpoint": "http://localhost:8000/api",
                "health_check": "http://localhost:8000/health"
            }
        }
        
        # List built packages
        if self.dist_dir.exists():
            for package_file in self.dist_dir.glob("*"):
                if package_file.is_file():
                    manifest["packages"].append({
                        "name": package_file.name,
                        "size": package_file.stat().st_size,
                        "type": package_file.suffix[1:] if package_file.suffix else "unknown"
                    })
        
        manifest_file = self.dist_dir / "deployment-manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"✅ Deployment manifest created: {manifest_file}")
        return True
    
    def deploy_all(self, include_docker: bool = True):
        """Build all deployment packages."""
        print("🚀 Starting comprehensive deployment build...")
        print("=" * 60)
        
        success_count = 0
        total_tasks = 0
        
        tasks = [
            ("Clean build", self.clean_build),
            ("Python packages", self.build_python_package),
            ("Archive packages", self.create_archive_packages),
            ("Deployment manifest", self.generate_deployment_manifest)
        ]
        
        # Platform-specific tasks
        if platform.system() == "Windows":
            tasks.append(("Windows installer", self.create_windows_installer))
        
        if platform.system() == "Linux":
            tasks.append(("Debian package", self.create_debian_package))
            tasks.append(("RPM package", self.create_rpm_package))
        
        if include_docker:
            tasks.append(("Docker image", lambda: self.build_docker_image(push=False)))
        
        for task_name, task_func in tasks:
            total_tasks += 1
            print(f"\n🔄 {task_name}...")
            try:
                if task_func():
                    success_count += 1
                    print(f"✅ {task_name} completed")
                else:
                    print(f"❌ {task_name} failed")
            except Exception as e:
                print(f"❌ {task_name} failed with exception: {e}")
        
        print("\n" + "=" * 60)
        print(f"📊 Deployment Summary: {success_count}/{total_tasks} tasks completed")
        
        if self.dist_dir.exists():
            print(f"\n📦 Built packages in {self.dist_dir}:")
            for package in sorted(self.dist_dir.glob("*")):
                if package.is_file():
                    size = package.stat().st_size
                    size_str = f"{size:,} bytes"
                    if size > 1024*1024:
                        size_str = f"{size/(1024*1024):.1f} MB"
                    elif size > 1024:
                        size_str = f"{size/1024:.1f} KB"
                    print(f"  📁 {package.name} ({size_str})")
        
        return success_count == total_tasks


def main():
    """Main deployment script entry point."""
    parser = argparse.ArgumentParser(description="Universal Project Deployment Manager")
    parser.add_argument("--clean", action="store_true", help="Clean build directories")
    parser.add_argument("--python", action="store_true", help="Build Python packages")
    parser.add_argument("--standalone", action="store_true", help="Build standalone executable")
    parser.add_argument("--docker", action="store_true", help="Build Docker image")
    parser.add_argument("--windows", action="store_true", help="Build Windows installer")
    parser.add_argument("--debian", action="store_true", help="Build Debian package")
    parser.add_argument("--rpm", action="store_true", help="Build RPM package")
    parser.add_argument("--archives", action="store_true", help="Build archive packages")
    parser.add_argument("--all", action="store_true", help="Build all packages")
    parser.add_argument("--push-docker", action="store_true", help="Push Docker image after building")
    
    args = parser.parse_args()
    
    # Get project root (assume script is in deployment/ subdirectory)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    deployment_manager = DeploymentManager(project_root)
    
    if args.all:
        success = deployment_manager.deploy_all(include_docker=True)
        sys.exit(0 if success else 1)
    
    # Individual tasks
    if args.clean:
        deployment_manager.clean_build()
    
    if args.python:
        deployment_manager.build_python_package()
    
    if args.standalone:
        deployment_manager.build_standalone_executable()
    
    if args.docker:
        deployment_manager.build_docker_image(push=args.push_docker)
    
    if args.windows:
        deployment_manager.create_windows_installer()
    
    if args.debian:
        deployment_manager.create_debian_package()
    
    if args.rpm:
        deployment_manager.create_rpm_package()
    
    if args.archives:
        deployment_manager.create_archive_packages()
    
    # If no specific args, show help
    if not any(vars(args).values()):
        parser.print_help()


if __name__ == "__main__":
    main()
