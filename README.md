# hr-club-contacts

An open-source agent skill (Claude Code / Agent Skills format) that finds the
**public** e-mail addresses and phone numbers of Croatian sports clubs,
associations and federations (*klub, udruga, savez, društvo*) and event
organisers (*turnir, natjecanje, raspis*), with a source URL and confidence
level for every contact.

- `SKILL.md` tells the agent **where to look and in which order**: official
  registers (Registar udruga RH), national and county federations, their
  raspis / glasilo / kalendar PDFs, tournament portals, the club's own site,
  social media only as a last resort.
- `scripts/extract_contacts.py` is a polite, standard-library-only extractor
  for a club's website.

## What the extractor does

- Reads the start page plus up to 4 likely contact sub-pages on the same site
  (kontakt, impressum, o-nama, o-klubu, uprava ...), follows a redirect to a
  new domain, and optionally up to 2 linked raspis/propozicije PDFs.
- Finds e-mails in `mailto:` links and text, and decodes obfuscation:
  `[at]`, `(at)`, ` at `, `(et)`, `[dot]`, `[točka]`, HTML entities,
  URL encoding, **Cloudflare e-mail protection**, JavaScript string
  concatenation and CSS-reversed text.
- Finds phones in `tel:` links and text and normalises Croatian numbers to
  `+385` format (mobile 091/092/095/097/098/099, Zagreb 01, area codes
  020-023, 031-035, 040, 042-044, 047-049, 051-053). Handles `091/234-5678`,
  `+385 (0)1 234 5678`, `00385 ...`, `385 91 ...`; rejects dates, years,
  OIB, IBAN and postal codes.
- Marks e-mails as `generic` (info@, tajnik@, ured@ ...) or `named`
  (ime.prezime@) so organisational inboxes can be preferred.
- Lists the page every value was found on, plus Facebook/Instagram links.
- Respects `robots.txt`, waits 1 s between requests, uses a clear
  User-Agent, 15 s timeout, 5 MB page limit. Never logs in or bypasses
  CAPTCHAs.

Python 3.9+, no dependencies. PDF text is read if `pdftotext` (poppler,
`brew install poppler`) or `pypdf` (`pip install pypdf`) is available;
otherwise PDFs are skipped and reported as such.

## Install

```bash
git clone https://github.com/markohanze/hr-club-contacts.git
mkdir -p ~/.claude/skills
cp -R hr-club-contacts/skills/hr-club-contacts ~/.claude/skills/
```

For a single project, copy it to `.claude/skills/` inside that project
instead. Claude picks the skill up automatically when you ask for contacts
of a Croatian club or association.

## Usage

Ask the agent, e.g.:

> Nađi službeni e-mail i telefon ŠRD Lubin iz Splita i navedi izvor.
>
> Make a contact list of all judo clubs in Osijek-Baranja County with sources.

Or run the script directly:

```bash
python3 skills/hr-club-contacts/scripts/extract_contacts.py https://www.hssrm.hr
python3 skills/hr-club-contacts/scripts/extract_contacts.py https://klub1.hr https://klub2.hr --csv > kontakti.csv
python3 skills/hr-club-contacts/scripts/extract_contacts.py --file urls.txt --max-pages 3 --delay 2
```

Example JSON (shortened):

```json
{
  "source_url": "https://www.hssrm.hr",
  "page_title": "HSSRM - HRVATSKI SAVEZ ZA SPORTSKI RIBOLOV NA MORU",
  "emails": [
    {"value": "info@hssrm.hr", "kind": "generic",
     "found_on": ["https://www.hssrm.hr/kontakt"], "methods": ["text"]}
  ],
  "phones": [
    {"value": "+385 51 212 196", "type": "landline", "raw": "051/ 21 21 96",
     "found_on": ["https://www.hssrm.hr/kontakt"]}
  ],
  "social": ["https://www.facebook.com/HrvatskiSavezZaSportskiRibolovNaMoru"],
  "pages_scanned": [{"url": "https://www.hssrm.hr/kontakt", "kind": "html", "status": "ok"}],
  "errors": []
}
```

CSV columns: `source_url, page_title, type, value, found_on`
(type = `email_generic`, `email_named`, `phone_mobile`, `phone_landline`).

Options: `--csv`, `--file`, `--max-pages N` (default 5), `--max-pdfs N`
(default 2), `--no-pdf`, `--delay S` (default 1), `--timeout S`, `-v`.

Exit codes: `0` contacts found, `1` pages read but nothing found,
`2` usage error, `3` nothing could be fetched (network/HTTP error or
blocked by robots.txt).

## Tests

```bash
python3 -m unittest -v
```

## Ethics and legal

This tool is for finding **organisational contacts that clubs and
associations publish themselves**, e.g. to invite them to a tournament or
offer a service.

- Collect only public business/organisational contacts. Do not harvest or
  infer private individuals' data, and do not build profiles of people.
- GDPR applies to named persons' e-mails and phones even when published:
  have a legitimate purpose, keep the source, store only what you need,
  and remove data on request. Follow Croatian/EU rules on unsolicited
  commercial messages.
- Respect `robots.txt`, site terms and rate limits. Do not use the script
  for bulk scraping, and never to bypass logins, paywalls or CAPTCHAs.

## Author and licence

Made by **auratis**. Released under the [MIT License](LICENSE).
Contributions (new sources per sport, parser fixes) are welcome.
