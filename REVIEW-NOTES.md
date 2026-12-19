# REVIEW-NOTES

Review notes for installing WrAPI as `alice_pw`. This file records the owner install conditions and the fork history. It is not an install.

## Mini-review

19 Dec 2026 security mini-review: Alice consumer-chat automation search.

- Document: `docs/alice-chat-automation-search.md` (Project "Homepage client journey")
- Reviewed upstream: [Szmelc-INC/WrAPI](https://github.com/Szmelc-INC/WrAPI) at [`0881b284acf8b5ddb939ed388980905187eee83c`](https://github.com/Szmelc-INC/WrAPI/commit/0881b284acf8b5ddb939ed388980905187eee83c)
- Mini-review verdict: **HOLD**. Do not install or deploy from that review alone.

## Owner install conditions

From the owner task for `alice_pw`:

1. Fork `Szmelc-INC/WrAPI` under `deniskorolyuk6-tech` and push immediately. If fork or push fails, stop. Do not leave the only copy on a VM or VPS.
2. Add `REVIEW-NOTES.md`: link the 19 Dec mini-review, list these conditions, record the commit.
3. Provision Chromium on VPS `root@141.133.190.104` ahead of first run and pin `WRAPI_BROWSER`. First start must not download anything. SSH timeout 40s, max 2 errors. If login fails, stop. Do not write secrets.
4. `git clone --depth 50` and confirm HEAD is `0881b284acf8b5ddb939ed388980905187eee83c`.
5. Grep: server binds `WRAPI_HOST`/`PORT`, default `127.0.0.1:8787`; empty `WRAPI_TOKEN` disables the Bearer check; no calls to non-Yandex hosts outside the playwright-go CDN.
6. Verdict GO or HOLD on the diff. HOLD means stop.
7. Do not install the service, do not start WrAPI, do not run tunnels.

Pinned commit for this review: `0881b284acf8b5ddb939ed388980905187eee83c`.

## Fork history

Stage 0.1 on 19 Dec 2026 was blocked. The Cursor GitHub integration token could not create a fork (`Resource not accessible by integration`). `deniskorolyuk6-tech/WrAPI` did not exist, and later stages were not started.

Denis then created the fork [deniskorolyuk6-tech/WrAPI](https://github.com/deniskorolyuk6-tech/WrAPI) and granted Cursor access. Stage 0.2 continues from that fork.

## Chromium pin

Recorded 19 Dec 2026 after VPS provisioning on `root@141.133.190.104`. WrAPI was not installed or started.

- Chromium path: `/opt/wrapi/ms-playwright/chromium-1248/chrome-linux64/chrome`
- Exact browser version: `Google Chrome for Testing 156.0.8078.4`
- Playwright Chromium revision: `1248`
- `WRAPI_BROWSER=/opt/wrapi/ms-playwright/chromium-1248/chrome-linux64/chrome`
- playwright-go driver path: `/opt/wrapi/ms-playwright-go/1.64.1`
- Driver version: `1.64.1`
- `PLAYWRIGHT_DRIVER_PATH=/opt/wrapi/ms-playwright-go/1.64.1`
- Pin file: `/etc/wrapi.env`

## Stage 3 context and reset

Recorded 19 Dec 2026 on VPS `root@141.133.190.104`. Installed binary commit (`INSTALLED_COMMIT`): `6b6813f864f87938edff802cb754c6b78a1f0e42`. This notes commit is after that install and does not change the installed binary.

A/B on the same wrapi instance, driver `alice`, session `ab-arkady`, repeated twice:

1. `POST /v1/ask` with prompt `Меня зовут Аркадий.`
2. `POST /v1/followup` with prompt `Как меня зовут?`

Both repeats: Q2 answered `Аркадий.` Context persists across follow-up on the same session.

Reset method: existing API `POST /v1/reset?session=ID`. It closes the session tab and clears the conversation turns. After reset, a fresh `POST /v1/ask` of `Как меня зовут?` did not contain `Аркадий` on either repeat. No upstream code change.

One-operation clean-run command (token stays in the environment, not in this file):

```sh
curl -sS -X POST "http://127.0.0.1:8787/v1/reset?session=SESSION" -H "Authorization: Bearer ${WRAPI_TOKEN}"
```
