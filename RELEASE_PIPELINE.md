# NewsTally build and release pipeline

## Repository roles

- `newstally/newstallyv1` is the private source-of-truth repository.
- `newstally/newstally-android-builder` is the public CI/build runner repository. Do not copy private application source files into this public repository.
- Only verified production outputs are copied back into the private repository.

## Website pipeline

1. The public builder checks out the current private `main` commit using the Actions secret `SOURCE_REPO_TOKEN`.
2. It validates APK metadata and the public release URL, installs locked dependencies, runs the full test suite, and creates the production `dist/` bundle.
3. It deploys that exact prebuilt bundle to Netlify with `--no-build`.
4. It verifies the live APK metadata and redirect.
5. It copies the verified static bundle to the private `production-static` branch with `.newstally-build-manifest.json` containing the source commit and build time.
6. It removes the temporary checkout and build output from the public runner workspace. The hosted runner is also discarded when the job ends.

Run it by updating `.deploy-site-trigger` on this repository's `main` branch, or by manually dispatching **Deploy NewsTally website to Netlify (free public runner)**.

## Android pipeline

1. The public builder checks out the requested private source ref using `SOURCE_REPO_TOKEN`.
2. It runs the Kotlin/native checks, unit tests, release build, package/version/signature checks, and update-compatibility checks.
3. Only after verification does it publish the signed APK to the public GitHub Release so users can download/update the app.
4. It writes the small APK metadata file to the private source repository's `main` branch.
5. After successful metadata publication, it deletes temporary Actions artifacts and removes temporary source, signing, and build workspaces from the runner.

Run it by manually dispatching **Build NewsTally APK (free public runner)** with the private source ref, or by updating `.build-android-trigger` on public `main` with the private branch/tag name and using a commit message beginning `release(android):`.

## Security and retention rules

- Never commit tokens, keystores, passwords, or private source snapshots to the public builder.
- Keep `SOURCE_REPO_TOKEN`, `NETLIFY_AUTH_TOKEN`, and Android signing values in GitHub Actions secrets only.
- The public GitHub Release APK is intentionally retained because the website and app updater need a public download URL. It is not an intermediate build artifact.
- GitHub's public Git history is not erased when a file or branch is deleted. Therefore private application source is never staged in this public repository.
- Failed builds retain diagnostics temporarily for debugging; successful builds delete their temporary Actions artifacts.
