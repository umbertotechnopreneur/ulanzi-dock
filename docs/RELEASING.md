<!-- Copyright (c) 2026 Umberto Giacobbi | MIT License: see LICENSE -->


# Packages and releases

This guide is for preparing downloads. For everyday use, start with [installation](INSTALLATION.md).

## Package formats

| Platform | Download |
| --- | --- |
| Windows x64 and ARM64 | Portable ZIP and per-user MSI, both with the controller and Windows sign-in launcher. |
| Linux x64 | tar.gz and a Debian `.deb` installer, built on an authorized Ubuntu 24.04 machine. |

See [platform coverage](PLATFORMS.md) for features and runtime limits.

Archives include the README, guides, presets, artwork credits, MIT license, Slint and font licenses, and dependency notices. Python collects notices from already restored Cargo packages. Missing dependencies must be obtained and scanned before packaging; the notice tool does not download them.

## Make the packages

Build the current source for the intended target first. The packaging script reads `target/<target>/release/`; it does not rebuild or use an installed copy. For example, after an authorized Windows x64 target build:

```powershell
pwsh -NoProfile -File scripts/ulanzi.ps1 -Command package -Target x86_64-pc-windows-msvc -Label windows-x64 -Tag v0.4.0-stable
```

Use the intended version and matching platform. Packages go in `artifacts/`, with one SHA-256 checksum per file. A successful package run removes superseded files for the same platform, architecture and channel after all replacements are ready. An unqualified tag and a `stable` tag share a channel. Labels such as `beta.1` and `beta.2` share the `beta` channel. Windows packaging uses WiX 5.0.2 and signs local executables and the MSI with Umberto Giacobbi's official personal Certum certificate. Supply its thumbprint using `-CertificateThumbprint` or `WINDOWS_RELEASE_CERTIFICATE_THUMBPRINT` and connect SimplySign. Store identity remains separate. Unix archives use tar.gz to keep executable permissions.

## Make a Debian package

Use the shared console after building the native Linux release:

```sh
python3 scripts/ulanzi.py build
python3 scripts/ulanzi.py deb
```

The package and its checksum go to `artifacts/` in this checkout by default.
Build material remains on the selected portable cache disk. The command never
installs the package or starts the app. After publishing the new package and
checksum, it removes superseded Debian packages for the same architecture and
channel from the selected output directory. A package already present under the
same name is preserved. Use `--output` to select another destination and `--binary`
to select the native executable you just built from this checkout.

```sh
python3 scripts/ulanzi.py deb --binary target/x86_64-unknown-linux-gnu/release/ulanzi-dock-vibeware --output artifacts
```

Install `dpkg-dev` before packaging. The package carries
the controller, configurator launcher, original icon, project license, artwork
credits, font licenses and locked dependency notices. Shared-library dependencies
come from `dpkg-shlibdeps`; dynamically loaded desktop libraries are listed too.
A local package targets the libraries on its build host. Use Ubuntu 24.04 for
the x64 distribution baseline. The command also accepts native ARM64 hosts.
ARM64 Linux and other dock models remain unverified.

Install the requested package with APT:

```sh
sudo apt install /absolute/path/ulanzi-dock-vibeware_0.4.0_amd64.deb
```

Reconnect the D200H after installation so its restricted `uaccess` rule applies.
Only the active local desktop session receives access. The package does not grant
world-writable HID access or run the controller as root. Open UlanziDeck from the
application menu to start the controller service and open settings. Closing
settings leaves the controller running. `ulanzideck configure` opens only the
settings editor; `ulanzideck run` starts a controller in the current terminal.
The installed user service is enabled only after an explicit startup request:

```sh
ulanzideck startup --enable
ulanzideck startup
ulanzideck startup --disable
```

Enabling starts the controller at the next graphical sign-in. Disabling removes
automatic startup and leaves a running controller unchanged. The service retries
failed controller processes and keeps waiting for an absent dock. To stop it now,
use `systemctl --user stop ulanzideck-controller.service`. Settings are stored in
`$XDG_CONFIG_HOME/ulanzideck` (normally `~/.config/ulanzideck`). An explicit
`--config` selects another profile. Removing the package leaves user settings.
The installed launcher records controller and configurator errors in
`$XDG_STATE_HOME/ulanzideck/logs` (normally `~/.local/state/ulanzideck/logs`),
including panic backtraces. Each launch gets its own private log file.
The configurator edits settings without opening the dock; `ulanzideck run`
starts the controller, waits for the D200H and reconnects after USB errors.

## Publish only when requested

Publishing needs my explicit request. Source changes follow their normal review process. Documentation-only delivery follows `AGENTS.md`.

Public versions increase by minor number. Update `Cargo.toml` and its matching
entry in `Cargo.lock`. Use a `v<version>-stable` tag pointing to the source
commit on `main`.

Build, sign and package only the approved targets on the authorized local
machines. Run approved tests locally. Upload the finished packages and their
checksums to a GitHub draft with the approved notes, then verify the attachments
before publishing. Keep the current published release and remove superseded
releases after the owner approves their removal and the new downloads are available.

See [platform coverage](PLATFORMS.md) for supported features and device limitations.

## WinGet

`UmbertoGiacobbi.UlanziDeck` is a proposed package ID, not a confirmed listing. For an authorized submission, use the actual release links and checksums for the two Windows ZIPs. Set `InstallerType: zip`, `NestedInstallerType: portable`, executable `ulanzi-dock-vibeware.exe` and command alias `ulanzi-dock-vibeware`.

Keep the launcher and notices beside the executable. Validate manifests with `winget validate --manifest <manifest-directory>` before submitting them to [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs). The install command becomes available only after acceptance and indexing. WinGet does not configure sign-in startup.

