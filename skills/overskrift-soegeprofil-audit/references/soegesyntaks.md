# Søgesyntaks i Overskrift

Søgestrengen er en boolsk søgning mod Overskrifts indeks over medieomtaler. Der skelnes ikke mellem store og små bogstaver.

| Element | Betydning |
|---|---|
| `ord ord2` | Mellemrum er OR. Et hit skal matche mindst ét udtryk |
| `"flere ord"` | Frase, matcher ordene i rækkefølge |
| `"a b"~4` | Nærhedssøgning, a og b inden for 4 ord |
| `stamme*` | Wildcard-suffiks, kun i slutningen af en term |
| `+term` | Obligatorisk, skal forekomme |
| `-term` | Stopord, udelukker hittet |
| `(a b)` | Gruppe uden operator: en sideordnet OR-gren på linje med de øvrige udtryk |
| `(+a +b)` | Gruppe der kræver både a og b, men kun inden for grenen. Grenen selv er sideordnet |
| `+(a b)` | Gruppen er obligatorisk, og inden i den er a og b sideordnede |
| `-(a b)` | Stopordsgruppe, udelukker hits med a eller b |

**Operatorernes rækkevidde.** Det her er den hyppigste kilde til fejllæsning, så vær præcis:

- Et `+` på topniveau er et krav til hele søgningen. Står der `A B +C`, kommer der kun hits med C, og A og B udvider ikke resultatsættet.
- Et `+` inde i en gruppe uden egen operator er kun et krav inden for den gruppe. `A B C (+x +y)` betyder A eller B eller C eller (x og y). De frie termer virker uafhængigt af x og y.

En søgestreng med `(+x +y)` er altså helt normal opsat, ikke en fejl. Konkludér aldrig, at frie termer er sat ud af kraft, uden at have målt det: tjek om der findes hits der matcher en fri term uden at opfylde kravene i gruppen. Findes de, virker de frie termer.

**En hyppig og alvorlig fejl, både at finde i eksisterende profiler og selv at undgå når du foreslår en ny streng**: `+` skal stå direkte foran hvert enkelt obligatorisk led, ikke foran en parentes der blander et frit og et obligatorisk led. `+(A +(B C))` betyder IKKE "A og (B eller C)". Det betyder at hele parentesen er obligatorisk som gren i den ydre søgning, men internt i parentesen er `A` og `+(B C)` to sideordnede OR-alternativer uden nogen reel binding mellem dem. Resultatet er at `A` alene er tilstrækkeligt, og at `B` eller `C` alene ligeledes er tilstrækkeligt, uafhængigt af hinanden, stik imod hensigten. Den korrekte struktur for "A og (B eller C)" som én gren i en større søgning er `(+A +(B C))`: ingen `+` foran selve den ydre parentes, men et `+` foran hvert af de to led der reelt skal opfyldes sammen. Denne fejl er særlig farlig fordi den ikke giver en lint-fejl eller advarsel, den ser syntaktisk gyldig ud. Test den derfor altid empirisk i trin 6, både når du reviderer en eksisterende streng og når du selv forfatter en ny: tjek at det tiltænkte hovedudtryk (A) reelt optræder i praktisk talt alle hits fra den gren, ikke kun i nogle. Optræder det ikke i næsten alle, er grenen sandsynligvis blevet en fri OR i stedet for et AND-krav. Skriv aldrig et forslag til en ny eller revideret søgestreng uden selv at have kørt `expansions` og `attribute` på strengen (eller en tilstrækkelig del af den) og bekræftet mønstret, en visuel gennemlæsning er ikke nok, denne fejl er nem at overse selv ved omhyggelig korrekturlæsning.

**Bredt anvendte, polyseme danske ord er farlige som kontekstled i en `+`-gruppe.** Ord som `nøgle*`, `kæde*`, `adgang*`, `sikkerh*` og `salto*` optræder i almindeligt dansk sprogbrug i betydninger der intet har med den overvågede virksomhed at gøre: `nøgle*` fanger `nøgleord`, `nøgletal` og `nøglefigur`, `kæde*` fanger `kædedirektør` og enhver anden omtale af en butikskæde, `adgang*` og `sikkerh*` er almindelige ord i enhver kommunal dagsorden eller nyhedsartikel. Et krav som `+Abus +(nøgle* kæde*)` beskytter ikke fuldt ud mod dette, for `+` i Overskrift virker på hele dokumentet, ikke på sætnings- eller afsnitsnærhed. En lang artikel eller en samleside kan sagtens nævne Abus ét sted og "nøgleordet" et helt andet sted uden sammenhæng, og hittet tælles alligevel med. Foretræk derfor specifikke sammensætninger frem for de brede rødder, fx `nøgleboks*` i stedet for `nøgle*`, `kædelås*` i stedet for `kæde*`, `adgangskontrol*` i stedet for `adgang*`, `sikringsanlæg*` i stedet for `sikkerh*`. Nævn altid i rapporten, når en revideret streng stadig bruger et bredt ord som kontekst, at `+` ikke garanterer nærhed, og at en test af det faktiske antal hits i Overskrift derfor er nødvendig før strengen gemmes, uanset hvor fornuftig strukturen ser ud på papiret.

Konvention hos brugeren: personnavne i anførselstegn sættes altid op med ejefaldsvariant ved siden af grundformen, fx `"Hans Peter Hansen" "Hans Peter Hansens"`. Samme konvention gælder stopord: et stopord i én form fanger ikke nødvendigvis ejefald eller sammenskrivning.
