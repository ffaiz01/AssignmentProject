# Deployment guide

These are instructions, not a record of results. **Evidence** lines mark what to
capture for the report. Hide secrets, tokens and passwords in every screenshot.

Commands use bash, on the course VM for parts A and B and in Cloud Shell for
part C. Run them from the repository root and replace each `your-...` value.

## API check commands

Paste this block into each new shell. Parts A and C both use it, after setting `BASE`.

```bash
EMAIL=olga@example.com
read -rsp 'Demo password (at least 8 characters): ' PASSWORD; echo

credentials() { printf '{"email":"%s","password":"%s"}' "$EMAIL" "$PASSWORD"; }
register() { credentials | curl -i "$BASE/auth/register" -H 'Content-Type: application/json' -d @-; echo; }
login() {
  TOKEN=$(credentials | curl -fsS "$BASE/auth/login" -H 'Content-Type: application/json' -d @- \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])') && echo 'Logged in'
}
create_post() {
  EXPIRES=$(date -u -d '+30 days' +%Y-%m-%dT%H:%M:%SZ)
  curl -i "$BASE/posts" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
    -d "{\"title\":\"Persistence check\",\"body\":\"Stored on a volume\",\"topics\":[\"Tech\"],\"expires_at\":\"$EXPIRES\"}"; echo
}
read_post() { curl -i "$BASE/posts/$POST_ID" -H "Authorization: Bearer $TOKEN"; echo; }
health() { curl --retry 15 --retry-all-errors --retry-delay 2 -i "$BASE/health"; echo; }
```

Use a throwaway demo password without `"` or `\`. Tokens expire, so run `login`
again if a request returns `401`.

## A. Run on the GCP VM

Docker must be installed, the VM firewall must allow HTTP on port 80, and no
other container may be using that port (`docker ps`).

### 1. Build and configure

```bash
git clone https://github.com/your-github-username/your-repository.git piazza
cd piazza
docker pull fareehafaiz/piazza-api:1.0.0
docker tag fareehafaiz/piazza-api:1.0.0 piazza-api:1.0.0
```

Create the private settings file once. Git and Docker both ignore `.env`.

```bash
test -e .env || (umask 077; printf 'DATABASE_URL=sqlite:////data/piazza.db\nJWT_SECRET=%s\n' \
  "$(openssl rand -hex 32)" > .env)
```

### 2. Start with a named volume

```bash
docker volume create piazza-data
run_piazza() {
  docker run -d --name piazza -p 80:8000 --env-file .env \
    --mount type=volume,source=piazza-data,target=/data "$1"
}
run_piazza piazza-api:1.0.0
BASE=http://your-vm-external-ip
health
register
login
create_post
```

Set `POST_ID` to the `id` in the `201` response, then read the post:

```bash
POST_ID=your-post-id
read_post
```

**Evidence:** `docker ps`, the `/health` response through the VM's external
address, and the created post.

### 3. Replace the container

```bash
docker ps --no-trunc --format '{{.ID}} {{.Names}} {{.Image}}'
docker stop piazza
docker rm piazza
run_piazza piazza-api:1.0.0
health
docker ps --no-trunc --format '{{.ID}} {{.Names}} {{.Image}}'
docker inspect piazza --format '{{json .Mounts}}'
read_post
```

**Evidence:** different container IDs, the same `piazza-data` mount at `/data`,
and the same post ID and content before and after.

## B. Publish to Docker Hub

Version `1.0.0` was published on 14 December 2026. Do not rebuild and push that tag
again, because its digest would change. These are the steps that publish a version.

Create a public repository named `piazza-api` and a personal access token with
Read & Write permission. Paste the token only at the hidden password prompt.

```bash
DOCKERHUB_USERNAME=fareehafaiz
IMAGE="$DOCKERHUB_USERNAME/piazza-api"
docker login --username "$DOCKERHUB_USERNAME"
docker tag piazza-api:1.0.0 "$IMAGE:1.0.0"
docker push "$IMAGE:1.0.0"
docker image inspect "$IMAGE:1.0.0" --format '{{range .RepoDigests}}{{println .}}{{end}}'
```

Run the VM demonstration from the published image, so its digest is the one reported:

```bash
docker pull "$IMAGE:1.0.0"
docker stop piazza
docker rm piazza
run_piazza "$IMAGE:1.0.0"
health
read_post
```

**Evidence:** the Docker Hub tags page and the full
`fareehafaiz/piazza-api@sha256:...` reference.

| Used for | Tag | Digest |
| --- | --- | --- |
| VM and first GKE version | `1.0.0` | `sha256:6882708c2267717a499031118c98cb6ce8f544a42fe35090a627da7625530a34` |
| Second GKE version | `1.1.0` | `sha256:TO_RECORD` |

## C. Deploy to GKE

### 1. Create the cluster

This creates billable resources. Use an existing course cluster if you have one.

```bash
PROJECT_ID=your-project-id
ZONE=europe-west1-b
CLUSTER=piazza-gke
gcloud container clusters create "$CLUSTER" --project="$PROJECT_ID" --zone="$ZONE" \
  --num-nodes=1 --machine-type=e2-standard-2 --disk-type=pd-balanced --disk-size=30
