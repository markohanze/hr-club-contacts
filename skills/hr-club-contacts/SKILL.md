---
name: hr-club-contacts
description: Find PUBLIC contact details (e-mail, phone, website, source URL) of Croatian sports clubs, associations, federations and event organisers - klub, udruga, savez, društvo, zajednica sportskih udruga, organizator turnira or natjecanja. Use when the user asks for a kontakt, e-mail, mail, broj telefona or adresa of a Croatian club or association, wants a contact list of clubs in a sport, city or županija, or needs the organiser of a turnir, natjecanje, raspis or propozicije. Searches official registers and federation directories first, then the club's own site, and records source and confidence for every contact. Public business contacts only.
license: MIT
metadata:
  author: auratis
  version: "1.0.0"
---

# hr-club-contacts

Find **public, organisational** contact details of Croatian clubs and
associations, with a source URL and a confidence level for every value.

## When to use

- "Nađi kontakt / e-mail / broj od NK ..., ŠRD ..., udruge ..."
- "Napravi listu kontakata svih šahovskih klubova u Splitsko-dalmatinskoj županiji"
- "Tko organizira turnir X, ima li raspis s kontaktom?"
- Building or checking a contact list for clubs in one sport, city or county.

## Workflow

1. **Pin down the entity.** Full official name, town, sport. Club names repeat
   across Croatia (many "NK Mladost", "ŠRD Lubin"), so confirm the town and, if
   possible, the OIB or registration number from a register.
2. **Official sources first** (see `references/sources.md`):
   Registar udruga RH, the national federation's club directory, the county
   federation or *zajednica sportskih udruga*, then the federation's
   competition documents (raspis, propozicije, glasilo, kalendar PDFs).
   These give the registered address and often the official e-mail/phone
   and the name of the *osoba ovlaštena za zastupanje*.
3. **Club's own website.** Run the extractor on it:
   ```bash
   python3 ~/.claude/skills/hr-club-contacts/scripts/extract_contacts.py https://www.klub.hr
   ```
   It reads the page plus up to 4 likely sub-pages (kontakt, impressum,
   o-nama, o-klubu, uprava ...) and up to 2 linked raspis/propozicije PDFs,
   decodes obfuscated and Cloudflare-protected e-mails, normalises phone
   numbers to `+385 ...` and reports on which page each value was found.
   Options: `--csv`, `--max-pages N`, `--no-pdf`, `--delay S`, `--file urls.txt`.
   Exit code 0 = contacts found, 1 = none found, 3 = site not reachable or
   blocked by robots.txt (then do not scrape it, use other sources).
4. **Tournament / event portals** for organisers of a specific event
   (turniri.hr, djecjinogomet.com, crofutsal.com, sahovskiturniri.com,
   runners.hr / prijave.run, federation calendars).
5. **Facebook / Instagram page "About"** only as a last resort, and only to
   read what the club itself publishes there. Do not log in to see more.
6. **Cross-check and grade** every contact:
   - **high**: on an official register/federation page or the club's own
     kontakt page, or the same value on two independent sources;
   - **medium**: only in one document (raspis, glasilo) or only on the
     club's site outside the kontakt page;
   - **low**: only on social media, an aggregator or an old document
     (more than ~2 seasons old).
7. **Report** in a table: club, town, sport, e-mail, phone, website, source
   URL(s), confidence, date checked. Prefer generic organisational inboxes
   (`info@`, `tajnik@`, `ured@`, the club's own domain); the extractor marks
   these `generic` and person-name addresses `named`. Include a `named`
   address or a personal mobile only when it is published as the club's
   official contact (e.g. tajnik on a kontakt page or in a raspis) and say so.

## Learn from every run

- **Before searching**, read `references/lessons.md`: it lists sources that
  already proved good or dead per sport and county, and known pitfalls.
- **Go one level down**: national federation → county federation → city/
  municipal *zajednica sportskih udruga*. Small and village clubs are only on
  the lower levels. County *Registar sportskih djelatnosti* PDFs list all clubs.
- **Log competition sources on the way**: any calendar, raspis, najava or
  tournament portal you meet goes to the competition-sources list (url, sport,
  county, what it contains, how often, whether it shows organiser contact).
- **After the run**, add a dated section to `references/lessons.md` with new
  good sources, dead/blocked ones, and new pitfalls. Keep it concise.

## Rules

- Public business/organisational contacts only. Never infer, guess or
  combine data to produce a private person's contact (no guessing
  `ime.prezime@` patterns, no private social profiles).
- Respect robots.txt, rate limits and terms of use; the script waits 1 s
  between requests by default. Never bypass logins, paywalls or CAPTCHAs.
- Always keep the source URL so every value can be checked and removed on
  request (GDPR). Do not store more than the task needs.
- If a contact cannot be found, say so and name the sources checked rather
  than inventing one.

## Files

- `scripts/extract_contacts.py` - stdlib-only extractor (Python 3.9+).
  Optional PDF text via `pdftotext` (poppler) or `pip install pypdf`.
- `references/sources.md` - where to look, by sport and source type.
- `references/lessons.md` - proven and dead sources per county/sport and
  pitfalls from real runs; read first, update after every run.
