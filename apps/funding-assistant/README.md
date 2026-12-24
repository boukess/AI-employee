# Funding Assistant

Single-owner FastAPI dashboard with PostgreSQL, local text templates and one in-process daily job. No external AI, SaaS account or API key. Only the owner handles applications.

## Arch Linux quick start

Use an up-to-date Arch Linux x86_64 server with systemd, Git and sudo access. If updates are due, complete a full system upgrade with `sudo pacman -Syu` and reboot if needed before installing Docker. Avoid partial upgrades. Run the launcher as the owner from a trusted checkout.

```sh
cd apps/funding-assistant
ip -4 -brief address
./arch.sh 192.168.1.42
```

Replace the example IP with the **server's own private LAN or VPN IPv4 address**. For local access only, use `./arch.sh` without an IP. The launcher checks for `docker`, `docker-compose`, `docker-buildx`, `iproute2` and `openssl`, asks pacman to install missing dependencies, and enables and starts the system Docker service. Docker restarts the containers after reboot. The launcher uses the local system daemon with sudo when needed and leaves group membership unchanged. The owner keeps control of the generated password file and phone certificates. The app runtime and database stay in containers.

For phone access follow the [certificate and login steps](#separate-phone-site-on-your-server-ip) below starting at step 3. Only transfer the public certificate. Run `./arch.sh stop` to stop just the phone service. Use `sudo docker compose ps` to inspect the desktop stack when Docker needs sudo. Reuse the same Arch command for updates.

## Start on other Linux distributions

Install Docker Engine with the Docker Compose plugin, Buildx and OpenSSL. From a checkout of this branch run the following.

```sh
cd apps/funding-assistant
./setup.sh
docker compose ps
```

The first run generates two independent random secrets in a private, ignored `.env`. Open **http://127.0.0.1:8731/** on the server. Sign in as **owner** using APP_PASSWORD from that file. Read it in a private editor. Never paste it into chat or logs. The sample `.env.example` documents the keys. If managing your own file, generate independent hex values of at least 32 characters and set permissions to 600. Keep DB_PASSWORD consistent with the initialized database.

For a remote server, forward the loopback port from your workstation with `ssh -N -L 8731:127.0.0.1:8731 user@server`, then use the same local URL. Keep the app on loopback. HTTP Basic requires a trusted local machine or encrypted tunnel. PostgreSQL has no published port. Do not expose either service through a public proxy.

Repeat setup to rebuild. Use `docker compose down` to stop. Keep the named volume. Removing it deletes the database. Protect the host, Docker access, backups and downloaded packets with disk encryption and owner-only permissions. Data is stored locally in plaintext. Access logs and database statement logging are disabled. Keep actual records, tokens, financial identifiers and portal credentials out of source files, URLs and uploads. No attachments are needed.

## First review

1. Expand **Preview two draft packets** for a fictional studio grant and the scholarship checklist. These do not change the database.
2. Open **Tracks and approved profile**. Approve only facts cleared for reuse, ideally in complete first-person sentences. Use separate state codes for the business, individual and student. CA and GA are examples. Blank means unknown. Disabling a track hides its listings and reminders and preserves its records.
3. Under **Add opportunity or import CSV**, add a public HTTPS link, import the fictional `sample.csv`, or choose **Enable and add scholarship**. Links are recorded without fetching them. Open the official page yourself and enter verified details. Use the required state field only for a hard single-state rule. Record alternate paths and exceptions in the evidence.
4. Click the listing title. Check the award, time zone, documents, application link and AI rules. Compare every criterion against approved facts. Choose Meets or Fails only after review and enter a reason. Save the assessment. A confirmed mismatch or elapsed exact cutoff means **Ineligible**. Pending evidence, review, profile, verification or exact cutoff means **Missing Information**. **Eligible** requires a documented positive review and passing automated checks. This is a screening result. The sponsor makes the decision.
5. Prepare the packet. The outline and checklist work even with missing facts. Working answers assemble approved text under general prompts only for Allowed. Check the actual questions, limits, disclosures and permitted assistance. For restricted, prohibited or unknown rules, write independently outside the app. No automatic interpretation of policy text.
6. Edit and save. Export a draft or approve it locally and follow the official link yourself. Exports are UTF-8 text with status, source details, checklist, outline and any answers. Profile changes reset the track's assessments. Listing and profile changes revoke approvals but preserve drafts for manual comparison. Replace outdated text before reapproval. Nothing submits, signs, pays, contacts a sponsor or transfers answers.

## Imports and reminders

CSV is UTF-8, with a header and a total request limit of 1 MB. Only `track,url` are required. Track is `business`, `creator` or `scholarship`. Optional fields are `title,apply,deadline,zone,amount,evidence,state,documents,verified,policy,terms`. Quote multiline documents and fields with commas. Policy values are Unknown, Allowed, Restricted and Prohibited. Use public HTTPS links without credentials. Invalid rows roll back the batch. The same normalized URL within a track is imported once, ignoring host case, trailing slashes, query order and utm_ parameters. Distinct URLs and tracks stay separate. Manually reviewed listings are protected from feed overwrites. Recheck them yourself.

Use YYYY-MM-DD for verification and date-only deadlines. For exact deadlines use YYYY-MM-DD HH:MM and an IANA zone such as America/Los_Angeles or America/New_York. Ambiguous or nonexistent local times are rejected. Date-only deadlines never imply midnight. The dashboard shows reminders within 30 days, 7 days and 24 hours and flags missing cutoffs. Check the dashboard for reminders. There is no external delivery.

Run one web instance and one worker. The scheduler checks for a missing UTC day on startup and every five minutes. One daily run refreshes feeds and stores reminder notices. The dashboard recalculates urgency on reload, including new imports. Failed feeds display a warning and retain previous listings. The next daily run retries. Set FEEDS=off and rerun setup to use manual imports only.

- [Grants.gov search2](https://grants.gov/api/common/search2) uses public posted searches for technology, small business, photography, music production, content creation, artists, arts and individuals. Up to ten hits per query. Search results can lack eligibility details.
- [California Grants Portal dataset](https://data.ca.gov/@california-state-library/california-grants-portal/r/111c8c88-21f6-453c-ae2c-b4785a0624f5) uses the CKAN DataStore, up to 10,000 rows, filtering active or forecast listings by applicant type. These are leads only. Discovery is not exhaustive and does not infer location. Outbound HTTPS to api.grants.gov and publish.data.ca.gov is needed for live updates. No profile data goes into searches. Feed verification dates reflect when the stored listing version was fetched. Check the original notice for changes or withdrawals.
- [General Scholarship](https://www.sbscholarship.org/general-scholarship-program/) and [eligibility](https://www.sbscholarship.org/eligibility/) checked 2026-12-11. The [cycle page](https://www.sbscholarship.org/re-applicants/) identifies 2027-28. The public general page gives January 31 without a full timestamp. Verify the year, time, zone, award, exceptions and AI rules in the current application. The starting record keeps unconfirmed values unknown.

## Tests

With the stack running, execute `docker compose exec -T web python -m unittest -v`. Tests use fake applicants, mocked public feeds and disposable PostgreSQL schemas. They cover duplicates, missing facts, time zones and clock changes, scheduled reminders, access controls, drafting, approval, export, stale updates and the manual-only boundary.

To check the Arch launcher from any Docker host, run the following command in the app directory. It streams only the scripts into an isolated Arch container. Real OpenSSL and iproute2 run there with stand-ins for pacman, systemctl, sudo and Docker. The container has no Docker socket or network access.

```sh
tar -cf - arch.sh setup.sh compose.sh phone.sh test-arch.sh | docker run --rm --network none --user 1000 -i archlinux:base bash -ec 'cd /tmp; tar -xf -; ./test-arch.sh'
```

## Separate phone site on your server IP

The optional HTTPS site shares the same owner login and PostgreSQL records. Only the desktop service schedules updates. The phone home screen shows reminders and links to all listings and packets. Use **Add** for links and CSV uploads, **Profile** for approved facts, and **Packets** for drafts. Refresh to see changes made on another device.

1. Use a trusted private network. Connect your phone to the server's Wi-Fi or private VPN. Install iproute2 on Linux if `ip` is missing. Run `ip -4 -brief address` and identify the server's stable LAN or VPN address. Avoid Docker bridge addresses.
2. Run `./phone.sh 192.168.1.42` from this directory, replacing the example IP with that address. This starts the normal stack and a separate TLS service bound to that single IP on TCP 8732. It accepts RFC 1918 and shared VPN addresses plus 127.0.0.1 for a server-only test. Do not forward the port through your router. Use Docker-aware firewall rules if other clients on that network should be excluded.
3. Transfer **only** the public `.phone/192.168.1.42/phone-ca.crt` to the phone over a trusted channel, for example USB. Verify the printed SHA-256 fingerprint against the certificate before trusting it. Keep the server key and .env private. The script creates a local issuer for this IP and discards the signing key. Trusting a CA affects the whole device. Remove the certificate when retiring or replacing it.
4. On iPhone, open the certificate, install the downloaded profile in Settings, then enable trust under General > About > Certificate Trust Settings. On Android, use Settings > Security > Encryption & credentials > Install a certificate > CA certificate (names vary). Skip installation on devices that disallow personal certificates.
5. Open the printed address, for example `https://192.168.1.42:8732/`, and sign in as **owner** with APP_PASSWORD. Stop if your browser shows a certificate warning. Check the exact IP, time and certificate first. Use the browser's Add to Home Screen command for quick access.

Run the same phone command to update both sites. The certificate lasts 364 days. Rerunning within a week of expiry or using a new IP generates a new issuer. Repeat the trust step. Use `./phone.sh stop` to stop only phone access. Stop it before taking down the desktop stack. The phone container uses a separate Compose overlay, so plain `docker compose down` does not manage it. Keep .phone excluded from Git and backups shared with others.
