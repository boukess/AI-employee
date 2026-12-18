# CareerDesk for Windows

This standalone branch stores the Windows client only. Keep the branch separate from the website. The existing installation supplies the local runtime, private profile and source dependencies listed below. Run launch.cmd to use the checkout with the existing installation closed. A clone alone does not include a personal profile or a configured runtime.

## Job platforms

### Remote pay and tracking

Discover prioritizes posted pay over $20/hour. The pay filter separates above-target listings, unknown rates and listings starting at or below $20. The source filter isolates LinkedIn, Indeed, Handshake or employer feeds. A job with no benefits can qualify. Benefits never offset a low base rate.

Posted rates are estimates. The parser reads USD amounts in job descriptions and uses the lower end of ranges. It converts a full-time salary using 2,080 hours a year. Check state eligibility, schedule, pay period and the applicable location band on the employer page. Ignore variable earnings, commissions, equity, stipends and bonuses. Use **Verify pay** to record the guaranteed minimum, for example 21.50 or 52000/yr. Leave it blank to clear. Changes to the job description, employer, title or location invalidate the verification. Bulk queueing uses above-target candidates. Desktop applications require verified pay before autofill. Use **Open posting** for manual roles. The tracker keeps all earlier applications visible irrespective of their current pay.

The desktop watches its SQLite database every 15 seconds while idle. Separate Codex scheduled checks can write to the same local tracker through job_sources.record_lead, engine.verify_pay and engine.change. A lead in Review or an external redirect is not proof of submission. Record Applied only after an employer or job board confirms receipt. Scheduled tasks and signed-in browser sessions stay on the device and are not included in this checkout. The app never reads browser credentials.

Open **Menu > Job platforms and alerts**. Search LinkedIn, Indeed, Handshake, ZipRecruiter or Wellfound in your browser. Sign in directly on the board. Use **Add job** for individual URLs, including the title, company, remote location and description. Direct LinkedIn, Indeed and Handshake links are normalized to remove tracking parameters. Applications on those sites are completed manually and tracked with the status dropdown.

Import saved plain text .eml alerts or choose **Refresh Gmail** for a read-only IMAP check using a Gmail app password. This is an optional on-demand import. Message formats vary. The importer recognizes title, company and location blocks ending in a direct job link. It skips unsupported tracking redirects, duplicates and nonmatching roles. Check posting details before applying. No password is saved. Existing public employer feeds remain available through Scan jobs.

Open **CareerDesk** from your desktop or Start menu. It runs on this PC. It has no web server, telemetry, subscription or cloud model requirement. Internet access is needed to check employers and use their forms.

## Using your workspace

The starfield home screen shows the number of remote listings in Discover. Choose **Explore Jobs**, scroll down or type into the top search bar to browse them. Click the bookmark to open Saved. The menu at the upper right includes Profile & search, Employer boards and Local integrations. Click the CareerDesk logo or press Alt+Home to return to the starfield. Ctrl+F focuses the search bar.

1. Check **Profile & search**. Search is remote only. It looks for remote work in the title, location or employer work arrangement, with US, global or unspecified eligibility. It screens for conflicting office and travel requirements. Confirm state restrictions and employer policies before applying. Reset filters keeps the remote requirement active. Search accepts comma-separated additional job title phrases, skills and exclusions.
2. Choose **Employer boards** to edit the starting list. Clear Selected only and search by company. Up to 600 search results display at once. Click **Scan jobs** for a fresh scan. Each source shows its last scan time, errors and match count. Unavailable sources retain older matches. Removing a board keeps existing listings. Job inventory can change between scans.
3. Under **Discover**, filter by field, score and form type. Try 75+ and Autofill. Scores use title, skills, location and experience signals. Check the actual requirements, compensation, workplace and eligibility. Save individual roles, queue a single role or use **Queue results** for all filtered matches. Manual HTTPS posting entry is available through **Add job**.
4. Check the **Résumé PDF** and **Cover letter** tab. Generated PDFs use your profile, reorder bullets within each job and prioritize skills. Letters are drafts for review and copying. **Prepare all files** creates a separate folder per filtered queue item. Preparing again replaces its generated files. Save any manual edits elsewhere.
5. Use **Autofill form** or **Apply queue → Start queue**. The review window lists participating employers. Starting shares contact information and a résumé with those sites, which can save drafts before submission. CareerDesk opens a separate Chrome or Edge session. Complete questions yourself, verify the upload and location selection, then submit in Chrome. Close each tab to continue. Use Stop to end the session, which closes that browser. Closing the app during a scan or session asks the worker to stop. Close the app again when finished.
6. The optional automatic submission checkbox is off by default for every session. It only attempts submission on simple recognized forms after the checks pass. Questions, unfamiliar controls, consent and verification often require manual completion. No automatic answers to work authorization, demographics, salary or legal declarations are provided. The app never bypasses verification. Follow each site's terms.
7. Review the tracker after each session. Use the status dropdown to record manual submissions, interviews, offers or closed roles. A detected success message following automatic submission can mark Applied. Verify receipts, especially items in Check receipt. Do not retry without checking for a prior submission. Duplicate protection is based on the posting URL. Different URLs for a reposted job may appear separately.
8. For manual roles use **Prepare files** and **Open posting**. Hosted employer pages, account-based boards and arbitrary pasted links require manual completion. Batch autofill skips manual roles. The app cannot guarantee coverage or submission to all jobs.

