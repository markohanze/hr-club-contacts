# Lessons from real runs (keep this file growing)

After every search run, add what worked, what was dead, and new pitfalls here.
Newest first. Keep entries short and concrete (URL + what it gives).

## Run 3 – 17.12.2026 (ribolov, nogomet, sportske zajednice)

### Best sources found, by type

**Multi-sport member lists (sportske zajednice) – best value, all sports at once**
| Area | Source | Gives |
|---|---|---|
| Istarska | istra-sport.hr (Sportska zajednica Istarske županije), 22 sport pages | name, address, phone, mail, president |
| Međimurska | zsuismz.hr (ZŠUIS Međimurske županije) | 258 clubs by sport, phone of president/secretary, some mail |
| Koprivnica | zsu-kc.hr | 74 clubs; contacts via club pages |
| Varaždin | varazdin-sport.hr | 128 members, names + web (run extractor) |
| BBŽ | szbbz.hr | 217 clubs, names + OIB, no contacts |
| Rijeka | rijeka.hr › sport › sportske udruge i klubovi | ~157 clubs with contacts |
| Split | sss.hr sportski godišnjak (PDF) | ~189 clubs with address, phone, mail |
| PGŽ | sport-pgz.hr sportski godišnjak (PDF) | ~420 clubs, name + place only |
| Karlovac | ksz.hr Članice PDF | 120 clubs with contacts |
| Zaprešić, Sisak, Ivanić-Grad, Kaštela (zsuk.hr), Duga Resa, Ogulin, Vodice, Trogir | city ZŠU pages | lists with contacts |
| Zadar | szgz.hr/o-nama/clanice | 173 names + sport, no contacts |
| Lika | zslsz.hr | names/sport/place |
- **County "Registar sportskih djelatnosti" PDFs** (e.g. sibensko-kninska-zupanija.hr …/RSD_pravne_*.pdf, kazup.hr) list ALL clubs with address and OIB (no phone). Dense table → needs a dedicated parser. Not yet exploited.
- County-level zajednice (KKŽ zs-kkz.hr, Zagrebačka, Grad Zagreb zgsport.hr, Zadarska szzz.hr) list only member federations/city zajednice, not clubs → go one level down.

**Football**
- County associations publish an **adresar** (PDF/DOCX) with club address, phone, mail, president/secretary: NS Osijek, Požeško-slavonska, Ličko-senjska (docx), Karlovačka, Šibensko-kninska, Zadarska 2025/26, PGŽ, Varaždin (članice). Search "adresar klubova" + savez.
- Where no adresar: take all clubs from **propozicije / raspored** of each liga (1.–3. ŽNL, MŽNL) – names only (Brodsko-posavska, SMŽ, Istra).
- Splitsko-dalmatinska adresar is from 2022 → mark "moguće zastarjelo".
- Dead/unreachable: zns-dn.com (Dubrovnik), ns-ng.com (Nova Gradiška); nogometna središta Valpovo, Našice, Đakovo, D. Miholjac have no usable site.

**Freshwater fishing**
- The federation domain is **ribolovni-savez.hr** (hsrs.hr does not respond). It has "Popis ovlaštenika ribolovnog prava" (xlsx) and a table of county federations with contacts, plus the competition calendar xlsx.
- The ovlaštenici list contains NON-clubs (d.o.o., javne ustanove/nacionalni parkovi, Hrvatske šume, obrti, private persons) → filter them out.
- County ŠR savezi with member lists: VSŽ, SMŽ (2012 list), KZŽ, Zagrebačka, Varaždinska, KKŽ (presidents only), BPŽ, Osijek zajednica, ZŠRU Baranje (list is an image), Valpovo, Karlovačka.
- No member list online: Virovitičko-podravska, Zadarska, Splitsko-dalmatinska, Dubrovačko-neretvanska, Požeško-slavonska.
- Name forms to recognise: ŠRD, ŠRU, UŠR, SRU, SRK, KŠR, RŠD, Š.R.D., "Šrd.".

