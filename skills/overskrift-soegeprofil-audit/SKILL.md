---
name: overskrift-soegeprofil-audit
description: "Brug denne skill når brugeren vil have et eftersyn, audit, kvalitetstjek eller review af en søgeprofil i Overskrift.dk, eller spørger om en søgning er god nok, rammer rigtigt, larmer eller mangler noget. Trigger på profilnavn plus ord som audit, eftersyn, kvalitet, støj, falske hits, dækning, forbedre søgestreng."
license: MIT
compatibility: "Kræver Python 3.9+ og adgang til Overskrifts MCP-værktøjer (list_search_terms, get_media_hits) på https://www.overskrift.dk/mcp-server."
metadata:
  version: "1.1"
  author: Overskrift.dk
---

# Audit af Overskrift-søgeprofil

Et eftersyn af en søgeprofil svarer på tre spørgsmål: er søgestrengen teknisk korrekt, rammer den det den skal, og mangler den noget. Output er en rapport i chatten. Ingen filer, medmindre brugeren beder om det.

## Sprogbrug over for kunder

Denne skill bruges af Overskrifts kunder, som arbejder med medieovervågning og ikke med søgeteknologi. Rapporten skal kunne læses uden kendskab til, hvad der ligger bag en søgning. Skriv derfor funktionelt og konkret.

**Undlad teknologinavne.** Nævn ikke navne på databaser, søgemaskiner, indekseringsmotorer, biblioteker, analyzere, tokenizers, query-sprog eller leverandører, hverken i rapporten, i mellemregninger eller i forslag til brugeren. Skriv heller ikke "det virker som i <produkt>" eller "svarer til <produkts> syntaks". Navnene siger ikke brugerne noget og leder opmærksomheden væk fra det, de skal bruge rapporten til: at vurdere om søgningen rammer rigtigt. Skillen beskriver desuden kun, hvordan søgningen opfører sig i data, ikke hvordan den er bygget.

Beskriv i stedet adfærd funktionelt og observeret:

| Skriv ikke | Skriv i stedet |
|---|---|
| "<produkt> splitter på bindestreg" | "søgningen ser ud til at behandle bindestreg som ordadskiller" |
| "indekset er bygget på <produkt>" | "Overskrifts indeks over medieomtaler" |
| "analyzeren stemmer ikke ejefald" | "ejefaldsformen bliver ikke fanget af frasen" |

Når du udleder noget om, hvordan søgningen opfører sig, så præsentér det som en observation fra data plus en test, brugeren kan køre, ikke som viden om et bestemt produkt. Spørger brugeren, hvad der ligger bag, så svar at skillen beskriver søgningens adfærd og ikke den tekniske opbygning, og at spørgsmål om platformen kan rettes til Overskrift.

Id'er på søgninger og hits har heller ingen betydning for en kunde. Brug søgetitler, søgetermer og titler og indhold fra resultater, men ikke id'er.


## Stier og filer

- `SKILL_DIR`: mappen hvor denne SKILL.md ligger. Den kan være skrivebeskyttet
  og deles med andre. **Skriv aldrig filer dertil.**
- En arbejdsmappe, du selv opretter til auditten. Rådata og mellemfiler ligger
  her, og alle kommandoer køres herfra.

```bash
SKILL_DIR=/sti/til/overskrift-soegeprofil-audit   # tilpas
mkdir -p ./audit-arbejde && cd ./audit-arbejde
```

Overskrifts MCP-værktøjer omtales her ved deres korte navne, `list_search_terms`
og `get_media_hits`. Din agent kan vise dem med et præfiks. Har du ikke adgang
til dem, så bed brugeren tilføje Overskrifts MCP-server,
`https://www.overskrift.dk/mcp-server`, som connector eller MCP-server i din agent
og logge ind med sin Overskrift-konto.

## Reference-filer

- `references/soegesyntaks.md`: søgesyntaks, operatorernes rækkevidde og de
  hyppigste fejl. **Læs altid hele filen før trin 1**, resten af arbejdsgangen
  forudsætter den.
- `references/kendte-begraensninger.md`: læs før du skriver rapporten i trin 10,
  og skriv de begrænsninger der gælder, i rapporten.

## Arbejdsgang

