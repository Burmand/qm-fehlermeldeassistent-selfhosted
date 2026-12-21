# Deployment on a Linux server

This guide puts the assistant on one Linux server with Docker Compose, HTTPS and nightly backups. `compose.prod.yaml` adds the server settings on top of `compose.yaml`, so the setup stays the same as on a laptop.

Not tested on a real server yet. Tested on Docker Desktop on Windows, with `DOMAIN=localhost` and Caddy's own certificate: the page and the API answered over HTTPS, HTTP was redirected to HTTPS, and the ports of the API, the database and nginx were closed. The backup script and the restore from [the runbook](runbook.md) were tested as well. Not tested: a certificate from Let's Encrypt, cron and the firewall.

## What the server needs

- Linux with Docker Engine and the Compose plugin 2.24 or newer, for example Ubuntu 24.04 LTS
- 4 CPU cores, 8 GB memory, 30 GB disk. With both models loaded Ollama takes about 3 GB, Whisper about 600 MB.
- No GPU. On 4 CPU cores an answer of `qwen2.5:3b` took 32 seconds in the middle (see `eval/results/`). Ollama answers one question at a time, so when several workers ask at once, they wait for each other. A GPU would make answers much faster, but that is not tested here.
- A DNS name for the server

## Install

1. Install Docker Engine as described on https://docs.docker.com/engine/install/. The `docker.io` package of the distribution can be too old for `!reset` in `compose.prod.yaml`.

2. Get the code and create `.env`:

   ```
   git clone https://github.com/Burmand/qm-fehlermeldeassistent-selfhosted.git
   cd qm-fehlermeldeassistent-selfhosted
   cp .env.example .env
   chmod 600 .env
   ```

3. Edit `.env`:
   - New passwords for `POSTGRES_PASSWORD` and `GRAFANA_ADMIN_PASSWORD`, for example from `openssl rand -base64 24`
   - Add these two lines, so every `docker compose` command uses the server settings:

     ```
     COMPOSE_FILE=compose.yaml:compose.prod.yaml
     DOMAIN=qm.example.org
     ```

4. Open only SSH, HTTP and HTTPS in the firewall:

   ```
   sudo ufw allow OpenSSH
   sudo ufw allow 80,443/tcp
   sudo ufw enable
   ```

   Docker opens published ports past ufw. That is why `compose.prod.yaml` removes the ports of the database, the API, the speech service and nginx, and only Caddy is published.

5. Start:

   ```
   docker compose up -d --wait
   docker compose ps
   ```

   The first start downloads about 3 GB of models. Then the page is at `https://qm.example.org`.

6. Check from another computer that only Caddy answers. `curl http://qm.example.org:8000/health` must fail.

## HTTPS

Caddy gets a certificate from Let's Encrypt and renews it by itself. For that the DNS name must point to the server and ports 80 and 443 must be reachable from the internet. HTTP is redirected to HTTPS.

HTTPS is not only about security here. Browsers allow the microphone only on HTTPS pages or on localhost, so voice input does not work without it.

In a plant network without a public name, add `tls internal` to `deploy/Caddyfile`. Caddy then signs the certificate itself. The browsers of the workers have to trust Caddy's root certificate, which is in the `caddy_data` volume under `caddy/pki/authorities/local/root.crt`. Usually the IT department rolls it out to the computers.

## No login yet

Everybody who can open the page can save reports and read them through the API. So the server belongs in the plant network and not on the public internet. If it has to be reachable from outside, `deploy/Caddyfile` has a password for the whole page that only needs to be switched on. A real login with roles is on the roadmap.

## Backups

`deploy/backup.sh` saves the database to `backups/qm_<date>.dump` and deletes dumps older than 14 days. Run it every night at 2:00 with cron (`crontab -e`):

```
0 2 * * * sh /home/qm/qm-fehlermeldeassistent-selfhosted/deploy/backup.sh >> /home/qm/qm-backup.log 2>&1
```

Use the path of your checkout. The dumps contain the reports, so the script makes them readable for its own user only.

The dumps stay on the same server. That helps when a report is deleted by mistake, but not when the disk breaks. Copy them to a second place as well, for example with restic or rsync. That part is not in this repository.

Test a restore now and then, as described in the [runbook](runbook.md#backup-and-restore).

## Updates

- New code: `git pull`, then `docker compose up -d --build --wait`. If the prompt, a model or the catalogue changed, run the evaluation again.
- Images: all images have a fixed version in the Compose files. To update one, change the version, read its release notes and run `docker compose up -d --wait`. A new major version of PostgreSQL (for example 18 to 19) needs a dump and a restore, not only a new image.
- Operating system: security updates with `unattended-upgrades`.

## Monitoring

```
docker compose --profile monitoring up -d
```

Grafana and Prometheus only listen on `127.0.0.1` of the server. Open Grafana through an SSH tunnel from your own computer:

```
ssh -L 3000:localhost:3000 user@qm.example.org
```

and then http://localhost:3000 in the browser.

## Data

With the default settings nothing leaves the server. The chat model, the embeddings and Whisper all run in their own containers. Only if `.env` sets a hosted model (OpenRouter, or a hosted speech service) are the questions or the recordings sent there.

The log never contains the free text of the workers (see the [runbook](runbook.md#logs)). The text of a report is in the database and in the backups.
