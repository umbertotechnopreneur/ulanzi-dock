# Copyright (c) 2026 Umberto Giacobbi. SPDX-License-Identifier: MIT
# Adapt UlanziDeck packaging to the common Italian MSI transform generator.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$MsiPath,
    [Parameter(Mandatory)][string]$WixUiExtensionPath,
    [Parameter(Mandatory)][string]$WorkDirectory
)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'packaging/Add-VibeWareItalianMsiTransform.ps1') `
    -MsiPath $MsiPath -WixUiExtensionPath $WixUiExtensionPath -WorkDirectory $WorkDirectory -Product UlanziDeck