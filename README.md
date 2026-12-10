# OpenTubeX F-Droid repository

The OpenTubeX Android apps in a signed F-Droid repository at
[fdroid.opentubex.org](https://fdroid.opentubex.org).

## Install

[fdroid.opentubex.org](https://fdroid.opentubex.org) has a button and a QR code
that add the repository to F-Droid. To add it by hand, use this address:

```text
https://fdroid.opentubex.org/repo?fingerprint=99BCBB15868B41FE7263E409746D4ABCFC4D32262BEF2AB0B494BBA0929347CD
```

## Channels

| App                    | Package ID                       | Contents                                                 |
| ---------------------- | -------------------------------- | -------------------------------------------------------- |
| OpenTubeX              | `org.opentubex.app`              | The latest release                                       |
| OpenTubeX Lite         | `org.opentubex.app.lite`         | The same without yt-dlp and FFmpeg                       |
| OpenTubeX Nightly      | `org.opentubex.app.nightly`      | The latest nightly, or the latest release if it is newer |
| OpenTubeX Nightly Lite | `org.opentubex.app.nightly.lite` | The same without yt-dlp and FFmpeg                       |

Each app installs separately with its own data. The repository only carries the
per-architecture APKs, which F-Droid prefers over the universal APKs.

## Publishing

When a release or nightly in
[OpenTubeX/OpenTubeX](https://github.com/OpenTubeX/OpenTubeX) is published, it
sends this repository an `opentubex-release` or `opentubex-nightly` dispatch with
the tag. Pushes to `main` and manual runs also publish. The **Publish F-Droid
repository** workflow then:

1. downloads the APKs of the latest release and nightly;
2. downloads the previous version of each app from the published repository;
3. builds the index with fdroidserver and signs it with the repository key;
4. uploads the repository with the landing page to the `opentubex-fdroid`
   Cloudflare R2 bucket, which serves `fdroid.opentubex.org`.

The APKs keep their OpenTubeX signatures. Only the index is signed here. Each
run starts from the published `index-v2.json`, so F-Droid keeps the date each APK
was first added.

F-Droid clients install from the index they fetched last, so a client that has
not refreshed since the last publish asks for the previous version.
`scripts/keep-previous.py` keeps it in the repository and checks its APKs
against the published index. With two versions of each app, the repository
takes about 1.4 GB, more than the 1 GB GitHub Pages allows.

The upload sends the APKs before the index that lists them, and deletes the
APKs that the new index drops last. Index files and HTML are served with
`Cache-Control: no-cache`, everything else is cached for 10 minutes.

### Releases on the nightly channel

When the latest release has a higher version code than the latest nightly, the
workflow builds the release tag with the nightly package IDs and signs the APKs
with the nightly key, using `_scripts/android/sign-nightly-apks.sh` from OpenTubeX's
`development` branch. Nightly users then get the release without switching apps.
These APKs only exist in this repository, not on GitHub Releases, and every
publish rebuilds them until a newer nightly comes out. The build runs in a
separate job without the repository secrets.

Nightly APKs carry the public nightly key in their v2 signature and the private
key it was rotated to in their v3 signature. fdroidserver skips APKs whose
signatures use different certificates, so `scripts/fdroid.py` runs it with the
public certificate accepted as the signer for this pair. F-Droid clients read
that certificate from rotated installations.

### Metadata

fdroidserver only adds "What's new" to `index-v2.json` for apps it builds from
source, so `scripts/add-whats-new.py` copies it over from `index-v1.json` before
signing.

F-Droid cannot extract a usable icon from these APKs, so the icons live in
`metadata/<package>/en-US/images/icon.png`. The Lite apps use the same icons as
their channel. Keep the four PNGs in sync with the app's branding, and render
the nightly icon at 512 × 512 from OpenTubeX's `_scripts/brand/icon-nightly.svg`
to keep its wrench badge.

All four apps use the phone screenshots from OpenTubeX's
`fastlane/metadata/android/en-US/images/phoneScreenshots/` on `development`,
which the workflow downloads on every publish. `pnpm run screenshots:android` in
OpenTubeX updates them, and the nightly that follows refreshes this repository.
`scripts/check-app-icons.py` fails the publish when an app in the index lacks an
icon or screenshots.

## Landing page

The landing page is in `static/`. `style.css`, `site.js`, `mark.svg`, and
`fonts/` are the same in every OpenTubeX package repository, so copy changes to
them to the others.

## Maintainer setup

- The `FDROID_KEYSTORE_BASE64` and `FDROID_KEYSTORE_PASSWORD` secrets hold the
  PKCS#12 repository key. Its fingerprint is part of the repository address, so
  a new key makes existing F-Droid clients reject index updates. Keep a backup
  of the key and its password.
- The `ANDROID_NIGHTLY_KEYSTORE_BASE64` and `ANDROID_NIGHTLY_KEYSTORE_PASSWORD`
  secrets hold the private nightly key, as in OpenTubeX/OpenTubeX.
- The `opentubex-fdroid` R2 bucket in the Cloudflare account that hosts the
  `opentubex.org` zone has `fdroid.opentubex.org` as its custom domain. URL
  rewrite rules in that zone serve `/` and `/repo/` from their `index.html`, and
  a redirect rule sends `/repo` to `/repo/`.
- The `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY` secrets hold an R2 API token
  with object read and write access to that bucket only.
- The `PUSH_TOKEN` secret in OpenTubeX/OpenTubeX needs write access to this
  repository to send the dispatches.

## Tests

The publish workflow runs the tests first. They need the fdroidserver version
from `requirements.txt`:

```sh
python -m pip install --requirement requirements.txt
python -m unittest discover -s tests -v
```
