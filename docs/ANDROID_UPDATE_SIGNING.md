# Android update signing

## Why an uninstall was required

The CI workflow previously built a debug APK on a fresh GitHub-hosted runner for every commit. Android's automatically generated debug keystore is local to that runner, so the signing certificate changes between builds. Android blocks an update when the installed package has a different signing certificate. The old build also kept `versionCode` fixed at 1.

## Stable signing setup (one-time)

The repository is public. **Never commit the keystore, its password, or its Base64 value to the repository.**

Add these two GitHub Actions repository secrets:

1. `BMO_KEYSTORE_BASE64` — Base64 text from the generated keystore setup file.
2. `BMO_KEYSTORE_PASSWORD` — password from the generated keystore setup file.

In GitHub: repository **Settings → Secrets and variables → Actions → New repository secret**. The key alias is fixed as `bmo`.

The workflow now reads these secrets only during the build. If they are absent, it warns and falls back to a temporary runner debug key; such an APK is not suitable for update-installing over a build signed with another certificate. CI sets `versionCode` from the monotonically increasing workflow run number and derives `versionName` from it.

## One-time transition

The APK currently installed on the phone was signed by the old temporary runner key. That private key was not retained in the artifact, so it cannot be reused. After the secrets are saved, trigger a new successful workflow build. **One final uninstall/reinstall is required** to move from the old temporary signer to the new stable signer. From then on, install newer APKs over the existing app; do not uninstall, or Android will erase app-private queue data.

## Security and release note

This stable key is for this project's internal/test distribution. Keep the keystore and password private and backed up securely. Before any public/production release, establish a separately managed production signing key and a documented recovery process. Never publish the signing key or embed it in source control.
