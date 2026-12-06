# Release process

1. Make changes on a separate branch and open a pull request.
2. Review CI results and obtain maintainer approval before merging.
3. Bump the integration manifest version in the change being released. Keep the frontend cache version in sync.
4. After merge, open **Actions → Publish release → Run workflow**, select **main**, and start the workflow.
5. The workflow reruns CI and publishes the version from the manifest, with a `v` prefix. Existing releases are never overwritten.
6. Verify the release and installation manually.

HACS installs the integration directory from the tagged source tree. No custom ZIP is necessary. HACS validation is included; upstream validation may also require brands or other project metadata.

CI checks syntax and metadata, plus HACS validation. It does not replace live Home Assistant testing. No secrets or personal access token are required; publication uses the repository's workflow token with contents write permission only in the publishing job.
