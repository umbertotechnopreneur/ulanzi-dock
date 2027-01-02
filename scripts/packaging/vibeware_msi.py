"""Attach the common VibeWare UI and .NET prerequisite to an authored WiX MSI."""

import argparse
import copy
import json
from pathlib import Path
import re
import struct
import subprocess
import xml.etree.ElementTree as ET


WIX = "{http://wixtoolset.org/schemas/v4/wxs}"
NETFX = "http://wixtoolset.org/schemas/v4/wxs/netfx"
CONTACT = "https://umbertogiacobbi.biz/contacts/"
RUNTIME_FILES = {
    "coreclr.dll", "clrjit.dll", "hostfxr.dll", "hostpolicy.dll", "system.private.corelib.dll",
    "presentationcore.dll", "presentationframework.dll", "wpfgfx_cor3.dll", "system.windows.forms.dll",
}
RUNTIME_NAMES = {"core": "Microsoft.NETCore.App", "desktop": "Microsoft.WindowsDesktop.App"}
ARCHITECTURES = {"x64": "X64", "arm64": "A64"}
RUNTIMES = {
    "core": ("Microsoft.NETCore.App", "Microsoft .NET Runtime"),
    "desktop": ("Microsoft.WindowsDesktop.App", "Microsoft .NET Desktop Runtime"),
}


def write_setup_icon(logo, output):
    """Embed the available ICO frame closest to 128 pixels, preferring larger frames."""
    source = logo.read_bytes()
    header = struct.Struct("<HHH")
    directory = struct.Struct("<BBBBHHII")
    reserved, icon_type, count = header.unpack_from(source)
    directory_end = header.size + count * directory.size
    if (reserved, icon_type) != (0, 1) or directory_end > len(source):
        raise ValueError(f"Invalid ICO directory: {logo}")
    frames = []
    for entry in directory.iter_unpack(source[header.size:directory_end]):
        length, offset = entry[-2:]
        if length and directory_end <= offset <= len(source) - length:
            width, height = (value or 256 for value in entry[:2])
            frames.append((width, height, entry))
    if not frames:
        raise ValueError(f"No valid icon frame in {logo}")
    width, height, entry = min(frames, key=lambda frame: (
        min(frame[:2]) < 128, abs(min(frame[:2]) - 128), -frame[2][5]))
    length, offset = entry[-2:]
    with output.open("xb") as icon:
        icon.write(header.pack(0, 1, 1))
        icon.write(directory.pack(*entry[:-1], header.size + directory.size))
        icon.write(source[offset:offset + length])


def write_setup_banner(output, product_name, icon, cards=False, body=False, notice=False):
    """Draw the original application icon onto the high-density header."""
    arguments = [
        "pwsh", "-NoProfile", "-NonInteractive", "-File",
        str(Path(__file__).with_name("New-VibeWareMsiBanner.ps1")),
        "-IconPath", str(icon), "-OutputPath", str(output),
        "-ProductName", product_name,
    ]
    if cards:
        arguments.append("-Cards")
    if body:
        arguments.append("-Body")
    if notice:
        arguments.append("-Notice")
    subprocess.run(arguments, check=True)


