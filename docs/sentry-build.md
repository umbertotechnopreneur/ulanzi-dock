# Sentry build configuration

Sentry destinations are not stored in this repository. On Windows, Cargo reads the current user's generic credential `VibeWare/Production/Sentry/ulanzideck` or the `ULANZIDECK_SENTRY_DSN` process environment variable. The credential belongs to that Windows account on that PC. On Linux or another runner, provide the variable from an approved local secret store. Do not commit its value or put it on a command line.

Cargo writes the generated Rust constant only in its ignored `OUT_DIR`. The value can still be extracted from a distributed executable. The build stops if no destination is configured; set `VIBEWARE_ERROR_REPORTING=off` only when deliberately building without reporting. The same setting disables reporting at runtime. After rotating a credential, change `SENTRY_CONFIG_REVISION` or clean the relevant Cargo build output to make Cargo regenerate the constant.
