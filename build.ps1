#requires -Version 5.1
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$GradleArgs)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$projectDirectory = $PSScriptRoot
$toolsDirectory = Join-Path $projectDirectory '.tools'
$previousJavaHome = $env:JAVA_HOME
$previousGradleHome = $env:GRADLE_USER_HOME
$buildExitCode = 0

function Test-Java8([string]$Directory) {
    if (!$Directory) { return $false }
    $javaBinary = Join-Path $Directory 'bin/java.exe'
    $compiler = Join-Path $Directory 'bin/javac.exe'
    if (!(Test-Path -LiteralPath $javaBinary) -or !(Test-Path -LiteralPath $compiler)) { return $false }
    $oldPreference = $ErrorActionPreference
    try {
        # Windows PowerShell wraps native stderr; java -version uses stderr on success.
        $ErrorActionPreference = 'Continue'
        $versionText = (& $javaBinary -version 2>&1 | Out-String)
        return ($LASTEXITCODE -eq 0 -and $versionText -match 'version "1\.8\.')
    } finally {
        $ErrorActionPreference = $oldPreference
    }
}

function Download-File([string]$Url, [string]$Destination) {
    Write-Host "Downloading $Url"
    $partialFile = "$Destination.part"
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $partialFile
        Move-Item -Force -LiteralPath $partialFile -Destination $Destination
    } finally {
        if (Test-Path -LiteralPath $partialFile) { Remove-Item -LiteralPath $partialFile }
    }
}

try {
    if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
        throw 'Use build.sh on Linux or macOS.'
    }
    New-Item -ItemType Directory -Force -Path $toolsDirectory | Out-Null
    $jdkDirectory = $null
    if (Test-Java8 $env:JAVA_HOME) { $jdkDirectory = $env:JAVA_HOME }
    if (!$jdkDirectory) {
        $compilerCommand = Get-Command javac.exe -ErrorAction SilentlyContinue
        if ($compilerCommand) {
            $candidate = Split-Path -Parent (Split-Path -Parent $compilerCommand.Source)
            if (Test-Java8 $candidate) { $jdkDirectory = $candidate }
        }
    }
    $portableDirectory = Join-Path $toolsDirectory 'jdk8'
    if (!$jdkDirectory -and (Test-Path -LiteralPath $portableDirectory)) {
        foreach ($candidate in Get-ChildItem -Directory -LiteralPath $portableDirectory) {
            if (Test-Java8 $candidate.FullName) { $jdkDirectory = $candidate.FullName; break }
        }
    }
    if (!$jdkDirectory) {
        if (![Environment]::Is64BitOperatingSystem) { throw 'Automatic JDK download requires 64-bit Windows.' }
        $metadata = Invoke-RestMethod -Uri 'https://api.adoptium.net/v3/assets/latest/8/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse'
        $package = $metadata[0].binary.package
        if (!$package.link -or !$package.checksum -or !$package.name) { throw 'Adoptium returned incomplete package metadata.' }
        $archive = Join-Path $toolsDirectory $package.name
        if (!(Test-Path -LiteralPath $archive)) { Download-File $package.link $archive }
        if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ine $package.checksum) {
            Remove-Item -LiteralPath $archive
            throw 'JDK archive checksum mismatch; please retry.'
        }
        Expand-Archive -Force -LiteralPath $archive -DestinationPath $portableDirectory
        foreach ($candidate in Get-ChildItem -Directory -LiteralPath $portableDirectory) {
            if (Test-Java8 $candidate.FullName) { $jdkDirectory = $candidate.FullName; break }
        }
        if (!$jdkDirectory) { throw 'The portable Java 8 JDK could not be started.' }
    }

    $wrapper = Join-Path $projectDirectory 'gradlew.bat'
    $wrapperJar = Join-Path $projectDirectory 'gradle/wrapper/gradle-wrapper.jar'
    if (!(Test-Path -LiteralPath $wrapper) -or !(Test-Path -LiteralPath $wrapperJar)) {
        throw 'Gradle Wrapper files are missing. Obtain a complete source checkout.'
    }
    $env:JAVA_HOME = $jdkDirectory
    $env:GRADLE_USER_HOME = Join-Path $projectDirectory '.gradle'
    if (!$GradleArgs -or $GradleArgs.Count -eq 0) { $GradleArgs = @('build') }
    Write-Host "Building with Java 8: $jdkDirectory"
    & $wrapper '-p' $projectDirectory @GradleArgs
    if ($LASTEXITCODE -ne 0) { throw "Gradle exited with code $LASTEXITCODE. See the output above." }
    Write-Host "Build completed. Artifacts are in $projectDirectory\build\libs."
} catch {
    Write-Error "Build failed: $_" -ErrorAction Continue
    $buildExitCode = 1
} finally {
    $env:JAVA_HOME = $previousJavaHome
    $env:GRADLE_USER_HOME = $previousGradleHome
}

exit $buildExitCode