def make_wide_installer_dialogs(ui):
    """Use a landscape layout consistently for product-specific dialogs."""
    ET.SubElement(ui, WIX + "TextStyle", Id="SetupSection", FaceName="Segoe UI", Size="13", Bold="yes")
    ET.SubElement(ui, WIX + "TextStyle", Id="SetupNotice", FaceName="Segoe UI", Size="11", Bold="yes")
    for dialog in ui.findall(WIX + "Dialog"):
        name = dialog.get("Id", "")
        if not name.startswith("VibeWare"):
            continue
        dialog.set("Width", "450")
        dialog.set("Height", "250")
        footer_top = 185 if name in ("VibeWareMissingRuntime", "VibeWareInstalled") else 213
        for control in dialog.findall(WIX + "Control"):
            control_id = control.get("Id", "")
            if control_id == "Banner":
                control.set("Width", "450")
                control.set("TabSkip", "no")
            elif control_id == "Divider":
                control.set("Width", "450")
                control.set("Y", str(footer_top))
            elif control_id == "Launch":
                control.attrib.update(X="18", Y="193", Width="310", Height="21")
            elif control_id == "ProductLink":
                control.set("Width", "215")
                control.set("Y", "225")
            elif control.get("Type") == "PushButton" and int(control.get("X", "0")) >= 200:
                control.set("X", str(int(control.get("X")) + 80))
                if int(control.get("Y", "0")) >= 230:
                    control.set("Y", "220")
            elif control.get("X") == "18" and control.get("Width") == "334":
                control.set("Width", "414")

        body = ET.Element(WIX + "Control", Id="BodyBackground", Type="Bitmap", X="0", Y="73",
                          Width="450", Height=str(footer_top - 73), TabSkip="no",
                          Text=("VibeWareMaintenanceCards" if name == "VibeWareMaintenance" else
                                "VibeWareRuntimeNotice" if name == "VibeWareMissingRuntime" else "VibeWareBody"))
        dialog.insert(1, body)
        for control in dialog.findall(WIX + "Control"):
            if control.get("Type") == "Text":
                control.set("Transparent", "yes")

        if name == "VibeWareReady":
            dialog.find(f"{WIX}Control[@Id='Welcome']").attrib.update(
                X="24", Text="{\\SetupSection}Ready to install [ProductName]")
            dialog.find(f"{WIX}Control[@Id='Explanation']").attrib.update(X="24", Y="124")
        elif name == "VibeWareMaintenance":
            dialog.set("Title", "[VibeWareManageTitle]")
            positions = {
                "RepairTitle": ("58", "104", "145", "20"),
                "RepairHelp": ("58", "126", "145", "30"),
                "Repair": ("58", "158", "88", "23"),
                "RemoveTitle": ("272", "104", "145", "20"),
                "RemoveHelp": ("272", "126", "145", "30"),
                "Remove": ("272", "158", "88", "23"),
            }
            for control_id, (x, y, width, height) in positions.items():
                control = dialog.find(f"{WIX}Control[@Id='{control_id}']")
                if control is not None:
                    control.attrib.update(X=x, Y=y, Width=width, Height=height)
                    if control_id.endswith("Title"):
                        control.set("Text", control.get("Text").replace("VibeWareInstallerHeading", "SetupSection"))
            # MSI gives initial focus to the first active control in tab order.
            cancel = dialog.find(f"{WIX}Control[@Id='Cancel']")
            dialog.remove(cancel)
            dialog.insert(2, cancel)
        elif name == "VibeWareMissingRuntime":
            for control_id in ("Runtime", "RuntimeMissing", "RuntimeCheckFailed", "RuntimeCheckHelp",
                               "PlatformUnsupported", "PlatformHelp"):
                control = dialog.find(f"{WIX}Control[@Id='{control_id}']")
                if control is not None:
                    title = control_id in ("Runtime", "RuntimeCheckFailed", "PlatformUnsupported")
                    control.attrib.update(X="78", Width="343", Y="102" if title else "129",
                                          Height="27" if title else "33")
                    if title:
                        control.set("Text", "{\\SetupNotice}" + control.get("Text").replace("{\\VibeWareInstallerFont}", ""))


def add_maintenance_confirmations(ui):
    """Keep the native MSI events, but show the operation before committing it."""
    template = ui.find(f"{WIX}Dialog[@Id='VibeWareConfirm']")
    ui.remove(template)
    for operation, verb, question, help_text, actions in (
        ("Repair", "Repair", "Repair [ProductName]?", "This restores missing or damaged app files.",
         [("ReinstallMode", "ecmus"), ("Reinstall", "All")]),
        ("Remove", "Uninstall", "Uninstall [ProductName]?", "This removes the app from this PC.",
         [("Remove", "All")]),
    ):
        dialog = copy.deepcopy(template)
        dialog.set("Id", "VibeWareConfirm" + operation)
        dialog.find(f"{WIX}Control[@Id='Question']").set("Text", "{\\SetupSection}" + question)
        dialog.find(f"{WIX}Control[@Id='Explanation']").set("Text", help_text)
        confirm = dialog.find(f"{WIX}Control[@Id='Confirm']")
        confirm.attrib.update(Id=operation, Text=verb)
        for order, (event, value) in enumerate(actions, 1):
            ET.SubElement(confirm, WIX + "Publish", Event=event, Value=value,
                          Condition="OutOfDiskSpace <> 1", Order=str(order))
        ui.append(dialog)


