#!/usr/bin/env python3
"""Build on Linux/macOS with a project-local JDK 8 and the checked-in wrapper."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"


def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "LianGlassLamps-build/1.0"}), timeout=30)


def download(url, destination):
    print("Downloading", url, flush=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    try:
        with request(url) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def verify(path, algorithm, expected):
    digest = hashlib.new(algorithm)
    with path.open("rb") as source:
        for data in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(data)
    if digest.hexdigest().lower() != expected.strip().lower():
        path.unlink(missing_ok=True)
        raise RuntimeError(f"Checksum mismatch: {path.name}; download removed, please retry.")


def java8(home):
    binary = home / "bin/java"
    if not binary.is_file() or not (home / "bin/javac").is_file():
        return False
    result = subprocess.run([str(binary), "-version"], capture_output=True, text=True)
    return result.returncode == 0 and 'version "1.8.' in result.stderr + result.stdout


def get_jdk():
    candidates = []
    if os.environ.get("JAVA_HOME"):
        candidates.append(Path(os.environ["JAVA_HOME"]))
    if shutil.which("javac"):
        candidates.append(Path(shutil.which("javac")).resolve().parents[1])
    for portable in (TOOLS / "jdk8").glob("*/"):
        candidates.extend((portable, portable / "Contents/Home"))
    candidates.extend(Path("/usr/lib/jvm").glob("*8*"))
    for home in candidates:
        if java8(home):
            return home
    system = {"Linux": "linux", "Darwin": "mac"}.get(platform.system())
    arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "aarch64", "arm64": "aarch64"}.get(platform.machine().lower())
    if not system or not arch:
        raise RuntimeError("Install a Java 8 JDK for this operating system and architecture, then set JAVA_HOME.")
    url = f"https://api.adoptium.net/v3/assets/latest/8/hotspot?architecture={arch}&image_type=jdk&os={system}&vendor=eclipse"
    with request(url) as response:
        package = json.load(response)[0]["binary"]["package"]
    archive = TOOLS / package["name"]
    if not archive.is_file():
        download(package["link"], archive)
    verify(archive, "sha256", package["checksum"])
    destination = TOOLS / "jdk8"
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as source:
        # Accept only the vendor archive's relative paths under the workspace.
        for entry in source.getmembers():
            target = (destination / entry.name).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise RuntimeError("Unexpected path in JDK archive")
            if entry.issym() or entry.islnk():
                link_base = destination if entry.islnk() else target.parent
                link = (link_base / entry.linkname).resolve()
                if not link.is_relative_to(destination.resolve()):
                    raise RuntimeError("Unexpected symlink in JDK archive")
        if hasattr(tarfile, "data_filter"):
            source.extractall(destination, filter="data")
        else:
            source.extractall(destination)
    for home in destination.glob("*/"):
        if java8(home):
            return home
        if java8(home / "Contents/Home"):
            return home / "Contents/Home"
    raise RuntimeError("Java 8 JDK was extracted but could not be executed.")


def get_wrapper():
    wrapper = ROOT / "gradlew"
    required = (wrapper, ROOT / "gradle/wrapper/gradle-wrapper.jar", ROOT / "gradle/wrapper/gradle-wrapper.properties")
    if not all(path.is_file() for path in required):
        raise RuntimeError("Gradle Wrapper files are missing. Obtain a complete source checkout.")
    wrapper.chmod(0o755)
    return wrapper


def main():
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 or newer is required.")
    if platform.system() == "Windows":
        raise RuntimeError("Use build.cmd or build.ps1 on Windows; Python is not required there.")
    TOOLS.mkdir(exist_ok=True)
    jdk = get_jdk()
    wrapper = get_wrapper()
    environment = dict(os.environ, JAVA_HOME=str(jdk), GRADLE_USER_HOME=str(ROOT / ".gradle"))
    print("Building with Java 8:", jdk, flush=True)
    return subprocess.call([str(wrapper), "-p", str(ROOT), *(sys.argv[1:] or ["build"])], cwd=ROOT, env=environment)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, urllib.error.URLError, ValueError, KeyError, IndexError) as error:
        print("Build could not start:", error, file=sys.stderr)
        print("Internet access to Adoptium, Forge Maven, Gradle and Minecraft libraries is required.", file=sys.stderr)
        sys.exit(1)
