# Private Sprites 2 deployment

This procedure was checked on December 29, 2026 with a private Sprites 2 deployment and an authorized Box account. The run used synthetic fixtures and a personal organization with no-card credit. [Verification](../VERIFICATION.md)

1. Check [Free plan](https://docs.fly.io/about/free-plan) and the current billing dashboard. On December 29, the no-card plan listed $1 for seven days and up to three Sprites. A card-backed allowance can convert into full-month billing. Stop if unused no-card credit and zero-cost access are not confirmed. Monitor usage and stop promptly after testing.
2. The account owner must sign in using the current Fly CLI and select an authorized Sprites 2 organization. Follow the [quickstart](https://docs.fly.io/sprites/quickstart) for an existing private Sprite or create one only after approval. The documented creation form is `fly sprites create -o ORG NAME --skip-console`. Keep its URL private. Do not mount originals.
3. In the Fly dashboard open Connectors, choose **Box**, authorize the intended account, restrict the policy to this Sprite and save after OAuth. Confirm read access for listing folder items and downloading selected files. Use a synthetic-only test account or folder. Upload the three files in fixtures/memories to one Box folder yourself when authorized. Note their Box file IDs. Avoid other accounts matching the same connector.
4. Inside the Sprite run `sprite-env connectors find box`. Confirm a connected match, account, usage snippet and permitted paths. [Fly discovery](https://docs.fly.io/sprites/sprites-2/connectors) supplies connector.gateway_base_url. This adapter permits the Sprites 2 internal HTTP gateway under /v1/gateway/box, optional connection segments and the standard Box /2.0 API prefix. No Authorization header is added by Rewind. Review access policy if the returned format differs. Never substitute a guessed gateway.
5. From this project on your trusted computer with flyctl and tar, run the following only after confirming free credit. The script uses [fly sprites exec](https://docs.fly.io/flyctl/cmd/fly_sprites_exec) to stream an allowlist, install in a new directory, test a root listing and start the loopback service. It does not create a machine. Confirm Python 3.11+, venv and pip inside the Sprite first.

```sh
export FLY_ORG='your-personal-org' SPRITE='your-private-sprite'
CONFIRM_FREE_CREDIT=yes sh scripts/sprite.sh
```

Visit http://127.0.0.1:7341 through CLI port forwarding. If automatic forwarding is unavailable, try `fly sprites proxy -o "$FLY_ORG" -s "$SPRITE" 7341` in another terminal with a free local port. Never expose the service publicly. To restart in the same deployment use `fly sprites exec -o "$FLY_ORG" -s "$SPRITE" -- sh -c 'cd rewind-TIMESTAMP && exec .venv/bin/python app.py'` with the actual installed directory. Preserve the same default home and browser origin.

6. Choose **Connect Box**. A successful first listing establishes connection status. Browse to the test folder and choose 0.zip as latest, 1.zip as earlier and reference.json as trusted inventory. Keep all selected items on one page of 100. Earlier ZIPs are visited in list order. Approve the three verified files and download the evidence. Verify locally with the known fixture reference as in the README.
7. For an independent live integration gate, run inside that deployment directory on the Sprite in an interactive terminal. Use numeric Box IDs in the specified order. The command requests approval before packing.

```sh
.venv/bin/python connector.py
.venv/bin/python live_check.py REFERENCE_ID LATEST_ID EARLIER_ID
```

A passing run requires listing, authorized downloads, one latest and two earlier copies, one gap and a reverified export. Record a sanitized run and status in VERIFICATION.md. Test restart and private forwarding there too. Stop the service and review resource usage. The owner should retire temporary resources when done, after preserving required evidence. Do not publish private URLs or account data.

## Offline development

`REWIND_OFFLINE_BOX=1 .venv/bin/python app.py` serves the same selector backed by the synthetic memories folder. The interface labels the adapter. The live command explicitly refuses this mode. Transport tests simulate provider responses and timeouts. These checks do not establish that a live account has the right URL, redirects or scopes.

## Cold restart evidence

Use a dedicated, disposable Sprite with no other workloads. Confirm the no-card balance before any command that starts it. The deployment includes restart_check.py. Run the first command inside the installed project with the Box IDs of the unchanged synthetic reference and ZIPs. Keep the IDs private.

```sh
.venv/bin/python restart_check.py REFERENCE_ID LATEST_ID EARLIER_ID
```

Wait for the approval checkpoint. From your local computer run the following with the same organization and Sprite as the deployment. This stops every process on that dedicated Sprite and retains files. Do not use it on a shared computer.

```sh
fly sprites stop --cold -o "$FLY_ORG" "$SPRITE"
fly sprites exec -o "$FLY_ORG" -s "$SPRITE" --tty -- sh
```

Return to the same deployment directory within an hour and run `.venv/bin/python restart_check.py` with no arguments. Approve only the three synthetic copies. The check requires a changed Linux boot ID and an identical saved report. It verifies the approved export independently before printing an allowlisted summary of timestamps, hashes and counts. Inspect the summary before sharing. Keep the session file and raw reports private. If the platform keeps the same boot ID, the check deliberately reports inconclusive. Capture the actual stop and wake confirmation separately. The checkpoint covers persistence at approval. The local process crash test separately exercises interruption during search.

## Record the live rehearsal

Start the service on the Sprite and forward it to private loopback with `fly sprites proxy -o "$FLY_ORG" -s "$SPRITE" 17341:7341`. Store the unchanged Memories fixtures in a Box folder named **REWIND synthetic fixtures**. From the local project with Chromium, Playwright and FFmpeg installed, run:

```sh
.venv/bin/python record.py ../live-demo --sprite-url http://127.0.0.1:17341
sh scripts/render.sh ../live-demo docs/demo-live.srt
```

The recorder filters displayed Box listing entries and masks provider identifiers in the browser. It submits the real fixture IDs and verifies the unmodified downloaded JSON and ZIP. Share the reviewed video and sanitized evidence. The raw report and archive remain private recording inputs.