def add_exit_dialogs(ui):
    """Use the same header and navigation for cancellation and failure."""
    sequence = ui.find(WIX + "InstallUISequence")
    ready = ui.find(f"{WIX}Dialog[@Id='VibeWareReady']")
    for name, status, title, message in (
        ("VibeWareCancelled", "cancel", "Operation cancelled", "You can reopen this installer whenever you are ready."),
        ("VibeWareFailed", "error", "Operation failed", "Close the app and try again. If the problem persists, contact support."),
    ):
        dialog = copy.deepcopy(ready)
        dialog.set("Id", name)
        for control_id in ("Cancel", "Welcome"):
            dialog.remove(dialog.find(f"{WIX}Control[@Id='{control_id}']"))
        dialog.find(f"{WIX}Control[@Id='Heading']").set("Text", "{\\VibeWareInstallerHeading}" + title)
        dialog.find(f"{WIX}Control[@Id='Explanation']").attrib.update(Y="110", Text=message)
        close = dialog.find(f"{WIX}Control[@Id='Proceed']")
        close.attrib.update(Id="Close", X="282", Text="Close", Cancel="yes")
        ui.append(dialog)
        ET.SubElement(sequence, WIX + "Show", Dialog=name, OnExit=status, Condition="UILevel = 5")


def localize_installer_controls(ui, package, product_name):
    """Show Italian controls for Italian user interfaces and English otherwise."""
    translations = {
        "VibeWareReady": {"Heading": "{\\VibeWareInstallerHeading}Installa [ProductName]",
                          "Welcome": "{\\SetupSection}È tutto pronto per installare [ProductName]",
                          "Explanation": "Il programma installerà [ProductName] per il tuo account Windows.",
                          "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
                          "Proceed": "Installa", "Cancel": "Annulla"},
        "VibeWareMaintenance": {"Heading": "{\\VibeWareInstallerHeading}Gestisci [ProductName]",
                                "RepairTitle": "{\\SetupSection}Ripara",
                                "RepairHelp": "Ripristina i file dell'app mancanti o danneggiati.",
                                "Repair": "Ripara", "RemoveTitle": "{\\SetupSection}Disinstalla",
                                "RemoveHelp": "Rimuove l’app da questo PC.",
                                "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
                                "Remove": "Disinstalla", "Cancel": "Annulla"},
        "VibeWareConfirmRepair": {"Heading": "{\\VibeWareInstallerHeading}Gestisci [ProductName]",
                                  "Question": "{\\SetupSection}Vuoi riparare [ProductName]?",
                                  "Explanation": "Verranno ripristinati i file mancanti o danneggiati dell’app.",
                                  "Back": "Indietro", "Repair": "Ripara", "Cancel": "Annulla"},
        "VibeWareConfirmRemove": {"Heading": "{\\VibeWareInstallerHeading}Gestisci [ProductName]",
                                  "Question": "{\\SetupSection}Vuoi disinstallare [ProductName]?",
                                  "Explanation": "L’app verrà rimossa da questo PC.",
                                  "Back": "Indietro", "Remove": "Disinstalla", "Cancel": "Annulla"},
        "VibeWareCancelled": {"Heading": "{\\VibeWareInstallerHeading}Operazione annullata",
                              "Explanation": "Puoi riaprire il programma di installazione quando vuoi.",
                              "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
                              "Close": "Chiudi"},
        "VibeWareFailed": {"Heading": "{\\VibeWareInstallerHeading}Operazione non riuscita",
                           "Explanation": "Chiudi l’app e riprova. Se il problema continua, chiedi assistenza.",
                           "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
                           "Close": "Chiudi"},
        "VibeWareProgress": {"Heading": "{\\VibeWareInstallerHeading}Installazione in corso",
                             "Status": "Preparazione in corso…",
                             "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
                             "Cancel": "Annulla"},
        "VibeWareMissingRuntime": {
            "Heading": "{\\VibeWareInstallerHeading}Installa [ProductName]",
            "Runtime": "{\\SetupNotice}Serve un componente Microsoft (.NET 10)",
            "RuntimeMissing": "Scaricalo e installalo, poi riapri questo programma.",
            "RuntimeCheckFailed": "{\\SetupNotice}Verifica dei componenti Microsoft non riuscita",
            "RuntimeCheckHelp": "Riprova. Se il problema continua, chiedi assistenza.",
            "PlatformUnsupported": "{\\SetupNotice}Questo pacchetto non è compatibile con il tuo PC.",
            "PlatformHelp": "Scarica la versione adatta al tuo computer e riprova.",
            "ProductLink": '<a href="[ARPURLINFOABOUT]">Visita la pagina ufficiale di [ProductName]</a>',
            "Close": "Chiudi"},
        "VibeWareInstalled": {"Heading": "{\\VibeWareInstallerHeading}Operazione completata",
                              "Result": "[ProductName] è stato installato con successo.",
                              "Maintained": "[ProductName] è pronto per l’uso.",
                              "Removed": "[ProductName] è stato rimosso da questo PC.",
                              "SupportWebsite": '<a href="[ARPURLINFOABOUT]">Visita il sito per assistenza e supporto</a>',
                              "Launch": "Apri il programma", "Finish": "Fine"},
    }
    italian_taglines = {
        "VoiceDucker": "Abbassa il volume durante le conversazioni",
        "UlanziDeck": "Configura i pulsanti del tuo controller",
        "HoldMyTimezone": "Organizzati tra fusi orari",
    }
    english_taglines = {
        "VoiceDucker": "Lower audio while someone is speaking",
        "UlanziDeck": "Configure your controller buttons",
        "HoldMyTimezone": "Plan across time zones",
    }
    button_labels = {}
    for dialog in ui.findall(WIX + "Dialog"):
        strings = translations.get(dialog.get("Id"), {})
        details = dialog.find(f"{WIX}Control[@Id='Details']")
        if details is not None and product_name in italian_taglines:
            details.set("Text", english_taglines[product_name])
            strings["Details"] = italian_taglines[product_name]
        for control in list(dialog.findall(WIX + "Control")):
            translated = strings.get(control.get("Id"))
            # MSI CheckBox rows are keyed by property, so a translated copy of
            # the same check box cannot coexist in a single MSI database.
            if translated is None or control.get("Type") == "CheckBox":
                continue
            # Dialog.Control_Default and Control_Cancel can each target just one
            # control. Localize its caption without creating hidden duplicates.
            if control.get("Type") == "PushButton":
                key = "VibeWareButton" + control.get("Id")
                button_labels[key] = (translated, control.get("Text"))
                control.set("Text", f"[{key}]")
                continue
            italian = copy.deepcopy(control)
            italian.set("Id", control.get("Id") + "Italian")
            italian.set("Text", translated)
            existing = control.get("ShowCondition")
            control.set("Hidden", "yes")
            italian.set("Hidden", "yes")
            control.set("ShowCondition", f"({existing}) AND UserLanguageID <> 1040" if existing else "UserLanguageID <> 1040")
            italian.set("ShowCondition", f"({existing}) AND UserLanguageID = 1040" if existing else "UserLanguageID = 1040")
            dialog.append(italian)
    for key, (italian, english) in button_labels.items():
        ET.SubElement(package, WIX + "Property", Id=key, Value=italian)
        ET.SubElement(package, WIX + "SetProperty", Id=key, Value=english,
                      Before="LaunchConditions", Sequence="ui", Condition="UserLanguageID <> 1040")