Al deterministisk logik ligger i `$SKILL_DIR/scripts/overskrift_audit.py`, som har syv kommandoer: `lint`, `prepare`, `expansions`, `sample`, `mark`, `inspect` og `attribute`. Skriv aldrig ad hoc-kode til parsing, optælling, stikprøveudtræk, opslag på enkelte hits eller procentregning, `inspect` findes netop for at slå enkelte hits op uden at skrive en engangs-python-snippet. Kør scriptet, genskriv det ikke. Din opgave er de kvalitative vurderinger, ikke regnestykkerne.

### 1. Find profilen

Kald `list_search_terms`. Match brugerens navn mod `title`, også delvist. Ved flere kandidater: spørg brugeren hvilken. Notér `id` og `searchterm` ordret.

### 2. Afklar formålet

Formålet afgør hvad der er støj. Rækkefølge:

1. Har du en hukommelse, der gemmes mellem samtaler, så slå profilen op. Formålet kan være noteret fra en tidligere audit.
2. Kan formålet udledes 100 % entydigt af titlen (fx et unikt firmanavn), brug det og skriv i rapporten hvad du har lagt til grund.
3. Ellers: spørg brugeren. Spørg om hvem eller hvad der overvåges, hvad omtalen bruges til, og hvad der udtrykkeligt IKKE er interessant.

Når brugeren har oplyst formålet, og du har en sådan hukommelse, så gem det i samme tur, så næste audit ikke skal spørge igen, fx som `Formål med søgeprofilen "<titel>" (id <id>): <formål>`.

### 3. Hent rådata

Kald `get_media_hits` med `term` = profilens id, `date_from` = 30 dage siden, `date_to` = i dag (YYYY-MM-DD).

Er det samlede antal hits for hele perioden (ikke kun den første side) under 50, udvid perioden og hent igen: 90 dage, så 180, så 365. Stop ved 50 hits eller ved 365 dage. Er der stadig under 50 hits på et år, kør auditten alligevel og skriv tydeligt i rapporten at datagrundlaget er spinkelt.

En aktiv profil kan returnere flere millioner tegn på en måned. Læs aldrig rådata ind i sin helhed. Få dem i stedet på fil, i denne rækkefølge:

1. **Brug `_meta.download_url`, hvis svaret har den, og du kan hente filer** (kodekørsel og netadgang). Den indeholder hele resultatet og er kun gyldig i ca. 15 minutter:
   ```bash
   curl -sSf -o raa.json "<download_url>"
   ```
2. Har din agent selv gemt svaret som en fil, fordi det var for stort, så brug den filsti direkte i næste trin.
3. Ellers: hent alle sider med `offset=_meta.paging.next_offset`, indtil `has_more` er `false`, og gem hver side som sin egen fil (`raa1.json`, `raa2.json` ...). Teksterne er forkortede i sider, så nævn det i rapporten.

Flere perioder eller sider kan gives til scriptet samlet. Dubletter fjernes på url.

### 4. Kør lint

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" lint '<søgestrengen ordret>'
```

Scriptet finder disse fejl: ubalancerede anførselstegn, ubalancerede parenteser, `*`, `+` eller `-` brugt som operator inde i en frase, `*` der ikke står sidst i termen, og `+` eller `-` efterfulgt af mellemrum. Bemærk at en bindestreg midt i et ord, fx `"Laila Bøgh-Pedersen"`, er almindelig ortografi og ikke en fejl. Kun en `+` eller `-` i starten af et ord inde i frasen flagges.

Derudover giver scriptet advarsler: dubletter, termer der allerede dækkes af et wildcard, wildcard-stammer på tre tegn eller derunder, og overflødigt whitespace.

Advarslen `blandet_operator` er en særlig sag. Den udløses kun når et `+` står på topniveau samtidig med frie OR-termer, altså den situation hvor de frie termer ikke udvider resultatsættet. Den udløses IKKE af `(+x +y)`, hvor plusserne sidder inde i en gruppe, for det er normal opsætning. Får du advarslen, så mål det empirisk i trin 6 før du kalder det en fejl. Scriptets lint fanger derimod IKKE `+(A +(B C))`-fejlen beskrevet i `references/soegesyntaks.md`, den ser syntaktisk gyldig ud. Den skal findes ved manuel læsning af parentesstrukturen plus empirisk test i trin 6, hver gang du enten reviderer en profil eller selv skriver en ny gren.

### 5. Byg det kompakte datasæt

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" prepare raa.json [raa2.json ...] --out hits.jsonl
```

