# Quantum Sister outreach — standalone candidate

Date: 2026-12-26. This is a separate site addition, not a QSN-001 research record, acceptance, or deployment.

- Public route: `https://quantum.sister.now/outreach/`.
- Homepage addition: a single link, `quantum sister outreach`, near the bottom of the existing homepage.
- Six arXiv research leads from [Sister's research index](https://github.com/thinkthoughts/sister#research-leads).
- "Awaiting reply" means the invitation was sent and no reply is recorded. Status does not imply acceptance, collaboration, review, or mathematical verification.
- The static page uses Sister's colors, typography, panels and table conventions, adapted for mobile. No scripts or external resources load on entry.
- No author's email is published. X links appear only when a discussion was supplied.
- QSN-001 correction candidate and its registration remain untouched.

## Deployment

The public homepage is not tracked on this branch. A scoped installer adds the link to its current bytes and installs the two outreach assets. It refuses a different homepage title, unexpected existing links and unknown files in the outreach directory. No changes to nginx, sister.now or existing research records.

From a verified checkout of the outreach candidate on the VPS:

```sh
sudo python3 -I tools/deploy_outreach.py plan --webroot /var/www/quantum.sister.now
BACKUP="/var/backups/quantum-outreach-$(date -u +%Y%m%dT%H%M%SZ)"
sudo python3 -I tools/deploy_outreach.py install --webroot /var/www/quantum.sister.now --backup "$BACKUP"
curl -fsS https://quantum.sister.now/ | grep -F 'quantum sister outreach'
curl -fsS https://quantum.sister.now/outreach/ | grep -F 'Quantum Sister Outreach'
```

Rollback if the live checks fail:

```sh
sudo python3 -I tools/deploy_outreach.py rollback --webroot /var/www/quantum.sister.now --backup "$BACKUP"
```

The installer verifies written bytes locally; the HTTPS checks must be run after deployment. A future QSN-001 homepage deployment would need to retain the outreach link explicitly. Do not deploy that candidate as part of this change.

## Developer checks

Local fixture: plan leaves files unchanged; installation preserves every original homepage byte apart from the link; six arXiv links, six research records, five X links and six awaiting-reply statuses; repeated installation does not duplicate the link; rollback restores the original homepage and removes newly installed outreach files. All passed. Browser rendering check was blocked because the Chromium binary was missing. Live deployment and mobile layout checks remain outstanding.
