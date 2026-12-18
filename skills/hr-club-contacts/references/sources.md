# Where to find contacts of Croatian clubs and associations

Work top-down: official registers and federations are the most reliable and
usually give the registered address, OIB and representative. Record the
source URL for every value.

## 1. Official registers

| Source | What it gives | Notes |
|---|---|---|
| **Registar udruga RH** - registri.uprava.hr | Official name, OIB, registration no., seat (address), persons authorised to represent, goals | Search by name or town. Confirms the club exists and is active, and resolves duplicate names. Usually no e-mail. |
| **Registar neprofitnih organizacija** (Ministarstvo financija) | OIB, status, financial reports | Useful to check that an association is active. |
| **Registar sportskih djelatnosti** / HOO (hoo.hr) members | National federations and their sites | Entry point to every sport's directory. |
| **Zajednice sportskih udruga** (city/county sports federations, e.g. szgp.hr, Zagrebački sportski savez, Splitski savez sportova) | Member club lists, often with e-mail, phone and address | Very good for one city or county across all sports. |

## 2. National and county federations, by sport

| Sport | Where | Tips |
|---|---|---|
| Football | **HNS** (hns.family, formerly hns-cff.hr), county football associations (ŽNS/NS, e.g. zns.hr) | County associations publish a weekly **glasilo / službeno glasilo** PDF with fixtures, club officials and often contacts; HNS Semafor lists clubs by competition. |
| Sea sport fishing | **HSSRM** (hssrm.hr) | Club detail pages list address, e-mail, phone and president; the competition **kalendar** PDFs name organising clubs. |
| Freshwater fishing | **ribolovni-savez.hr** (HŠRS; hsrs.hr is dead) and county fishing associations (županijski ŠR savezi) | Popis ovlaštenika (xlsx, filter out companies and institutions), county federation contacts, competition calendar xlsx. Member ŠRD lists are on county federation sites. |
| Hunting | **Hrvatski lovački savez** (hls.com.hr) and county hunting associations (lovački savezi županija) | Lovačka društva are listed per county association. |
| Chess | **HŠS** (hrvatski-sahovski-savez.hr), **sahovskiturniri.com**, chess-results.com | Tournament *raspis* documents (`Dokument.ashx?id=N` on HŠS-type sites) and chess-results "UploadData" attachments contain organiser e-mail and phone. |
| Judo | judo.hr | Club directory by county. |
| Sailing | hjs.hr (Hrvatski jedriličarski savez) | Club list with contacts; regatta notices name organisers. |
| Running | runners.hr, prijave.run, federation calendars | Race *raspis* pages give organiser name, e-mail and phone. |
| Other sports | Find the federation via HOO members list | Look for "Klubovi", "Članice", "Imenik", "Adresar". |

## 3. Event and tournament portals

- **turniri.hr** - youth and amateur tournaments (organiser and contact person)
- **djecjinogomet.com** - children's football tournaments
- **crofutsal.com** - futsal competitions and clubs
- **sahovskiturniri.com**, **chess-results.com** - chess
- **runners.hr / prijave.run** - running races

Competition documents (raspis, propozicije, pozivnica, bilten, glasilo) are
often PDFs. The extractor reads up to 2 linked PDFs per site if `pdftotext`
or `pypdf` is installed; you can also pass a PDF URL directly.

## 4. The club's own website

Look at the footer and these pages: **kontakt / kontakti / contact,
impressum, o nama / o klubu, uprava / tijela kluba, udruga**. The extractor
does this automatically (start page + up to 4 contact sub-pages, same domain,
follows a redirect to a new domain).

Typical issues it handles: `info [at] klub [dot] hr`, `(et)`, `[točka]`,
HTML entities, Cloudflare e-mail protection, `mailto:` with URL encoding,
JavaScript string concatenation and CSS-reversed text.

## 5. Social media (last resort)

Facebook / Instagram page **About / Informacije** section, only what the club
publishes publicly. No login, no private profiles, no messaging people to
obtain data. Grade such contacts **low** unless confirmed elsewhere.

## Confidence

- **high** - register/federation page or the club's own kontakt page, or two
  independent sources agree
- **medium** - one document (raspis, glasilo) or elsewhere on the club site
- **low** - only social media, aggregator, or a document older than ~2 seasons

## Pitfalls

- Duplicate club names: always confirm town (and OIB from Registar udruga).
- Old domains (e.g. `@ri.htnet.hr`, `@inet.hr`, `@net.hr`) are often still
  published but may be dead; prefer the club's current domain.
- Federation PDFs list volunteers' personal mobiles: include only when the
  document presents the number as the club's/organiser's official contact.
- Sites behind `Disallow: /` in robots.txt: do not scrape; use the
  federation or register instead.
