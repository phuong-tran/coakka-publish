# Security Policy

## Scope

This repository contains the public artifact surface for CoAkka:

- release manifests
- checksums
- release notes
- public artifact indexes
- published binary and package layout

If you believe you found a security issue in the published artifact surface or
release metadata, report it privately first.

## How To Report

Please do not open a public issue first for a suspected security problem.

Use the repository’s private security reporting flow when available. You can
also email [support@coakka.io](mailto:support@coakka.io) and mark the message
as a security report.

General support contact is listed in
[SUPPORT.md](https://github.com/phuong-tran/coakka-publish/blob/main/SUPPORT.md).

## What To Include

Please include:

- affected artifact lane
- affected version or generation
- affected file, manifest, or checksum path
- reproduction or verification steps
- whether the issue appears limited to publish metadata or may affect the
  source-owner build outputs too

## Coordination Note

Some issues reported here may need coordinated fixes across:

- `coakka-publish`
- source-owner repositories
- public sample repositories

Public disclosure may wait until the corresponding release-train fix is ready.
