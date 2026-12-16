# JOSIE on iPad RootShell

RootShell's interactive shell is not a POSIX shell. Use the native commands below directly in the existing tab, not through sh or a Linux installer. They do not change the project or upload credentials.

```sh
cd ~/JOSIE-CORE
git status
git --version
curl --version
jq --version
curl -sS --max-time 15 -o /dev/null -w "OpenAI HTTP %{http_code}\n" https://api.openai.com/v1/models
curl -sS --max-time 15 -o /dev/null -w "GitHub HTTP %{http_code}\n" https://api.github.com
curl -sS --max-time 15 -o /dev/null -w "Desktop Commander HTTP %{http_code}\n" https://mcp.desktopcommander.app/
```
An unauthenticated OpenAI 401 confirms reachability only. Desktop Commander HTTP 200 does not register a device. Use the official account and device setup interfaces for authorization. Do not paste secrets into the terminal history. The monolith_engine.sh replacement is intended for a host with a POSIX shell; it is not an iPad native executable. Do not reset or overwrite existing local modifications to obtain this branch. Review changes before merging. Other scripts are outside this repair and should be audited before running them.
