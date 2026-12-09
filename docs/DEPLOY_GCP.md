# Deploying FlashCash on a new GCP VM (Docker + Caddy)

Follows the team's VM guide. Everything uses **new names** (`flashcash`, `flashcash-ip`). Never use `evobench` or `evobench-ip` in a command; the only reuse is the `evobench-web` network tag, which just attaches the existing firewall rule (ports 80 and 443) and changes nothing.

One container serves both the React build and the API on port 8080 (see the root `Dockerfile`). The ML models need about 2 GB RAM, so use `e2-standard-2` (8 GB).

## Before you start
- Push the repo to GitHub first (the VM clones it). Make sure `backend/models/forecaster.joblib` is committed (it is small, 0.5 MB) and no `.env` is.
- The Claude Code CLI does not exist on the VM, so the deployed LLM must be an API key. For DeepSeek set `DEEPSEEK_API`, `MODEL_FAST` and `MODEL_STRONG` (use the model id from DeepSeek's docs). Without a key the desk runs on its offline extractive agents.
- NSE sometimes blocks cloud IPs. After deploy, check `/api/health` and run one analysis; results are cached after the first fetch.

## 1. Create the VM (PowerShell, on your laptop)
```powershell
gcloud compute instances create flashcash --zone us-central1-a --machine-type e2-standard-2 --image-family ubuntu-2404-lts-amd64 --image-project ubuntu-os-cloud --boot-disk-size 30GB --tags evobench-web
```

## 2. Keep its IP fixed
```powershell
$ip = gcloud compute instances describe flashcash --zone us-central1-a --format="value(networkInterfaces[0].accessConfigs[0].natIP)"
gcloud compute addresses create flashcash-ip --addresses $ip --region us-central1
$ip
```
Link will be `https://<ip with dots as dashes>.sslip.io` (for example `34.10.20.30` becomes `34-10-20-30.sslip.io`).

## 3. Connect, install Docker, git and Caddy
```powershell
gcloud compute ssh flashcash --zone us-central1-a
```
```bash
sudo apt-get update && sudo apt-get install -y docker.io git caddy
sudo usermod -aG docker $USER
exit
```
Reconnect with the same `ssh` command so the Docker permission applies.

## 4. Clone, build, run
```bash
sudo git clone https://github.com/<you>/<repo> /opt/app && sudo chown -R $USER /opt/app && cd /opt/app
docker build -t flashcash .          # first build takes several minutes (PyTorch)
docker run -d --name flashcash --restart always -p 127.0.0.1:8080:8080 -e PORT=8080 \
  -v flashcash-cache:/app/backend/cache \
  -e DEEPSEEK_API=xxxx -e MODEL_FAST=<model-id> -e MODEL_STRONG=<model-id> flashcash
curl -s http://127.0.0.1:8080/api/health
```
The `-v` volume keeps the data cache and LLM cache across restarts. Pass keys with `-e`, never bake them into the image.

## 5. HTTPS link
```bash
sudo tee /etc/caddy/Caddyfile <<'EOT'
34-10-20-30.sslip.io {
	reverse_proxy 127.0.0.1:8080 {
		flush_interval -1
	}
}
EOT
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl restart caddy
```
`flush_interval -1` keeps the live debate stream (SSE) flowing. Replace the hostname with your IP. Wait about a minute for the certificate, then open the link.

## 6. Before judging
- Run 2 or 3 analyses so the cache is warm (first-ever metric build takes minutes).
- Paste the link into Devfolio as the deployed link.
- To update: `cd /opt/app && git pull && docker build -t flashcash . && docker rm -f flashcash` then the `docker run` line again.