def read_runtime(payload, executable, architecture, runtime_type="core"):
    """Validate a framework-dependent publish and return the minimum .NET version."""
    app = payload / executable
    options = json.loads(app.with_suffix(".runtimeconfig.json").read_text(encoding="utf-8-sig"))["runtimeOptions"]
    expected = RUNTIME_NAMES[runtime_type]
    frameworks = options.get("frameworks", [])
    if "framework" in options:
        if "frameworks" in options:
            raise ValueError(f"{app.name} declares conflicting runtime configuration fields.")
        frameworks = [options["framework"]]
    names = {f["name"] for f in frameworks}
    versions = [f["version"] for f in frameworks]
    if (not re.fullmatch(r"net10\.[0-9]+", str(options.get("tfm", ""))) or expected not in names
            or names - {expected, RUNTIME_NAMES["core"]} or len(names) != len(frameworks)
            or not all(version == "10.0.0" for version in versions)
            or "includedFrameworks" in options
            or options.get("rollForward", "Minor") not in ("Minor", "LatestMinor")
            or options.get("applyPatches", True) is not True):
        raise ValueError(f"{app.name} requires a framework-dependent {expected} 10 publish.")

    for file in payload.rglob("*"):
        if file.name.casefold() in RUNTIME_FILES:
            raise ValueError(f"{app.name} cannot include shared runtime file {file.relative_to(payload)}.")
    dependencies = json.loads(app.with_suffix(".deps.json").read_text(encoding="utf-8-sig"))
    if not dependencies["runtimeTarget"]["name"].endswith(f"/win-{architecture}"):
        raise ValueError(f"{app.name} requires a Windows {architecture} publish.")
    for library in dependencies.get("libraries", {}):
        if library.casefold().startswith(("runtimepack.microsoft.netcore.app.", "runtimepack.microsoft.windowsdesktop.app.")):
            raise ValueError(f"{app.name} declares a bundled runtime pack: {library}")
    return max(versions, key=lambda version: tuple(map(int, version.split("."))))


