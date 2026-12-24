# wrapi-web-giga-probe — manual install

Run these only after the owner says **GO probe**. This file is the
command list; nothing here was executed by the prep pass.

Do not write the token value into git, this file, or the unit.

Source names used for the unit (WrAPI tree, not invented):

- listen: `WRAPI_ADDR` (`cmd/wrapi/serve.go`, `cmd/wrapi/main.go`; default `127.0.0.1:8787`)
- token: `WRAPI_TOKEN`
- driver: `WRAPI_DRIVER` (id `gigachat` from `drivers/gigachat.json`)
- profiles: `WRAPI_PROFILES_DIR` (`internal/profile/profile.go`)
- browser pin: `WRAPI_BROWSER` (`REVIEW-NOTES.md`)
- playwright driver pin: `PLAYWRIGHT_DRIVER_PATH` (`vendor/github.com/mxschmitt/playwright-go/run.go`, `REVIEW-NOTES.md`)
- mode / language / history: `WRAPI_MODE`, `WRAPI_HL`, `WRAPI_HISTORY`

Live `wrapi-web-giga` unit is **not** in this repository. Recorded install
facts (not re-read on the server this pass): user `wrapi-web-giga`, data
`/var/lib/wrapi-web-giga`, listen `127.0.0.1:8788`, env file
`/etc/wrapi-web-giga.env`.

```sh
# user and data directory matching the unit
useradd --system --user-group --home-dir /var/lib/wrapi-web-giga-probe \
  --create-home --shell /usr/sbin/nologin wrapi-probe
install -d -o wrapi-probe -g wrapi-probe -m 0700 /var/lib/wrapi-web-giga-probe
install -d -o wrapi-probe -g wrapi-probe -m 0700 /var/lib/wrapi-web-giga-probe/profiles

# unit
install -m 0644 packaging/wrapi-web-giga-probe.service \
  /etc/systemd/system/wrapi-web-giga-probe.service

# probe token: generate on the server; do not put the hex in git
PROBE_HEX=$(openssl rand -hex 16)
umask 027
printf 'WRAPI_TOKEN=%s\n' "$PROBE_HEX" > /etc/wrapi-web-giga-probe.env
chown root:wrapi-probe /etc/wrapi-web-giga-probe.env
chmod 0640 /etc/wrapi-web-giga-probe.env
unset PROBE_HEX

# journal directory and logrotate drop-in
install -d -m 0750 /var/log/quota-q1
install -m 0644 probes/quota-q1.logrotate /etc/logrotate.d/quota-q1

systemctl daemon-reload
systemctl enable wrapi-web-giga-probe.service
```

The probe script `probes/quota_q1.py` does not start with the unit.
After GO probe, run it separately with `QUOTA_Q1_ALLOW=1`. It reads
`WRAPI_TOKEN` for combat `:8788` from `/etc/wrapi-web-giga.env` and for
probe `:8789` from `/etc/wrapi-web-giga-probe.env`. Journal lines go to
`/var/log/quota-q1/probe.log` and stdout. logrotate keeps 7 daily files.

## ОТКАТ

```sh
systemctl disable --now wrapi-web-giga-probe.service
rm -f /etc/systemd/system/wrapi-web-giga-probe.service
rm -f /etc/logrotate.d/quota-q1
systemctl daemon-reload
rm -rf /var/lib/wrapi-web-giga-probe
# Cookies of the probe profile live under the data directory and die with
# that directory. That is intended: a later probe starts with clean cookies.
# Old /var/log/quota-q1/probe.log is left in place on rollback.
```