Dette fjerner markeringstags men gemmer de markerede tekststumper i feltet `m`, fjerner dubletter på url, normaliserer kildenavne og skærer uddraget ned til 160 tegn som standard. Resultatet er én kompakt linje pr. hit, som resten af arbejdsgangen bygger på. Skriv aldrig `hits.jsonl` i hånden.

### 6. Se hvad udtrykkene faktisk rammer

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" expansions --term '<søgestrengen>' --raw raa.json [raa2.json ...]
```

Dette er det trin der typisk finder de reelle problemer. Scriptet folder grupper ud, tager hvert udtryk for sig og viser hvilke ordformer i resultatsættet der faktisk udløste et match. Hver overskrift fortæller også udtrykkets rolle: `or`, `obligatorisk`, `krav i gruppen ...`, `en af flere i gruppen ...` eller `stopord`. Læs rollen, før du fortolker tallene.

Standardvisningen viser 15 former pr. udtryk, plus alt der er markeret til gennemsyn. Er det ikke nok til at vurdere et wildcard med mange former, brug `--vis 30`. Gå ikke højere end nødvendigt, den lange hale af enkelt-hit-former ændrer sjældent konklusionen.

Læs de fire ting det svarer på:

- **Wildcards**: hvilke former stammen har ramt, hvor mange hits hver form står for, og hvor mange hits der udelukkende hviler på netop den form. Kolonnen "eneste form" er den vigtige: en form med mange eneste-hits bærer resultatsættet, en form med nul kan fjernes uden tab.
- **Termer uden wildcard**: former der ligger tæt på termen men ikke er dækket af den. Det er kandidater til dækningshuller, fx bøjninger og sammensætninger.
- **Stopord**: former der er sluppet igennem alligevel, typisk ejefald eller sammenskrivning. Står der LÆK, er stopordet ufuldstændigt, og det skal med i rapporten.
- **Til gennemsyn**: former der ligner tilfældige tegnfølger fra forkortede links, plus listen over de hits der udelukkende hviler på dem.

**Markeringen "til gennemsyn" er en indikation, ikke en dom.** Heuristikken bygger på cifre, skift mellem store og små bogstaver og vokalandel, og den tager fejl begge veje: den kan markere et legitimt socialt handle med mange konsonanter, og den fanger ikke alt. Brug `inspect` til at slå de markerede hits op og se konteksten, før noget kaldes støj i rapporten. Afvis frit scriptets markeringer, det er meningen.

Har strengen `+`-termer, så tjek dem mod deres rækkevidde, ikke mod hele resultatsættet:

- Et `+` på topniveau, altså rollen `obligatorisk`, skal matche stort set alle hits. Gør det ikke det, virker operatoren ikke som forventet, og det skal med i rapporten.
- Et `+` med rollen `krav i gruppen ...` skal IKKE matche alle hits. Grenen er sideordnet, og de øvrige udtryk henter deres egne hits. Mål i stedet hvad grenen bidrager med: findes der hits der kun kan komme derfra, og findes der hits fra de frie termer som ikke opfylder gruppens krav. Er svaret ja til det sidste, opfører søgningen sig som forventet.
- Vær særligt opmærksom hvis et udtryk der efter din læsning burde være et krav sammen med et andet (fx et brand-navn der skal optræde sammen med en produktkategori), i stedet rapporteres med rollen `en af flere i gruppen ...` eller `or`. Det er symptomet på `+(A +(B C))`-fejlen: A er blevet en fri OR-alternativ i stedet for et krav. Løsningen er at omskrive til `(+A +(B C))`, se afsnittet om operatorernes rækkevidde i `references/soegesyntaks.md`.

### 7. Vurdér relevansen

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" sample --hits hits.jsonl --n 120 --out sample.jsonl
```

Udtrækket er stratificeret: proportionalt pr. kanal og spredt jævnt over perioden. Er der 120 hits eller færre, så brug hele `hits.jsonl` i stedet og spring stikprøven over.