gcloud container clusters get-credentials "$CLUSTER" --project="$PROJECT_ID" --zone="$ZONE"
kubectl get nodes
```

### 2. Create the Secret once

```bash
kubectl create secret generic piazza-secret \
  --from-literal=JWT_SECRET="$(openssl rand -hex 32)"
```

Do this once per cluster and keep the Secret for every Pod replacement and
update. A new value would invalidate all issued tokens. `AlreadyExists` means the
Secret is in place: continue without recreating it. Never commit it as a manifest.

### 3. Deploy

`k8s/deployment.yaml` already names the published image:

```bash
kubectl apply -f k8s/
kubectl rollout status deployment/piazza --timeout=10m
kubectl get deployment,pods,pvc,service
kubectl get service piazza --watch
```

Press Ctrl+C when `EXTERNAL-IP` has an address. If the Pod does not become ready,
check `kubectl describe pods -l app=piazza` and `kubectl logs deployment/piazza`.

**Evidence:** one ready Pod, the `Bound` PVC and the Service's external IP.

### 4. Check the API and create a post

Paste the API check commands into this shell first.

```bash
BASE="http://$(kubectl get service piazza -o jsonpath='{.status.loadBalancer.ingress[0].ip}')"
health
register
login
create_post
```

```bash
POST_ID=your-post-id
read_post
```

**Evidence:** `/health` showing version `1.0.0` through the Service address, the
`201` response and the saved post.

### 5. Delete the Pod

```bash
kubectl get pods -l app=piazza -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
kubectl delete pod -l app=piazza
kubectl rollout status deployment/piazza --timeout=10m
kubectl get pods -l app=piazza -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
health
read_post
```

**Evidence:** different Pod names and UIDs with the same post. If `read_post`
succeeds without a new `login`, the old token still works, which also shows that
the signing secret is unchanged.

### 6. Update to 1.1.0

1. Set `__version__ = "1.1.0"` in `app/__init__.py`, run `python -m pytest`, then
   commit and push the change.
2. On the VM, in the repository folder:

   ```bash
   git pull
   DOCKERHUB_USERNAME=fareehafaiz
   IMAGE="$DOCKERHUB_USERNAME/piazza-api"
   docker build -t "$IMAGE:1.1.0" .
   docker push "$IMAGE:1.1.0"
   docker image inspect "$IMAGE:1.1.0" --format '{{range .RepoDigests}}{{println .}}{{end}}'
   ```

3. Change the image tag in `k8s/deployment.yaml` to `1.1.0`, commit it, and in
   Cloud Shell:

   ```bash
   kubectl apply -f k8s/deployment.yaml
   kubectl rollout status deployment/piazza --timeout=10m
   kubectl get pods -l app=piazza \
     -o jsonpath='{range .items[*]}{.spec.containers[0].image}{"\n"}{.status.containerStatuses[0].imageID}{"\n"}{end}'
   health
   read_post
   ```

The API is briefly unavailable because `Recreate` stops the old Pod first.

**Evidence:** the new image reference and digest, `/health` showing `1.1.0`, and
the same post ID and content.

## D. Clean up

Confirm that all evidence is saved first. Deleting the PVC or the Docker volume
permanently deletes the stored posts.

### GKE

Delete the Service and the PVC before the cluster, so GKE can remove the load
balancer and the disk behind them.

```bash
PV=$(kubectl get pvc piazza-data -o jsonpath='{.spec.volumeName}')
kubectl delete service piazza
kubectl delete deployment piazza
kubectl delete pvc piazza-data
kubectl wait --for=delete "pv/$PV" --timeout=5m
kubectl delete configmap piazza-config
kubectl delete secret piazza-secret
gcloud container clusters delete "$CLUSTER" --project="$PROJECT_ID" --zone="$ZONE"
```

Check for leftovers:

```bash
gcloud container clusters list --project="$PROJECT_ID"
gcloud compute disks list --project="$PROJECT_ID"
gcloud compute forwarding-rules list --project="$PROJECT_ID"
gcloud compute addresses list --project="$PROJECT_ID"
```

The course VM's own disk is expected. A remaining `pvc-...` disk belonged to a
PVC: confirm that it is yours and unattached (`gcloud compute disks describe`)
before deleting it.

**Evidence:** the deletion output and the final lists.

### VM

```bash
docker stop piazza
docker rm piazza
docker volume rm piazza-data
docker logout
```

Delete `.env`, stop the VM, and revoke the Docker Hub token when it is no longer needed.