## Local files

The installation lives in `%LOCALAPPDATA%\CareerDesk`. The code in Documents is a working copy. The running program uses the Python files installed alongside the private runtime. Personal files in the installation are ordinary local files, accessible to your Windows account.

- `data/profile.yaml` contains the editable profile. Education can be edited here while the app is closed. The starting profile omits date of birth, age, street address, photo, the ambiguous CompTIA label, the unsupported five-year summary and the generic LinkedIn homepage. The overlapping employment dates follow the provided history.
- `data/jobs.sqlite` holds postings, statuses and source health. Back up the data directory while the program is closed. Avoid committing or sharing data or logs.
- `data/original.pdf` holds the last imported résumé. **Use my PDF** accepts a searchable PDF up to 12 MB and 10 pages. Imported files are sent unchanged when applying. Recognized skills affect scoring. Contact fields, work history and letters remain separately editable. **Use tailored PDF** switches back to local generation. The original copy remains on disk.
- `data/applications` holds generated files. `data/exchange` holds optional job exports. **Local integrations → Export current results** exports job data only. Imports from supported JSON listing formats add manual postings.
- `runtime` is an isolated Python 3.12 environment. `sources` contains shallow Git clones, including the sparse Browserbase template checkout. No separate accounts, Docker services or secret files from those projects are needed.

## Integration details

| Local source | Use |
| --- | --- |
| [AIHawk](https://github.com/11844/Auto_Jobs_Applier_AIHawk) 1cecff3 | Reads the example résumé schema for profile sections. The local profile uses a subset of its YAML format plus CareerDesk fields. |
| [AutoApply AI](https://github.com/Rayyan9477/AutoApply-AI-Agentic-Browser-Automation-for-Job-Search) 0deef8e | Reads the ATS alias dictionary without running the backend. Imports and exports listing JSON. |
| [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search) babd344 | Runs the pinned job key helper for canonical names and export keys. Adds a posting identifier to distinguish different requisitions. |
| [Career Ops](https://github.com/career-ops-hq/career-ops/tree/main/employers) 1f2d03d | Reads its employer registry locally. Registry by Career Ops contributors, CC BY 4.0, filtered to Greenhouse, Lever and Ashby with EU-region entries omitted. See employers/LICENSE and THIRD_PARTY_NOTICES.md for attribution. |
| [Browserbase templates](https://github.com/browserbase/templates) 30e2295 | Reads Python JobInfo schema for JobsData export. Python and TypeScript examples are downloaded. Local Playwright implements the application flow without using the cloud demo or its test identities. |

[Tsenta](https://tsenta.com/) and [FastApply](https://fastapply.co/us) were product references. There is no login, data sync or subscription integration with either service. All upstream projects retain their own terms. Keep the source versions pinned since upstream changes can break schema and digest checks.

## Maintenance

From the installation folder, run `runtime\Scripts\python.exe test_app.py` for offline tests using a temporary database and intercepted browser requests. Use `runtime\Scripts\python.exe desktop.py` for console diagnostics. The application needs the local Python 3.12 base installation, its runtime and the listed source folders. No startup or scheduled tasks are registered.