120 er standarden og er nok til en stabil vurdering i langt de fleste tilfælde. Gå kun op til `--n 200` hvis den første gennemgang giver en støjprocent der ligger tæt på 20 % eller 50 %, grænserne der afgør anbefalingen i trin 8, og hvor et bredere datagrundlag reelt kan ændre konklusionen. Er støjprocenten tydeligt lav, tydeligt høj, eller er der under to hits i spil pr. udtryk, er 120 rigeligt.

Kommandoen udskriver én kompakt linje pr. hit, uden fast kolonnebredde: `id kanal|kilde|titel|uddrag`.

Gå listen igennem og afgør for hvert hit, om omtalen er relevant i forhold til formålet fra trin 2. Vær særligt opmærksom på de indeks, trin 6 markerede. Er uddraget for kort til at afgøre noget, brug `inspect` til at hente den fulde tekst i stedet for at gætte:

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" inspect --raw raa.json [raa2.json ...] --ids 27,44,89
```

Dette printer renset titel, kilde, dato, url og fuld tekst for de angivne id'er, id'erne er de samme som i `hits.jsonl`/`sample.jsonl`. Brug den i stedet for at skrive python til at læse `raa.json` selv, den er hurtigere at læse og fylder mindre.

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" mark --hits sample.jsonl --noise 12,44,88 --unsure 7,9
```

Alt der ikke nævnes bliver relevant. Støj betyder et hit der matcher teknisk, men ikke handler om det brugeren overvåger. Usikre tælles ikke med i støjprocenten, men rapporteres separat.

### 8. Kør støjanalysen

```bash
python3 "$SKILL_DIR/scripts/overskrift_audit.py" attribute --term '<søgestrengen>' --hits sample.jsonl [--population <total>]
```

Giv `--population` når du har brugt en stikprøve, så udskrives støjprocenten med usikkerhedsinterval. Er intervallet bredt nok til at det ændrer en anbefaling (fx krydser 20 % eller 50 % grænsen), gå tilbage til trin 7 og øg `--n`. Scriptet fordeler hits og støj pr. udtryk, viser hvilke kilder der bidrager mest støj, og lister hits der ikke kunne attribueres.

Bemærk at `attribute` behandler en hel parentesgruppe som ét samlet udtryk med OR-logik internt, uanset om gruppen reelt indeholder `+`-krav. Tallene for en sammensat gren (fx en hel Abus/iloq/salto-gren i én søgning) fortæller derfor kun noget om grenen som helhed, ikke om de enkelte mærker i den. Brug altid `expansions` fra trin 6 til at forstå fordelingen mellem de enkelte led i en sammensat gren, `attribute` alene er ikke nok til at diagnosticere `+(A +(B C))`-fejlen.

Læs anbefalingskolonnen som beslutningsstøtte, ikke som facit:

- **fjern** betyder at udtrykket kun leverer unikke hits der er støj. Verificér ved at kigge på dem, brug `inspect` på deres id'er
- **indsnævr** betyder høj støjandel, men også unikke relevante hits. Foreslå en frase, en nærhedssøgning eller et stopord i stedet for at slette
- **død** betyder nul hits i perioden. Kan være en stavefejl, et for snævert wildcard, eller bare et navn der ikke har været omtalt. Afgør ud fra termen selv, og lad tvivlen komme termen til gode. En sæson- eller begivenhedsterm kan være død uden for sæsonen og livlig i den, så tjek en periode hvor den burde være aktiv, før du foreslår at fjerne den. Er et udtryk et velkendt firmanavn der er blevet omdøbt eller sammenlagt (fx en fusion), tjek også om den nyere stavemåde (ofte sammenskrevet, fx "dormakaba" i stedet for "Dorma Kaba") er den der reelt bruges i pressen i dag

Har strengen kun ét eller to udtryk, siger tabellen ikke meget. Så er det trin 6 der bærer analysen, og støjen beskrives bedst grupperet i navngivne klasser med antal.

Stopord kan ikke måles på hentede data, for de har allerede filtreret hits fra. Vurdér dem logisk, og husk lækagen fra trin 6. Et bredt stopord kan desuden fjerne legitime omtaler, så foreslå at gøre brede stopord til fraser eller nærhedssøgninger.

