<!-- VBWR B

Project: UlanziDeck
Repository: https://github.com/umbertotechnopreneur/ulanzi-dock-vibeware
Creator: Umberto Giacobbi | https://umbertogiacobbi.biz

VibeWare: Human intent, AI execution, and plenty of tokens
Manifesto: https://umbertogiacobbi.biz/vibeware/manifesto


Copyright (c) 2026 Umberto Giacobbi
SPDX-License-Identifier: MIT
License: MIT - see LICENSE
Required by the MIT License: retain the copyright and permission notice in all copies or substantial portions of the Software.

VBWR E -->

# Working on this project

<!-- vibe-workspace:common:start -->
## Shared engineering rules

- Use English for source, documentation and Git history. Reply in the owner's preferred language. Keep changes focused and preserve unrelated work.
- Keep `main` and `dev` as the permanent branches. Use a temporary branch for changes to `dev` and squash it after review. Promote `dev` to `main` through a pull request that preserves ancestry. Remove temporary branches after verifying integration. Preserve work already on either permanent branch.
- Require a pull request for `main` where GitHub supports it. Use zero required reviewer approvals and retain the owner's administrator bypass. Protect `main` and `dev` from force pushes and deletion. Respect required checks and unresolved conversations. Obtain explicit owner authorization for Git delivery.
- Start or rerun remote CI/CD only when the owner explicitly requests that run. Use `workflow_dispatch` as the only entry event. Reusable workflows may run as part of an explicitly dispatched workflow. Pushes, pull requests, tags, releases, schedules, and ordinary project scripts must never launch CI/CD.
- Use the smallest requested build scope. Select the project, platform, architecture, and configuration where applicable. Use Debug for local development by default. All-target builds, release publication, and Store packaging require an explicit request.
- Run builds and tests only with explicit owner authorization, and report what was actually verified. Safe local policy and syntax inspection may verify configuration changes without building or running workflows.
- Keep artifact retention scoped to the relevant channel and target. Preserve the previous successful set until the replacement is complete. Keep package provenance and checksums where applicable. Published release assets require separate authorization to remove.
- Keep private business notes, credentials, machine paths, logs and generated output out of Git. Keep temporary output in the project's ignored artifacts directory and remove task-owned intermediates when done.
- Keep open work in `.github/tasks/todo.md`, reusable lessons in `lessons.md`, durable technical decisions in `memory.md`, and the latest completed activity in `done.md`. Keep records concise and link to their source instead of duplicating it.
- Use one public launcher under `scripts/` for the interactive menu and direct commands. Preserve existing automation and keep support files internal.
- Use the solution root's ignored `artifacts/` for all generated builds, packages, logs and intermediates. Scope temporary files to `artifacts/tmp/` and clean each run's scratch data on success and failure. Keep project scratch out of AppData, home directories and system temp.
- Prefer the newest compatible shared tools and package caches. Use WiX 5 for Windows installers. Recreate missing inputs after cleanup from trusted sources, validating downloads and keeping build-only copies under `artifacts/`.
- Keep only the latest successful development set per product, platform, architecture and required channel. Stage replacements separately and retain the previous set until success. Preserve published assets and unrelated files.
<!-- vibe-workspace:common:end -->


## Keep it simple

- Talk to me in Italian. Write repository docs in English.
- Use short sentences and normal words. Explain what someone needs to do. Skip repeated warnings, formal labels and image hashes in everyday docs.
- Document current behavior and instructions. Keep only the latest build status. Do not add historical validation reports, CI run logs, commit hashes or PR numbers to guides. Keep any release history in one changelog. Preserve required dependency-import records.
- Support only the current settings and startup formats. Do not add migrations or fallback behavior for older versions. Keep backups, atomic writes and device safety checks.
- Write public copy as me: Umberto Giacobbi. Use "I", not "we". This is my weekend project. VibeWare is my initiative, not the app's author or publisher.
- Keep my name, the original logo and MIT notices. See [branding](docs/BRANDING.md).
- Do not copy code or art from the AGPL D200 project. Credit protocol references.

## Ask before tests and releases

- Do not run software tests, diagnostics or dock trials unless I explicitly authorize that specific check. Earlier permission is not permission for a new run.
- Do not start vendor software, change drivers or flash firmware without asking and arranging for me to watch the device.
- Publish a GitHub release only when I ask for that release. A commit, push or tag is not permission. Keep release runs manual and drafts for my review.
- Say what was actually checked. A build is not a device test; a USB write is not proof that the screen changed.
- I own and have tested only a D200H. Other models are unverified. Invite their owners to try the source and report the result. Some features remain untested even on my D200H.

## Keep the controls working

- Keep ten pages in this order: Windows / media, Utility, Codex, VS Code, Spotify, Word, PowerPoint, Excel, OBS Creator, Themes. Keep thirteen themes and both pressed/released images.
- NEXT PAGE stays at physical index 4. It skips disabled pages and the page index.
- The wide display at index 13 opens the page index from every page, even an inactive one. Pause automatic page switching while the index is open. Index choices open enabled pages directly.
- Themes stays last and offers the twelve themes other than the active one.
- At brightness 0/100, disable the corresponding minus/plus key and show UNAVAILABLE.
- Build inactive images with the existing renderer. Do not add separate disabled PNG sets.
- Sign local Windows executables and installers with Umberto Giacobbi's official personal Certum certificate. Stop when the certificate or SimplySign key is unavailable. Keep Microsoft Store identity and signing separate.
- With app detection on, use foreground executable names to select pages and disable inactive actions. Do not read window titles or global keyboard input.
- Page checkboxes save each page's enabled flag without deleting shortcuts. With detection off, enabled pages work without inactive overlays or automatic switching.
- Inject only configured shortcuts, after a D200H consumer-interface button release. Never capture global keyboard input.
- Keep the Rust controller portable. Windows x64 and ARM64 are the first distribution targets; report builds and physical checks separately.

## Local build layout

Run `pwsh -NoProfile -File ./scripts/ulanzi.ps1` from this checkout for the menu. Use direct commands for automation.
