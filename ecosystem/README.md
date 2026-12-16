# JOSIE development coordination

The ecosystem manifest lists the 15 repositories without combining their independent Git histories. Roles are proposed coordination labels, not a claim that all runtimes have been integrated.

## Start development

Open the integration branch in GitHub Codespaces. The dev container declares the universal development image and checks Git, Python, Node, npm, GitHub CLI and Java at creation. An existing Codespace does not adopt a new container configuration until rebuilt; preserve work and active remote sessions before rebuilding.

## Verify the ecosystem

From the repository root, run `python3 ecosystem/check.py` in an authenticated GitHub CLI session. It reports repository access, actual default branches, Git HTTPS reachability and latest default-branch workflow status. An empty repository is reported without initializing it. Forks retain their upstream relationships. Missing or skipped CI is not evidence of a passing build. The checker does not run remote project code or modify repositories.

Use a dedicated branch and pull request for implementation changes. Keep credentials outside source control. Device-specific code needs explicit authorization and runtime tests on the appropriate host. Native iPadOS shells are not Linux containers.

## References

- https://docs.github.com/en/codespaces/setting-up-your-project-for-codespaces/adding-a-dev-container-configuration/introduction-to-dev-containers
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
