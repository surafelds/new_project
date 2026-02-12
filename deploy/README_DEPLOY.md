Deployment notes for Oracle Linux server (IP: 10.1.0.18)

Quick steps (manual):
1) SSH to server as root or a sudo user:
   ssh root@10.1.0.18

2) Install packages & create user (see deploy_to_oracle_linux.sh) or run the script:
   # copy the repo to the server or git clone then run the script as root:
   sudo bash deploy/deploy_to_oracle_linux.sh <GIT_REPO_URL>

3) Oracle Instant Client (if you need DB connectivity):
   - Download Basic and SDK RPMs from Oracle (21c or compatible).
   - Install with `yum localinstall -y oracle-instantclient-basic-*.rpm oracle-instantclient-devel-*.rpm`
   - Set `LD_LIBRARY_PATH` to `/usr/lib/oracle/<version>/client64/lib` for systemd or user environment.

4) Systemd & nginx files
   - Service unit: /etc/systemd/system/streamlit-app.service (provide path to venv and app file)
   - Nginx conf: /etc/nginx/conf.d/streamlit.conf (server_name 10.1.0.18)

5) Start & verify
   systemctl daemon-reload
   systemctl enable --now streamlit-app.service
   systemctl enable --now nginx
   journalctl -u streamlit-app -f

6) Optional: TLS with certbot (if domain exists), monitoring, and Oracle DB tuning.

If you'd like, I can:
- customize the service/unit with exact paths from your server,
- add a systemd timer/cron for the compute script,
- provide a one-shot script to install Oracle Instant Client if you give the RPM URLs.
