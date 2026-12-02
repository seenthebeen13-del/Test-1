# RunPod: hands-off Cycles renders

Claude starts a GPU pod, the pod renders with Cycles and pushes the results to GitHub, then Claude copies them
into `pipeline/out/runpod/<run_id>/` and deletes the pod so billing stops.

```bash
python3 pipeline/runpod/runpod_job.py list
python3 pipeline/runpod/runpod_job.py render pipeline/specs/every-level-stories/eli_first_paycheck.json
```
On the Windows PC the command is `python`, not `python3`. The script talks to RunPod's REST API v2
(`api.runpod.io/v2`); the old GraphQL API stops working in January 2027.

- **Shorts with voice files** in `pipeline/voices/<id>/` come back as finished `.mp4` files.
- **Shorts without voice files** come back as stills. The cloud session then adds the ElevenLabs voice and assembles them.

## One-time setup (two keys, neither one goes in this repo)

### 1. RunPod API key: lets Claude start and delete pods
1. In the RunPod console, go to **Settings → API Keys → Create API Key**.
2. Name it `claude-render`.
3. Give it Read/Write permission. Pods can't be started or deleted with a read-only key.
4. Copy the key.
5. In the Claude app, open this session's cloud environment menu in the title bar.
6. Choose **test-1 → Edit**, then **Network secrets** (or "API credentials" if your app hasn't updated).
7. Add the secret:
   - host: `api.runpod.io`
   - header: `Authorization`, with prefix `Bearer`
   - value: the key
8. If there's no Network secrets section, add an environment variable instead:
   - name: `RUNPOD_API_KEY`
   - value: the key
9. Start a new session on the **test-1** environment so it picks up the key.

**On the Windows PC** (no proxy there), keep the key in a user environment variable instead:
1. Press **Win**, type `environment`, and open **Edit environment variables for your account**.
2. Under **User variables**, click **New...**. Name: `RUNPOD_API_KEY`. Value: paste the key. Click **OK**, then **OK**.
3. Open a new terminal. Shells that were already open don't see the new variable.

Typing the key into the dialog keeps it out of your PowerShell history.

### 2. GitHub token: lets the pod send results back
1. On GitHub, go to **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Fill in the token:
   - Name: `runpod-render`
   - Expiration: 90 days
   - Repository access: **Only select repositories → Test-1**
   - Permissions: **Contents → Read and write**. Nothing else.
3. Generate the token and copy it.
4. In the RunPod console, go to **Settings → Secrets → Create Secret**.
5. Name it exactly `github_token` and paste the token as the value.

   Only the pod reads this secret. Claude never sees it.

## Safety rails
- **Confirm before spending.** `render` asks before starting a pod. Claude asks you first unless you say otherwise.
- **Hard time limit.** Each job stops at `--max-minutes`, which defaults to 120.
- **No idle billing.** When a job finishes, the pod tries to delete itself, and the controller deletes it too.
- **Run `list` to check for leftover pods.** For example, a cloud session can end while a job is still running. Delete leftovers with `delete <pod_id>`.

## Options
| Option | What it does |
|---|---|
| `--gpu "NVIDIA GeForce RTX 4090"` | GPU type to rent |
| `--community` | Uses community cloud, which is cheaper |
| `--samples 512` | Cycles sample count |
| `--branch <b>` | Repo branch the pod renders from. It must be pushed to GitHub first |