def add_startup_cleanup(package, exe_file, prefix=""):
    """Let the installed widget remove only its own Run entry on a full uninstall."""
    action = prefix + "RemoveUserStartup"
    ET.SubElement(package, WIX + "CustomAction", Id=action, FileRef=exe_file,
                  ExeCommand="--remove-windows-startup", Execute="deferred", Impersonate="yes", Return="ignore")
    sequence = package.find(WIX + "InstallExecuteSequence")
    if sequence is None:
        sequence = ET.SubElement(package, WIX + "InstallExecuteSequence")
    ET.SubElement(sequence, WIX + "Custom", Action=action, Before="RemoveFiles",
                  Condition='REMOVE="ALL" AND NOT UPGRADINGPRODUCTCODE')


def add_installer_ui(root, *, payload, executable, output, home_url, logo, architecture="x64",
                     runtime_type="core", show_completion=False):
    """Add common dialogs and metadata, with a NetFx check for .NET apps."""
    package = root.find(WIX + "Package")
    scope = "Per-machine installation" if package.get("Scope") == "perMachine" else "Per-user installation"
    properties = {
        "VibeWareInstallScope": scope,
        "ARPURLINFOABOUT": home_url,
        "ARPHELPLINK": CONTACT,
        "VibeWareWindowTitle": f"Installazione di {package.get('Name', '')}",
        "VibeWareManageTitle": f"Gestione di {package.get('Name', '')}",
    }
    if runtime_type is not None:
        version = read_runtime(Path(payload), executable, architecture, runtime_type)
        runtime_name = RUNTIMES[runtime_type][1]
        display_version = "10.0" if version == "10.0.0" else version
        properties["VibeWareRuntimeDescription"] = f"{runtime_name} {display_version} ({architecture})"
        ET.register_namespace("netfx", NETFX)
        ET.SubElement(package, f"{{{NETFX}}}DotNetCompatibilityCheck",
                      Property="VibeWareDotNetResult", Platform=architecture, RuntimeType=runtime_type,
                      RollForward="latestMinor", Version=version)
        action = f"override Wix4NetFxDotNetCompatibilityCheck_{ARCHITECTURES[architecture]}"
        for name, condition in (("InstallUISequence", "UILevel = 5 AND NOT Installed"),
                                ("InstallExecuteSequence", "NOT Installed")):
            sequence = package.find(WIX + name)
            if sequence is None:
                sequence = ET.SubElement(package, WIX + name)
            ET.SubElement(sequence, WIX + "Custom", Action=action, Before="LaunchConditions", Condition=condition)

    for name, value in properties.items():
        prop = package.find(f"{WIX}Property[@Id='{name}']")
        if prop is None:
            prop = ET.SubElement(package, WIX + "Property", Id=name)
        prop.set("Value", value)

    ET.SubElement(package, WIX + "SetProperty", Id="VibeWareWindowTitle",
                  Value=f"Installation of {package.get('Name', '')}", Before="LaunchConditions",
                  Sequence="ui", Condition="UserLanguageID <> 1040")
    ET.SubElement(package, WIX + "SetProperty", Id="VibeWareManageTitle",
                  Value=f"Manage {package.get('Name', '')}", Before="LaunchConditions",
                  Sequence="ui", Condition="UserLanguageID <> 1040")

    ET.register_namespace("", WIX[1:-1])
    icon = Path(output).resolve().with_suffix(".setup.ico")
    write_setup_icon(Path(logo), icon)
    ET.SubElement(package, WIX + "Binary", Id="VibeWareSetupIcon", SourceFile=str(icon))
    banner = Path(output).resolve().with_suffix(".setup.bmp")
    write_setup_banner(banner, package.get("Name", ""), icon)
    ET.SubElement(package, WIX + "Binary", Id="VibeWareSetupBanner", SourceFile=str(banner))
    cards = Path(output).resolve().with_suffix(".cards.bmp")
    write_setup_banner(cards, package.get("Name", ""), icon, cards=True)
    ET.SubElement(package, WIX + "Binary", Id="VibeWareMaintenanceCards", SourceFile=str(cards))
    body = Path(output).resolve().with_suffix(".body.bmp")
    write_setup_banner(body, package.get("Name", ""), icon, body=True)
    ET.SubElement(package, WIX + "Binary", Id="VibeWareBody", SourceFile=str(body))
    notice = Path(output).resolve().with_suffix(".notice.bmp")
    write_setup_banner(notice, package.get("Name", ""), icon, notice=True)
    ET.SubElement(package, WIX + "Binary", Id="VibeWareRuntimeNotice", SourceFile=str(notice))
    ET.SubElement(package, WIX + "UIRef", Id="VibeWareInstallerUI")
    if show_completion:
        ET.SubElement(package, WIX + "Property", Id="VibeWareLaunchLabel", Value="Apri il programma")
        ET.SubElement(package, WIX + "SetProperty", Id="VibeWareLaunchLabel", Value="Launch the program",
                      Before="CostInitialize", Sequence="ui", Condition="UserLanguageID <> 1040")
        entry = (Path(payload) / executable).resolve()
        launch_files = [item for item in package.iter(WIX + "File")
                        if item.get("Source") and Path(item.get("Source")).resolve() == entry]
        if len(launch_files) != 1 or not launch_files[0].get("Id"):
            raise ValueError(f"Expected one installed executable for completion: {executable}")
        ET.SubElement(package, WIX + "Property", Id="VIBEWARE_START_ON_FINISH", Value="1")
        ET.SubElement(package, WIX + "CustomAction", Id="VibeWareStartApplication",
                      FileRef=launch_files[0].get("Id"), ExeCommand="", Execute="immediate",
                      Impersonate="yes", Return="asyncNoWait")
    dialogs = ET.parse(Path(__file__).with_name("VibeWareInstallerUI.wxs")).getroot()
    if runtime_type is None:
        fragment = dialogs.find(WIX + "Fragment")
        fragment.remove(fragment.find(f"{WIX}Property[@Id='VibeWareRuntimeDownload']"))
        fragment.remove(fragment.find(WIX + "CustomAction"))
        fragment.remove(fragment.find(WIX + "InstallExecuteSequence"))
        ui = fragment.find(WIX + "UI")
        ui.remove(ui.find(f"{WIX}Dialog[@Id='VibeWareMissingRuntime']"))
        sequence = ui.find(WIX + "InstallUISequence")
        sequence.remove(sequence.find(f"{WIX}Show[@Dialog='VibeWareMissingRuntime']"))

    else:
        fragment = dialogs.find(WIX + "Fragment")
        ui = fragment.find(WIX + "UI")
        missing_dialog = ui.find(f"{WIX}Dialog[@Id='VibeWareMissingRuntime']")
        missing_dialog.find(f"{WIX}Control[@Id='RuntimeLink']").attrib.update(
            X="18", Y="195", Width="415", Height="20")
    if not show_completion:
        ui = dialogs.find(f"{WIX}Fragment/{WIX}UI")
        ui.remove(ui.find(f"{WIX}Dialog[@Id='VibeWareInstalled']"))
        sequence = ui.find(WIX + "InstallUISequence")
        sequence.remove(sequence.find(f"{WIX}Show[@Dialog='VibeWareInstalled']"))

    # Use the same horizontal product header throughout the native MSI flow.
    ui = dialogs.find(f"{WIX}Fragment/{WIX}UI")
    for name in ("VibeWareProgress", "VibeWareMissingRuntime", "VibeWareInstalled"):
        dialog = ui.find(f"{WIX}Dialog[@Id='{name}']")
        if dialog is None:
            continue
        dialog.set("Height", "270")
        dialog.set("Title", "[VibeWareWindowTitle]")
        dialog.insert(0, ET.Element(WIX + "Control", Id="Banner", Type="Bitmap", X="0", Y="0",
                                    Width="370", Height="73", Text="VibeWareSetupBanner"))
        logo_control = dialog.find(f"{WIX}Control[@Id='Logo']")
        dialog.remove(logo_control)
        heading = dialog.find(f"{WIX}Control[@Id='Heading']")
        heading.attrib.update(X="78", Y="17", Width="270", Height="28", Transparent="yes")
        details = dialog.find(f"{WIX}Control[@Id='Details']")
        if details is not None:
            details.attrib.update(X="78", Y="47", Width="270", Height="18", Transparent="yes",
                                  Text="Version [ProductVersion] · [VibeWareInstallScope]")
        for control_id in ("Welcome", "RuntimeInstalled", "SupportLink"):
            control = dialog.find(f"{WIX}Control[@Id='{control_id}']")
            if control is not None:
                dialog.remove(control)
        positions = {
            "Runtime": ("18", "96", "334", "25"),
            "RuntimeMissing": ("18", "128", "334", "38"),
            "ProductLink": ("18", "245", "177", "18"),
            "Status": ("18", "105", "334", "24"),
            "Progress": ("18", "138", "334", "11"),
            "Divider": ("0", "233", "370", "0"),
            "Cancel": ("282", "240", "73", "23"),
            "Close": ("282", "240", "73", "23"),
            "Launch": ("18", "157", "334", "20"),
            "Finish": ("282", "240", "73", "23"),
        }
        for control_id, (x, y, width, height) in positions.items():
            control = dialog.find(f"{WIX}Control[@Id='{control_id}']")
            if control is not None:
                control.attrib.update(X=x, Y=y, Width=width, Height=height)
        link = dialog.find(f"{WIX}Control[@Id='ProductLink']")
        if link is not None:
            link.set("Text", '<a href="[ARPURLINFOABOUT]">Visit the official [ProductName] page</a>')
        if name == "VibeWareProgress":
            heading.set("Text", "{\\VibeWareInstallerHeading}Installing [ProductName]")
            runtime = dialog.find(f"{WIX}Control[@Id='Runtime']")
            if runtime is not None:
                dialog.remove(runtime)
        elif name == "VibeWareMissingRuntime":
            heading.set("Text", "{\\VibeWareInstallerHeading}Install [ProductName]")
        else:
            heading.set("Text", "{\\VibeWareInstallerHeading}Operation complete")
            ui.find(f"{WIX}InstallUISequence/{WIX}Show[@Dialog='VibeWareInstalled']").set("Condition", "UILevel = 5")
            launch = dialog.find(f"{WIX}Control[@Id='Launch']")
            if launch is not None:
                launch.attrib.update(Text="{\\VibeWareInstallerFont}[VibeWareLaunchLabel]",
                                     Hidden="yes", ShowCondition='NOT (REMOVE = "ALL")')
            for control_id, message, condition in (
                ("Result", "[ProductName] was installed successfully.", 'NOT Installed AND NOT (REMOVE = "ALL")'),
                ("Maintained", "[ProductName] is ready to use.", 'Installed AND NOT (REMOVE = "ALL")'),
                ("Removed", "[ProductName] was removed from this PC.", 'REMOVE = "ALL"'),
            ):
                ET.SubElement(dialog, WIX + "Control", Id=control_id, Type="Text",
                              X="18", Y="100", Width="414", Height="37", Text=message,
                              Hidden="yes", ShowCondition=condition)
            ET.SubElement(dialog, WIX + "Control", Id="SupportWebsite", Type="Hyperlink",
                          X="18", Y="225", Width="265", Height="18",
                          Text='<a href="[ARPURLINFOABOUT]">Visit the website for help and support</a>')
    add_maintenance_confirmations(ui)
    add_exit_dialogs(ui)
    make_wide_installer_dialogs(ui)
    localize_installer_controls(ui, package, package.get("Name", ""))
    root.extend(dialogs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify an external .NET 10 runtime in a Windows publish directory.")
    parser.add_argument("payload", type=Path)
    parser.add_argument("executable")
    parser.add_argument("architecture", choices=ARCHITECTURES)
    parser.add_argument("--runtime-type", choices=RUNTIME_NAMES, default="core")
    args = parser.parse_args()
    version = read_runtime(args.payload, args.executable, args.architecture, args.runtime_type)
    print(f"{args.executable} requires {RUNTIME_NAMES[args.runtime_type]} {version} ({args.architecture})")
