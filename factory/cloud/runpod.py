"""Small RunPod GraphQL client. Raises RunPodError; never exits; the API key never appears in messages."""
import json, os, urllib.error, urllib.request

API = "https://api.runpod.io/graphql"
POD_FIELDS = "id name desiredStatus costPerHr machine { gpuDisplayName }"


class RunPodError(Exception):
    pass


class NoCapacity(RunPodError):
    """The requested GPU/cloud is sold out (try the next preference)."""


class InsufficientFunds(RunPodError):
    """The account balance is too low to rent a pod (the owner must add funds)."""


def balance():
    """Account credit in USD (myself.clientBalance)."""
    return float(gql("query { myself { clientBalance } }")["myself"]["clientBalance"] or 0)


def _key():
    k = os.environ.get("RUNPOD_API_KEY", "")
    if not k:
        raise RunPodError("RUNPOD_API_KEY is not set")
    return k


def gql(query, variables=None, timeout=60):
    key = _key()
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables or {}}).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "factory-cloud/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:500].replace(key, "***")
        raise RunPodError(f"RunPod API HTTP {e.code}: {body}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise RunPodError(f"RunPod API unreachable: {type(e).__name__}") from None
    if out.get("errors"):
        msg = json.dumps(out["errors"])[:800].replace(key, "***")
        raise RunPodError(f"RunPod API error: {msg}")
    return out["data"]


def list_pods():
    return gql(f"query {{ myself {{ pods {{ {POD_FIELDS} }} }} }}")["myself"]["pods"] or []


def get_pod(pod_id):
    return gql(f"query($id: String!) {{ pod(input: {{podId: $id}}) {{ {POD_FIELDS} }} }}", {"id": pod_id}).get("pod") or {}


def deploy(name, image, gpu_id, cloud, disk_gb, env, docker_args, gpu_count=1, extra=None):
    """Deploy one on-demand pod. env: dict. Returns the pod dict. Raises NoCapacity when sold out."""
    inp = {"name": name, "imageName": image, "gpuTypeId": gpu_id, "gpuCount": gpu_count, "cloudType": cloud,
           "containerDiskInGb": disk_gb, "volumeInGb": 0,
           "env": [{"key": k, "value": v} for k, v in env.items()], "dockerArgs": docker_args}
    inp.update(extra or {})
    try:
        d = gql(f"mutation($i: PodFindAndDeployOnDemandInput) {{ podFindAndDeployOnDemand(input: $i) {{ {POD_FIELDS} }} }}",
                {"i": inp})
    except RunPodError as e:
        m = str(e).lower()
        if "balance is too low" in m or "add funds" in m:
            raise InsufficientFunds("RunPod account balance is too low: add funds in the RunPod console (Billing)") from None
        if any(s in m for s in ("no longer any instances", "not have the resources", "no available", "sold out",
                                "insufficient", "capacity", "unavailable", "no gpu")):
            raise NoCapacity(str(e)) from None
        raise
    pod = d.get("podFindAndDeployOnDemand")
    if not pod or not pod.get("id"):
        raise NoCapacity(f"no pod returned for {gpu_id}/{cloud} (likely sold out)")
    return pod


def terminate(pod_id):
    gql("mutation($id: String!) { podTerminate(input: {podId: $id}) }", {"id": pod_id})


def gpu_prices():
    """{gpu_id: {name, mem_gb, secure, community}} in USD/h."""
    rows = gql("query { gpuTypes { id displayName memoryInGb securePrice communityPrice } }")["gpuTypes"]
    return {r["id"]: {"name": r["displayName"], "mem_gb": r["memoryInGb"], "secure": r.get("securePrice"),
                      "community": r.get("communityPrice")} for r in rows}