Bemærk: attribution matcher mod titel, uddrag og markeringer, ikke mod hele artikelteksten, og et snævert uddrag (trin 5's 160 tegn) kan i sjældne tilfælde klippe en term midt i et ord og give et falsk match ved uddragets grænse. Virker et enkelt udtryks tal usandsynligt, fx en "død" frase du ved forekommer, dobbelttjek med `inspect` på et par af de relevante id'er før du konkluderer.

### 9. Find dækningshuller

Støj er kun den halve historie. Start med de udækkede former fra trin 6, de er målt i data. Gennemgå derefter systematisk:

- Ejefaldsformer af alle navne i anførselstegn, jf. konventionen i `references/soegesyntaks.md`
- Stavevarianter, bindestreg mod mellemrum, med og uden accent, dansk mod engelsk navn
- Almindelige fejlstavninger af navnet
- Forkortelser og fulde navne, begge veje
- Domænenavne og URL-stumper, fx `"eksempelforening.dk"`
- Sociale handles og hashtags
- Centrale personer knyttet til organisationen, direktør, formand, talsperson
- Produktnavne, kampagnenavne, arrangementsnavne
- Entiteter der optræder gentagne gange i de relevante hits uden at stå i søgestrengen. Det er det stærkeste empiriske signal om et hul, og det kan tælles: opgiv hvor mange af hittene der nævner navnet

Foreslå kun termer du kan begrunde. Marker hvert forslag med forventet risiko for støj. Er et foreslået navn knyttet til en post der kan skifte, fx en formand på valg, så skriv det som en note til profilen.

### 10. Skriv rapporten

Struktur, i denne rækkefølge:

1. **Profil og datagrundlag**: titel, id, periode, antal hits, kanalfordeling, om der er vurderet alle eller en stikprøve, og stikprøvens størrelse
2. **Formål lagt til grund**: én til to sætninger, så brugeren kan korrigere
3. **Fejl i søgestrengen**: fejl først, så advarsler. Er der ingen, skriv det i én linje
4. **Støj pr. udtryk**: tabellerne fra trin 6 og 8, med din fortolkning under. Grupér gerne støjen i navngivne klasser med antal
5. **Støjkilder**: hvilke medier eller kanaler der står for støjen
6. **Dækningshuller**: forslag med begrundelse og støjrisiko
7. **Revideret søgestreng**: kun hvis der er fundet fejl eller målbar støj. Ellers en kort blåstempling. Læg den nye streng i en kodeblok, klar til indsættelse, og list ændringerne punkt for punkt med begrundelse. Før du afleverer en revideret streng, kør trin 6 (`expansions`) på DEN NYE streng, ikke kun den gamle, og bekræft at hvert tiltænkt obligatorisk led reelt opfører sig som et krav og ikke som en fri OR-alternativ, jf. faldgruben under "Operatorernes rækkevidde" i `references/soegesyntaks.md`. At foreslå en streng uden denne kontrol er den hyppigste kilde til fejl i selve rapporten. Sig eksplicit at skill'en ikke kan gemme strengen i Overskrift, det skal brugeren selv gøre, og at det faktiske antal hits i Overskrifts egen optælling bør tjekkes før strengen gemmes, især hvis reviderede led stadig bruger brede kontekstord
8. **Forbehold**: datagrundlagets størrelse, stikprøveusikkerhed, hits der ikke kunne attribueres, stopord der ikke kan måles, støj der ikke kan fjernes med en søgestreng, og at `+` i Overskrift virker på hele dokumentet og derfor ikke garanterer nærhed mellem to krævede ord

Stilregler: dansk, konkret, ingen tankestreg. Brug komma, kolon eller linjeskift i stedet. Ingen ros uden dækning. Er profilen god, så sig det kort og lad være med at opfinde forbedringer. Overhold reglen om sprogbrug og teknologinavne i hele rapporten.

En særlig regel om påstande: når du siger, at et udtryk ikke virker som brugeren tror, skal påstanden være målt, ikke udledt af syntaksen. Skriv tallet der viser det. Kan du ikke måle det, så skriv det som et åbent spørgsmål med en test brugeren kan køre.
