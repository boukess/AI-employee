# Freelance launch kit: BOUKE

Everything needed to start selling freelance services. Written 2026-12-04.

| File | What it is |
|---|---|
| [RATES.md](RATES.md) | The rate card: packages from $2,000 to $10,000. **The one place prices live.** The website page and the PDF copy these numbers, so change them together |
| [BOUKE-Services-and-Pricing.pdf](BOUKE-Services-and-Pricing.pdf) | The services guide to attach to emails. Built from `pdf/services.html`; also downloadable at frbouke.com/BOUKE-Services-and-Pricing.pdf |
| [INTRO-EMAIL.md](INTRO-EMAIL.md) | The main outreach email: "I'm a freelancer, could I work on {project} for your company?" |
| [PROFILE.md](PROFILE.md) | Your freelancer profile: headline, bios in three lengths, and paste ready versions for LinkedIn, Upwork, Fiverr and Google Business |
| [EMAILS.md](EMAILS.md) | Cold email drafts for each of the four services, follow ups, and the emails you send after someone books |
| [QUOTE-TEMPLATE.md](QUOTE-TEMPLATE.md) | The consultation call checklist, the quote you send after it, and your standard terms |
| [leads.csv](leads.csv) | A tracker to paste into Google Sheets. One row per business you contact |

Website page: **frbouke.com/hire.html** (also `/hire`). The menu and footer on every page link to it.

## How it works

1. A business finds you (your email, the website, or a profile) and books the **$49 consultation**.
2. On the 45 minute call you use the checklist in QUOTE-TEMPLATE.md.
3. Within two business days you send the written plan and fixed quote.
4. They pay the deposit (see RATES.md for the split), you build, they pay the rest in milestones. The $49 comes off the first invoice if they book within 30 days.

## Your first 7 days

| Day | Do this | Time |
|---|---|---|
| 1 | Fill every `{Your name}` and `{Postal address}` once (find and replace in EMAILS.md). Set up a free booking link (Google Calendar appointment schedule or Calendly) for 45 minute calls and a way to take the $49 (Stripe payment link or PayPal). Paste the booking link where EMAILS.md says `{booking link}` | 1 hr |
| 1 | Paste PROFILE.md into LinkedIn and Google Business. Make Upwork and Fiverr profiles if you want marketplace work too | 1 hr |
| 2 | List 30 local or online businesses in leads.csv. Good signs: an old or slow website, no reply to reviews, a "call us" only site with no form, a busy Instagram with no link to book | 2 hr |
| 3 | For the first 10, look at their site and socials and write the one real thing you noticed in the `noticed` column. If you cannot find one, skip that lead | 1.5 hr |
| 3 | Send Email 1 to those 10, matched to the service that fits what you noticed | 1 hr |
| 4 to 5 | Repeat days 2 and 3 for 10 more each day | 2 hr a day |
| 6 | Send follow up 1 to day 3 leads who did not reply | 30 min |
| 7 | Review: replies, calls booked. Adjust the subject line or the opening if nobody replied | 30 min |

Aim for 10 to 15 new emails a day, not hundreds. Personal emails from a normal Gmail account get read; mass blasts get flagged as spam.

## Sending rules (keep these, they protect your inbox and keep you legal)

- Your real name, BOUKE LLC, a reply address that works, and your postal address in the footer.
- A one line opt out in every cold email. Honor it the same day and mark the row `opted out`.
- Stop the sequence the moment someone replies.
- Never claim a result, client or review you do not have.
- Only email business addresses that are published for business contact.

## Rebuilding the PDF after a price change

Edit `pdf/services.html`, then from this folder:

```bash
node -e "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+process.cwd()+'/pdf/services.html',{waitUntil:'networkidle'});await p.pdf({path:'BOUKE-Services-and-Pricing.pdf',format:'Letter',printBackground:true,preferCSSPageSize:true});await b.close()})()"
```

```bash
cp BOUKE-Services-and-Pricing.pdf ../../dist/
```
