# Overskrift's ai-skills

Åbne, genanvendelige AI-skills med instruktioner, scripts og visuelle assets til Claude, ChatGPT, Copilot, Gemini, Mistral og andre kompatible AI-agenter.

En *skill* er en mappe med en `SKILL.md`, som lærer en AI-agent at løse en bestemt opgave på en ensartet måde. Skillene her følger den åbne [Agent Skills-specifikation](https://agentskills.io/specification) og er lavet af [Overskrift.dk](https://overskrift.dk) til arbejdet med medieovervågning og medieomtaler.

## Skills

| Skill | Hvad den gør | Brug den når | Krav |
|-------|--------------|--------------|------|
| [`medieomtale-analyse`](skills/medieomtale-analyse/SKILL.md) | Laver en visuel medieanalyse som selvstændig HTML-fil og PowerPoint | Du har forbundet din AI til Overskrift via MCP, eller har hentet en JSON-fil med medieomtaler og vil have en rapport | Python 3.9+. PowerPoint kræver også Node.js 18+ |
| [`overskrift-soegeprofil-audit`](skills/overskrift-soegeprofil-audit/SKILL.md) | Gennemgår en søgeprofil i Overskrift.dk: er søgestrengen korrekt, rammer den rigtigt, og mangler den noget. Resultatet er en rapport i chatten | Du vil vide, om en søgning larmer, går glip af omtaler eller kan forbedres | Python 3.9+ og [Overskrifts MCP-server](#forbind-til-overskrift) |

Der skal ikke installeres pakker. Din agent skal kunne køre kode.

## Installation

### I en chat-app: download og upload

| App | Download | Sådan uploader du |
|-----|----------|-------------------|
| **Claude** (claude.ai og desktop) | [medieomtale-analyse.zip](https://github.com/Overskrift/ai-skills/releases/latest/download/medieomtale-analyse.zip) · [overskrift-soegeprofil-audit.zip](https://github.com/Overskrift/ai-skills/releases/latest/download/overskrift-soegeprofil-audit.zip) | Slå kodekørsel til under Indstillinger. Gå til Customize → Skills → "+" → Upload a skill |
| **ChatGPT** | samme filer som til Claude | Plugins → Skills → Add → Upload from your computer. Ifølge OpenAI kræver skills Business, Enterprise, Healthcare eller Edu |
| **Microsoft 365 Copilot** | samme filer som til Claude | Customize → Skills → Add → Upload skill, hvis din organisation har slået det til |
| **Gemini** i browseren | [medieomtale-analyse-gemini.zip](https://github.com/Overskrift/ai-skills/releases/latest/download/medieomtale-analyse-gemini.zip) | Skills-siden → Create → Upload. Ingen MCP-adgang og ingen netadgang for scripts: vedhæft en JSON-eksport fra Overskrift. Søgeprofil-eftersyn virker ikke her, brug [Antigravity](#i-andre-kodeagenter) |
| **Mistral Vibe** (web) | samme filer som til Claude, pakket ud | Context → Skills → Import, og vælg hele skill-mappen |

Menuerne ændrer sig jævnligt. Se appens egen hjælp, hvis de ikke passer.

### I Claude Code

```text
/plugin marketplace add Overskrift/ai-skills
/plugin install overskrift-skills@overskrift
```

Plugin'et sætter også [Overskrifts MCP-server](#forbind-til-overskrift) op.

### I andre kodeagenter

Med [GitHub CLI](https://cli.github.com/manual/gh_skill_install) (`gh skill` er i preview). Skift `--agent` ud efter behov:

```bash
gh skill install Overskrift/ai-skills medieomtale-analyse --agent github-copilot --scope user
```

| Agent | `--agent` |
|-------|-----------|
| GitHub Copilot | `github-copilot` |
| Codex | `codex` |
| Antigravity (også med Gemini-modeller) | `antigravity` |
| Gemini CLI | `gemini-cli` |
| Mistral Vibe CLI | `mistral-vibe` |
| Claude Code | `claude-code` |

Eller med [`npx skills`](https://github.com/vercel-labs/skills), som selv finder dine installerede agenter:

```bash
npx skills add Overskrift/ai-skills
```

Eller manuelt: kopiér skill-mappen til `~/.agents/skills/` (Codex, Mistral Vibe m.fl.) eller `~/.claude/skills/` (Claude Code).

## Forbind til Overskrift

`overskrift-soegeprofil-audit` henter data gennem Overskrifts MCP-server, og `medieomtale-analyse` kan gøre det samme. `medieomtale-analyse` virker også uden: vedhæft blot en JSON-eksport fra Overskrift.

Gemini i browseren giver ikke adgang til MCP-servere. Vil du bruge Gemini-modeller sammen med Overskrifts MCP-server, så brug fx Antigravity.

**Serverens adresse:**

```text
https://www.overskrift.dk/mcp-server
```

Du logger ind med din Overskrift-konto i browseren (OAuth). Der skal ikke oprettes API-nøgler.

| Agent | Sådan tilføjer du serveren |
|-------|----------------------------|
| **Claude** (claude.ai og desktop) | Customize → Connectors → tilføj en custom connector med adressen. På Team og Enterprise skal en ejer tilføje den først |
| **Claude Code** | Følger med plugin'et. Kør `/mcp` for at logge ind. Uden plugin: `claude mcp add --transport http overskrift https://www.overskrift.dk/mcp-server` |
| **ChatGPT** | Plugins → "+" → Add custom MCP server, vælg OAuth. Kan kræve, at en administrator tillader det |
| **Codex** | `codex mcp add overskrift --url https://www.overskrift.dk/mcp-server` og derefter `codex mcp login overskrift` |
| **GitHub Copilot i VS Code** | Chat: Open Customizations → MCP Servers → Add Server → HTTP, og indsæt adressen |
| **Antigravity** | I `~/.gemini/config/mcp_config.json`: `{"mcpServers": {"overskrift": {"serverUrl": "https://www.overskrift.dk/mcp-server"}}}` |
| **Gemini CLI** | I `settings.json`: `{"mcpServers": {"overskrift": {"httpUrl": "https://www.overskrift.dk/mcp-server"}}}` |
| **Mistral Vibe CLI** | `vibe mcp add overskrift --url https://www.overskrift.dk/mcp-server` |

## Eksempler

- *"Giv mig en analyse af medieomtalerne der nævner folkeskolen for den seneste uge"* (forbinder via MCP) → `medieomtale-analyse`
- *"Analysér denne fil fra Overskrift og lav en rapport"* (vedhæft JSON-eksporten) → `medieomtale-analyse`
- *"Lav et eftersyn af søgeprofilen ‘Musik i Lejet’"* → `overskrift-soegeprofil-audit`

## Struktur

```
skills/
  <skill-navn>/
    SKILL.md      instruktioner og frontmatter (name, description m.m.)
    scripts/      kørbar kode (valgfri)
    references/   uddybende dokumentation, læses efter behov (valgfri)
    assets/       logoer og andre filer (valgfri)
.claude-plugin/   gør repoet til en plugin-marketplace i Claude Code
tests/            røgtest med opdigtede data
tools/            kontrol, zip-bygning og bundtning af tredjepartskode
```

## Udvikling

```bash
python3 tools/check_skills.py            # frontmatter og grænser
python3 -m unittest discover -s tests    # kører begge skills på testdata (kræver Node.js)
python3 tools/build_zips.py              # bygger upload-filer i dist/
```

En ny udgivelse laves ved at pushe et tag, fx `v1.0.0`. Så bygges zip-filerne og vedhæftes en GitHub-release.

## Licens

MIT, se [LICENSE](LICENSE). Skills må frit anvendes, tilpasses og deles, også kommercielt. Kreditering af Overskrift.dk er værdsat, men ikke påkrævet. Bundtet tredjepartskode har egne licenser, se [LICENSES.txt](skills/medieomtale-analyse/scripts/vendor/LICENSES.txt).
