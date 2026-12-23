"""Author UlanziDeck's per-user Windows Installer package."""

import argparse
from pathlib import Path
import sys
import uuid
import xml.etree.ElementTree as ET


REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / 'scripts/packaging'))
from vibeware_msi import WIX, add_installer_ui
from wix_payload import app_tree


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('version')
    parser.add_argument('payload', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()

    launcher = 'ulanzi-dock-launcher.exe'
    registry = r'Software\VibeWare\UlanziDeck\Installer'
    tree = app_tree(
        args.payload.resolve(), name='UlanziDeck',
        version=args.version, namespace=uuid.UUID('09430490-a652-40d0-b9b9-1a400a78c488'),
        executable=launcher, registry=registry, app_id='biz.umbertogiacobbi.UlanziDeck',
        minimum_build=17763, requirement='UlanziDeck requires 64-bit Windows 10 version 1809 or newer.',
        description='Controller for the Ulanzi D200H')

    root = tree.getroot()
    package = root.find(WIX + 'Package')
    # The app creates writable settings beside the executables. They never enter the MSI.
    upgrade = package.find(WIX + 'MajorUpgrade')
    upgrade.set('AllowSameVersionUpgrades', 'yes')
    upgrade.set('Schedule', 'afterInstallInitialize')

    add_installer_ui(
        root, payload=args.payload, executable=launcher, output=args.output,
        home_url='https://umbertogiacobbi.biz/ulanzideck/',
        logo=Path(__file__).resolve().parents[1] / 'assets/icons/ulanzi-dock.ico',
        runtime_type=None, show_completion=True)
    ET.indent(root)
    ET.ElementTree(root).write(args.output, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    main()
