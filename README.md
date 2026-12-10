# Marikina Market Ticketing

One product repository containing independently built applications:

| Directory | Application |
| --- | --- |
| marikina-market-api | ASP.NET API and .NET tests |
| marikina-market-web | React and TypeScript web application |
| marikina-market-mobile | Flutter mobile application |

Read AGENTS.md and the affected application's AGENTS.md before changing code. Deferred mobile work is in deferred-enforcer-slices.md.

Start with the [environment setup guide](environment-setup.md) for prerequisites, PostgreSQL, ASP.NET Core User Secrets, Firebase, SMTP, B2 storage, backups, and web/mobile local configuration. The [verification report](docs/closed-work/monorepo-cutover/environment-verification.md) distinguishes automated checks from services that still need manual setup. The [deployment guide](deployment-guide.md) is the step-by-step for updating the demo on Azure (database, server, website, phone app, daily recommendations). The [recovery guide](recovery-guide.md) covers restoring from a backup and what to do when a service is down.

## Build and test

Use each application's existing installed toolchain and lockfiles. No root package manager or monorepo framework is required. Run these commands from the indicated application directory:

- API: dotnet build MarikinaMarket.slnx --no-restore; dotnet test MarikinaMarket.slnx --no-restore. Backup tests require a disposable BACKUP_TEST_TEMP_ROOT. Live-test environment variables must remain unset unless a disposable environment has been approved.
- Web: npm run build. In PowerShell, enumerate tests with $tests = @(rg --files src -g '*.test.mjs'), then node --test @tests.
- Mobile: flutter analyze --no-pub; flutter test --no-pub. Format changed Dart files with dart format.

Keep credentials in the existing user-secrets/environment mechanisms. Do not commit database dumps, local credential files, migration safeguards or build outputs. Never run migrations or use operational data for verification.

## Migration status

One root Git repository contains all three applications and their sanitized histories. It is published on GitHub (`gvillaluz/marikina-market-ticketing`), and changes are merged through pull requests.

Original source trees and Git metadata were retained in the ignored local recovery backup `.workspace-backups/monorepo-cutover-20261021` on the computer where the migration was done (it is not on every computer). Local credentials, caches and historical evidence remain private. See the [candidate verification history](docs/closed-work/monorepo-cutover/environment-verification.md) and the [cutover report](docs/closed-work/monorepo-cutover/cutover-verification.md).