- North/east, more city lists: ZŠU Osijek (osijek.hr adresar docx, 2018 – mark old), ZŠUIS Brodsko-posavske (181, names+place), ZŠU Slavonski Brod (90, names+zastupnik), Požeški športski savez (67, addresses), Samoborski športski savez (names in PDF "plan rada"), ZŠU Vukovar (names), Krapinski sportski savez.
- No club list online: Križevci, Đurđevac (sportdjurdjevac.hr down), Virovitica (sportskazajednica-vtc.hr), Velika Gorica (zsugvg.hr/clanice = logos only), Čakovec (use zsuismz.hr instead).
- Not yet done: Vinkovci, Daruvar, Kutina, Petrinja, Đakovo, Našice, Ludbreg, Prelog, Zabok, municipal zajednice; Makarska, Solin (JS), Metković, Ploče, Korčula, Knin, Drniš, Biograd, Benkovac, Pag, Imotski, Omiš; county single-sport federations (e.g. ks-kckz.hr/popis-klubova, ns-kckz.hr/klubovi).
- **Dedup by name type**: "Nogometni klub „X“" = "NK X", "Športsko ribolovno društvo X" = "ŠRD X" – normalise type words to abbreviations before comparing (158 football duplicates otherwise).
- Lists without a sport column: infer sport from the name (NK, RK, KK, ŠRD, Tae-kwon-do...), else mark "sport nepoznat" – never invent a sport.
- Parallel agents: give each its own temp subfolder; shared scratch files get overwritten.

### Competition / announcement sources (for weekly lead search)
- **turniri.hr** – best for small/village tournaments (4+1, 5+1, zimske lige, memorijali) with organiser and often mobile; robots.txt allows public pages.
- djecjinogomet.com, crofutsal.com, HNS semafor, county ŽNS glasila.
- Local portals with memorial/tournament announcements: sisak.info, zip.com.hr, radioimotski.hr, antenazadar.hr. (epodravina.hr and mnovine.hr block automated access.)
- szgz.hr/manifestacije (Zadar yearly event list with organising clubs), zajednicasportazupanije.hr (DNŽ tournament reports), istra-sport.hr.
- ribolovni-savez.hr Natjecanja (kalendar xlsx) and county ŠR savez calendars (kupovi, lige, memorijali).

### Pitfalls learned
- **Typos in published e-mails** (gmai.com, gamil.com): do NOT fix – leave empty and note it. Never construct addresses.
- **Shared federation contact**: when every club on a page shows the same mail/phone (e.g. Međimurje ŠRD → ssrdmz@…), it is the federation's, not the club's → leave club contact empty, note "zajednicka stranica saveza".
- Lists loaded by JavaScript (zsugm.hr Makarska, szs.hr Solin, registar.szgz.hr) cannot be read with curl → needs a browser; note and move on.
- Lists published as images (ZŠRU Baranje) need OCR/reading the image.
- Abbreviated club names from delegiranja/rasporedi (e.g. "NK HOŠK") must be checked against the full name and town.
- PDF yearbooks parsed heuristically can mangle names/addresses → mark source as yearbook.
- `pdftotext` may be missing → use pypdf.
- Name normalisation before dedup: "Dobrovoljno vatrogasno društvo X" = "DVD X"; "Vatrogasna zajednica grada/općine" = VZG/VZO.

## Run 1–2 – 16.–17.12.2026
- National federations mostly list only top-league clubs; county federations and city zajednice hold the small and village clubs (our best customers).
- Firefighters (DVD) and veterans (branitelji) rarely use e-mail – phone is the key field. Public DVD phone lists exist for Zagrebačka, KZŽ, PGŽ, part of OBŽ, Istra; elsewhere ask the county VZ.
- Lovački savezi: ls.hr-type county pages list all lovačka društva.
- Basketball lower leagues: hks-cbf.hr competition pages list clubs per league.
- Volleyball and chess federations do not publish club contacts.
