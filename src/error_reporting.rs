/* VBWR B
 *
 * Project: UlanziDeck
 * Creator: Umberto Giacobbi | https://umbertogiacobbi.biz
 * Manifesto: https://umbertogiacobbi.biz/vibeware/manifesto
 * Modified with AI: OpenAI Codex; optional sanitized Sentry error reporting.
 * Human guidance: Umberto Giacobbi requested Windows and Linux Sentry coverage.
 * Copyright (c) 2026 Umberto Giacobbi
 * SPDX-License-Identifier: MIT
 *
 * VBWR E */

//! Reports panics without forwarding device data or arbitrary error text.

use serde_json::json;
use std::io::{self, Write};
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};

include!(concat!(env!("OUT_DIR"), "/sentry_config.rs"));

static REPORTED: AtomicBool = AtomicBool::new(false);

/// A controller panic that causes the application to exit.
#[derive(Debug)]
pub(crate) struct ControllerPanic;

impl std::fmt::Display for ControllerPanic {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.write_str("The controller thread panicked.")
    }
}

impl std::error::Error for ControllerPanic {}

/// Reports a panic only once it is known to terminate the process.
pub(crate) fn report_terminal_panic() {
    if !REPORTED.swap(true, Ordering::Relaxed) {
        report("process.panic", true);
    }
}

/// Retains the local panic hook and reports immediately only for abort builds.
pub(crate) fn install_panic_hook() {
    let previous = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        if cfg!(panic = "abort") {
            report_terminal_panic();
        }
        previous(info);
    }));
}

fn report(operation: &'static str, fatal: bool) {
    let disabled = std::env::var("VIBEWARE_ERROR_REPORTING")
        .is_ok_and(|value| value.eq_ignore_ascii_case("off"));
    if disabled || !cfg!(any(target_os = "windows", target_os = "linux")) {
        return;
    }
    let Some((key, host, project)) = endpoint(DEFAULT_DSN) else { return };
    let _ = send(key, host, project, operation, fatal);
}

/// Accepts HTTPS DSNs for Sentry Cloud ingestion hosts only.
fn endpoint(dsn: &str) -> Option<(&str, &str, &str)> {
    let (key, address) = dsn.strip_prefix("https://")?.split_once('@')?;
    let (host, project) = address.split_once('/')?;
    let (organization, ingest) = host.split_once(".ingest")?;
    let organization = organization.strip_prefix('o')?;
    let region = ingest.strip_suffix(".sentry.io")?;
    if !region.is_empty() {
        let region = region.strip_prefix('.')?;
        if region.is_empty() || !region.bytes().all(|byte| byte.is_ascii_lowercase()) {
            return None;
        }
    }
    if key.len() != 32 || !key.bytes().all(|byte| byte.is_ascii_hexdigit())
        || organization.is_empty() || !organization.bytes().all(|byte| byte.is_ascii_digit())
        || project.is_empty() || !project.bytes().all(|byte| byte.is_ascii_digit())
    {
        return None;
    }
    Some((key, host, project))
}

/// Delivers a bounded HTTPS request using the same system curl as the portrait downloader.
fn send(key: &str, host: &str, project: &str, operation: &str, fatal: bool) -> io::Result<()> {
    let executable = if cfg!(windows) {
        let Some(root) = std::env::var_os("SystemRoot") else { return Ok(()) };
        PathBuf::from(root).join("System32/curl.exe")
    } else {
        PathBuf::from("/usr/bin/curl")
    };
    let payload = json!({
        "timestamp": chrono::Utc::now().to_rfc3339(),
        "platform": "native",
        "environment": std::env::consts::OS,
        "release": concat!("ulanzideck@", env!("CARGO_PKG_VERSION")),
        "level": if fatal { "fatal" } else { "error" },
        "exception": {"values": [{
            "type": if fatal { "Panic" } else { "OperationError" },
            "mechanism": {"type": operation, "handled": !fatal},
        }]},
        "fingerprint": ["ulanzideck", operation],
    });
    let envelope = format!("{{}}\n{{\"type\":\"event\"}}\n{payload}");
    // The project key and envelope travel through stdin, with no secret in the process arguments.
    let config = format!(
        "url = \"https://{host}/api/{project}/envelope/\"\n\
         header = \"Content-Type: application/x-sentry-envelope\"\n\
         header = \"X-Sentry-Auth: Sentry sentry_version=7, sentry_key={key}\"\n\
         data-binary = {}\n",
        json!(envelope),
    );
    let mut command = Command::new(executable);
    command.args(["--disable", "--fail", "--silent", "--proto", "=https", "--max-time", "3", "--config", "-"])
        .stdin(Stdio::piped()).stdout(Stdio::null()).stderr(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        use windows_sys::Win32::System::Threading::CREATE_NO_WINDOW;
        command.creation_flags(CREATE_NO_WINDOW);
    }
    let mut child = command.spawn()?;
    let result = child.stdin.take().map(|mut input| input.write_all(config.as_bytes()));
    let status = child.wait()?;
    if let Some(result) = result { result?; }
    if !status.success() { return Err(io::Error::other("Sentry transport failed")); }
    Ok(())
}

