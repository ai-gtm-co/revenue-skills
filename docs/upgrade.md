# Move to the combined reviews

Lead Routing now includes [Deal Triage](https://github.com/samuelgtm/lead-routing/tree/main/deal-triage). Deal Desk includes [Wait or Act](https://github.com/MotiveGraph/deal-desk/tree/main/wait-or-act). Each module keeps its original commands and terms. The full install uses nine companion folders.

## Keep existing work intact

From the new Revenue Skills checkout, point setup at a fresh directory outside the checkout. Choose the parent yourself. Keep review packets separate from executable files.

```sh
python -I -B -S setup_routes.py all --tools-dir ../review-tools
python -I -B -S setup_routes.py all --tools-dir ../review-tools --check
python -I -B -S connect.py example inbound --tools-dir ../review-tools
```

Use the same `--tools-dir` on each command, including `init` and `run`. For a smaller install replace `all` with a [route name](routes.md). The check validates the exact installed files. A local edit or an extra file can cause a mismatch. Setup never refreshes an existing directory in place. Only run trusted code.

## Start a new packet

```sh
python -I -B -S connect.py init inbound ../shift --tools-dir ../review-tools
python -I -B -S connect.py run inbound ../shift --tools-dir ../review-tools --save ../shift-review.json
```

The starting files are fictional. A hold exits 3. Read the JSON before deciding whether to continue. Replace the entire packet and review the controls before using real exports. Save results outside the source folders.

| Route | New packet | Existing packet |
| --- | --- | --- |
| Inbound | Put review time and slots under `lead-routing` in `controls.json`. Supply the [lead-to-case register](https://github.com/samuelgtm/lead-routing/blob/main/docs/combined.md). | The separate `deal-triage` control keeps the original independent checks. |
| Terms | Put quote rows and [response policy](https://github.com/MotiveGraph/deal-desk/blob/main/docs/combined.md) under `deal-desk/`. | The separate `wait-or-act` control keeps the original independent checks. |
| Correction | Lead Routing supplies the queue module. | The existing queue, readback, register and control names still work. |

New inbound and terms packets produce two step results instead of three. Read the first step’s `facts` for the paired decision. The `combined` field identifies the host tool. An older three-step packet returns `legacy_independent: true` and keeps the separate findings. Do not claim a verified link from that packet. Use a fresh input folder to upgrade.

For a single-tool run, use `python -I -B -S agent.py deal-triage example` from Lead Routing or `python -I -B -S agent.py wait-or-act example` from Deal Desk. The root `agent.py example` still runs the original single check. Use `agent.py combined example` for the linked review.
