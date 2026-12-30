---
layout: tutorial
title: "Why Python Gets HTTP 407 Even When Your Proxy Configuration Looks Correct"
topic: Networking
published_at: "2026-12-30T05:54:37Z"
updated_at: "2026-12-30T06:47:38Z"
description: "Diagnose HTTP 407 after a Python deployment. Check what the running process sees, verify the outbound IP, and separate proxy authentication from API access."
---

# Why Python Gets HTTP 407 Even When Your Proxy Configuration Looks Correct

Your Python job works on your laptop. You deploy it to a cloud server, and the first scheduled run produces three seemingly contradictory messages:

```text
09:10  Address API: one endpoint returned
09:11  ja-proxy-check: OK: HTTP proxy format (no credentials). No network request made.
09:12  Application: HTTP 407 Proxy Authentication Required
```

The clue in this example is **“no credentials.”** If the job should authenticate with a username and password, the deployed process may not have received either one. If the job uses an IP allowlist, that same message is expected. In that case, check which public IP the proxy sees.

## 1. Identify which service rejected the request

Getting a proxy address, validating its format, and authenticating to the proxy are separate operations. A successful result at one step tells you very little about the next.

| Signal | What it tells you | Where to look |
| --- | --- | --- |
| `API_AUTH_DENY` from the JA Proxy API | The address request failed its API authorization check. | Review the API credentials and permissions. |
| `OK` from `ja-proxy-check` | The local settings passed a format check. No connection was made. | Check which authentication mode the program actually loaded. |
| HTTP `407` from the proxy | The proxy requires valid authentication. | Check proxy credentials or the IP allowlist for that service. |
| HTTP `401` from the destination | The destination requires authentication. | Review the application's login or access token, not the proxy password. |

If you use a JA Proxy tunnel, start with the tunnel host and port from the dashboard. You do not need to call the short-lived IP API first. In either mode, `JA_PROXY_ENDPOINT` takes a single `host:port` pair, not an API URL.

## 2. Check the environment of the running application

The [JA Proxy SDK](https://github.com/MuseSight/ja-proxy-sdk) provides `ja-proxy-check` and uses the three variables below. To see which values your job received, run this snippet where the application loads its settings. It prints only whether each field is present.

```python
import os

for name in ("JA_PROXY_ENDPOINT", "JA_PROXY_USERNAME", "JA_PROXY_PASSWORD"):
    value = os.getenv(name)
    state = "unset" if value is None else ("present" if value.strip() else "empty")
    print(f"{name}: {state}")
```

A shell on the host can have different settings from a container, scheduled job, or background service. If the check looks right in your shell but the job still fails, compare those two environments before rotating any credentials.

### If you use a username and password

Set `JA_PROXY_USERNAME` to the service's `AuthKey` and `JA_PROXY_PASSWORD` to its matching `AuthPwd`. These are not the credentials you use to sign in to the website. Load them through your deployment's secret manager, then restart or reload the job as appropriate.

If both values are present, check that they belong to the same service as the endpoint. Pass raw values to `ProxyConfig`. It encodes characters such as `@` and `#` when building the URL. Encoding them twice changes what the proxy receives.

### If you use an IP allowlist

Compare the server's **public outbound IP** with the allowlist in the JA Proxy dashboard. A private address such as `10.0.0.8` is not necessarily the address the proxy sees. A cloud NAT gateway may supply the public address instead.

For short-lived IPs, configure the allowlist before requesting addresses. Unset both credential variables rather than leaving them as empty strings. If the server can use more than one outbound route, ask the network administrator which routes the job actually uses.

## 3. Verify the fix without logging credentials

Run `ja-proxy-check` again in the same environment. Once the mode is correct, make one normal request from the application to a test service you control or have permission to access. If the response changes from a proxy `407` to a destination `401`, move on to the application's own authentication settings.

If you still need help, send support a short report like this:

```text
Service: short-lived IPs or tunnel
Runtime: workstation, VM, or container
Authentication: credentials or IP allowlist
Time and time zone:
Failing step and status code:
Local check: credentials, no credentials, or format error
Recent change: for example, moved the job from an office network to a VM
```

Leave out request headers, full API URLs, the `proxies` dictionary, and screenshots that contain secrets. URL encoding is not encryption.

**References:** [JA Proxy setup guide](https://www.ja.cn/doc/2788.html) · [Connection checks](https://www.ja.cn/doc/2789.html) · [API error codes](https://www.ja.cn/doc/2776.html) · [HTTP 407 in RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.8)

[Python configuration examples](https://github.com/MuseSight/ja-proxy-sdk/blob/main/docs/setup.md)
