<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-header-dark.svg?v=bold-2">
    <img src="docs/assets/readme-header-light.svg?v=bold-2" alt="Freehand. Give the model a freehand!" width="640">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/ZHEEZL/FreeHand-windows/releases"><img alt="Windows Releases" src="https://img.shields.io/badge/Windows-Installer-0078D4?style=for-the-badge&logo=windows&logoColor=white&labelColor=0B0B0C"></a>
  <a href="https://microsoft.github.io/FreeHand/"><img alt="Upstream Project Page" src="https://img.shields.io/badge/upstream-FreeHand-FF8A2A?style=for-the-badge&labelColor=0B0B0C"></a>
  <a href="https://arxiv.org/abs/2612.02442"><img alt="arXiv" src="https://img.shields.io/badge/arXiv-2612.02442-FF4A4A?style=for-the-badge&logo=arxiv&logoColor=white&labelColor=0B0B0C"></a>
  <a href="pyproject.toml"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10+-D43DD0?style=for-the-badge&logo=python&logoColor=white&labelColor=0B0B0C"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-3A78FF?style=for-the-badge&labelColor=0B0B0C"></a>
</p>

<p align="center"><b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

# Freehand

> **Windows-native fork of [microsoft/FreeHand](https://github.com/microsoft/FreeHand)** with native Windows support,
> a Windows Desktop installer (`Freehand-Setup-*.exe`), PowerShell-first execution, Google Account OAuth & Gemini API
> support, and large-folder snapshot safeguards.

<!-- agentopt-series-line:start -->
> 🧭 **Freehand is part of the AgentOpt series**, which covers each part of an agent system: [SkillLens](https://microsoft.github.io/SkillLens/) · [SkillOpt](https://microsoft.github.io/SkillOpt/) · [Resource2Skill](https://microsoft.github.io/Resource2Skill/) · [EnvOpt](https://microsoft.github.io/EnvOpt/) · [EvalOpt](https://microsoft.github.io/EvalOpt/) · **Freehand**. See the [AgentOpt series page](https://microsoft.github.io/SkillOpt/agentopt/).
<!-- agentopt-series-line:end -->

**An agent harness that leaves the decisions to the model.**

Freehand gives a frontier model a runtime description of about 200 words, one shell tool (`bash`), and control over its
own context. Against Codex, Claude Code, Gemini CLI, OpenCode, Pi and DeepSeek Harness, on five benchmarks with three
model families, it scored highest and cost least in every setting upstream ran, and it was fastest on average.

**Use it with a frontier model.** Freehand leaves the decisions to the model, so it pays off when the model can make
them well: with weaker models, traditional harnesses still do better ([Results](#results)).

[Install](#install) · [Quick start](#quick-start) · [Windows features](#whats-different-in-this-windows-fork) ·
[Providers](#models-and-providers) · [Paper](https://arxiv.org/abs/2612.02442) · [Usage](docs/usage.md) ·
[Security](docs/security.md)

> **No sandbox:** the model's commands run with your permissions and nothing asks first. Use a container or VM for code
> you do not trust ([how](docs/container.md)), and read the [security model](docs/security.md).

<p align="center">
  <img src="docs/assets/readme-header-benchmarks.png" alt="Freehand versus first-party harnesses, OpenCode, Pi and DeepSeek Harness, averaged over five benchmarks with GPT-6-astra and Claude Opus 5.5: best mean score (63.2%), lowest mean cost per task ($3.41) and fastest mean normalized time per task (31.7 minutes).">
</p>

## What's different in this Windows fork

- **Native Windows Desktop installer:** download `Freehand-Setup-<version>.exe` from
  [GitHub Releases](https://github.com/ZHEEZL/FreeHand-windows/releases) — bundles the Python runtime and CLI with no
  separate setup required.
- **Native Windows PowerShell by default:** on Windows, commands run in **PowerShell** (`pwsh.exe` → `powershell.exe` →
  `cmd.exe` → Git Bash) with UTF-8 output (no CP866/OEM mojibake), accurate exit codes, Windows-aware tool descriptions,
  and an integrated PowerShell terminal. Switch anytime in **Settings → General → Commands and network → Shell** (or
  `config.json` / `FREEHAND_SHELL`).
- **Silent background subprocesses:** all background `git`, shell, hook, and MCP calls use `CREATE_NO_WINDOW`, preventing
  flashing `conhost.exe` console windows.
- **Windows-compatible runtime & ACP:** `msvcrt` file locking, `taskkill /F /T` process-tree cancellation, binary stdio
  framing, and loopback TCP fallback for ACP MCP when `AF_UNIX` is unavailable.
- **Google Account OAuth & Gemini API:** sign in with a Google AI Studio API key (`freehand login gemini`, defaulting to
  `gemini-2.5-flash` for free-tier compatibility) or a Google Cloud Desktop OAuth Client ID (`freehand login google` or
  directly in the Desktop UI).
- **Large-folder snapshot protection:** skips binaries/archives (`*.exe`, `*.dll`, `*.pak`, `*.zip`, etc.), disables
  `/undo` automatically on drive roots (`C:\`, `D:\`) and folders exceeding 10,000 files or 100 MB before `git add -A`,
  so heavy directories never hang tool startup or bloat `~/.freehand/snapshots`.

## Install

Supported platforms: **Windows (native x64), Linux, and macOS**.

### Windows — Desktop app (recommended)

Download and run **`Freehand-Setup-<version>.exe`** from
[GitHub Releases](https://github.com/ZHEEZL/FreeHand-windows/releases).

> When upgrading from an older build manually, close Freehand (and stop any background `freehand.exe` process) before
> running the new installer.

### Windows — CLI via PowerShell

```powershell
irm https://raw.githubusercontent.com/ZHEEZL/FreeHand-windows/main/install.ps1 | iex
```

Or with [uv](https://docs.astral.sh/uv/) (Python 3.10+):

```powershell
uv tool install --python 3.12 git+https://github.com/ZHEEZL/FreeHand-windows
```

### Linux and macOS

```bash
curl -LsSf https://raw.githubusercontent.com/ZHEEZL/FreeHand-windows/main/install.sh | sh
```

Or install with `uv`:

```bash
uv tool install --python 3.12 git+https://github.com/ZHEEZL/FreeHand-windows
```

Linux desktop packages (`.AppImage`, `.deb`, `.rpm`) are also published on
[GitHub Releases](https://github.com/ZHEEZL/FreeHand-windows/releases). To build the desktop app from source, see
[Desktop app](#desktop-app) and [desktop/README.md](desktop/README.md).

## Quick start

### Terminal (Windows PowerShell / Linux / macOS)

```powershell
freehand login                       # Sign in with ChatGPT (Plus or Pro)
freehand login gemini --default      # Or use a Google AI Studio API key (GEMINI_API_KEY)
freehand login google                # Or sign in with a Google Cloud Desktop OAuth client ID
cd your\project
freehand                             # Interactive session in this directory
freehand -c                          # Continue the last session here
freehand -p "fix the failing test"   # Headless: activity on stderr, final summary on stdout
freehand web                         # Open the browser interface
```

Every command, shortcut, slash command and setting is in [docs/usage.md](docs/usage.md) and
[docs/config.md](docs/config.md).

### Choosing the shell on Windows

By default on Windows, Freehand resolves shells in this order:
`pwsh.exe` (PowerShell 7+) → `powershell.exe` (Windows PowerShell 5.1) → `cmd.exe` → Git Bash.

You can override this in **Settings → General → Commands and network → Shell**, in `~/.freehand/config.json`:

```json
{
  "shell": "powershell"
}
```

Valid values: `"auto"`, `"pwsh"`, `"powershell"`, `"cmd"`, `"bash"` (or set the `FREEHAND_SHELL` environment variable).

### Desktop app

<p align="center">
  <img src="docs/assets/desktop-demo.webp" width="900" alt="The Freehand desktop app opens with its animated logo. In the textkit project, the request 'Add a word_count function to textkit.py, with tests.' GPT-6-astra reads the code, adds the function and seven tests, runs them, and reports that all 12 tests pass.">
  <br>
  <sub>GPT-6-astra in the desktop app, from launch. The model's 22 seconds of work play at 2× speed.</sub>
</p>

The desktop app puts files, diffs, Git and a terminal next to the conversation, and shares its sessions and settings
with the CLI, so a session started in one continues in the other.

Installers for **Windows** (`Freehand-Setup-*.exe`) and **Linux** (`.AppImage`, `.deb`, `.rpm`) are published on
[GitHub Releases](https://github.com/ZHEEZL/FreeHand-windows/releases).

To build from source (requires **Node 22.12** or later and `uv`):

```bash
git clone https://github.com/ZHEEZL/FreeHand-windows.git && cd FreeHand-windows/desktop
npm install
npm run bundle:cli
npx electron-builder --publish never
```

Or run directly in development mode without packaging (`npm start` inside `desktop/`). More in
[desktop/README.md](desktop/README.md), [docs/web-ui.md](docs/web-ui.md) and [docs/workbench.md](docs/workbench.md).

## The idea

https://github.com/user-attachments/assets/ed6a45ba-9923-444d-b872-0a55e5368f16

The Bitter Lesson holds that knowledge built into AI systems helps at first and is eventually outgrown by general
methods. Mainstream harnesses build in a great deal: prompts prescribe how to approach a task, tool suites and
timeouts fix how to act, and threshold compaction decides what to remember, all before the model has seen the task.
For weaker models these presets are a crutch; for frontier models they become a cage. Freehand follows one rule:
**give the model a shell, its own memory, and a meter, and let it decide everything else.**

<p align="center">
  <img src="docs/assets/harness-overview.png" width="900"
       alt="Mainstream harnesses (Codex, Claude Code, Gemini CLI, DeepSeek Harness, OpenCode, Pi) give the model detailed instructions, 20+ preset tools, runtime reminders and auto-compaction at a fixed threshold. Freehand gives it a runtime description of about 200 words and one bash tool with model-set timeouts, and the model prunes its own history.">
</p>

| Decision | Typical harness | Freehand |
|---|---|---|
| How to approach the task (strategy) | rules, workflows and reminders in a long system prompt | a purely descriptive runtime prompt, with no rules |
| What tools to use (execution) | dozens of pre-designed tools | one shell tool (`bash`), from which the model builds what the task needs |
| How long a command runs (execution) | fixed timeouts and poll intervals | the model sets each command's timeout and can run jobs detached |
| What stays in context (memory) | automatic compaction at a fixed threshold | the model manages its own context at runtime |

Automatic compaction is available as an option and is off by default. Turn it on in **Settings → Context** or in
`config.json`; see [docs/config.md](docs/config.md#optional-context-compaction). While it is off, a last-resort
fallback summarizes only when the context would no longer fit the model's window. Its implementation is adapted from
[pi](https://github.com/badlogic/pi-mono).

Before the task begins the model sees about 0.35K tokens and one tool. After every turn it sees its own meter:
context size, tokens (with cached share), cost and elapsed time.

[`freehand acp`](docs/acp.md) also exposes the same agent over ACP v1 for editors and other local clients.

## Results

Across 11 settings reported in the upstream paper (five benchmarks with GPT-6-astra, Claude Opus 5.5 and Gemini 4
Carbon), Freehand had the highest score and the lowest cost in every one, and the shortest mean time per task.

| Benchmark | Model | Freehand (score · cost per task) | First-party harness (score · cost per task) |
|---|---|---|---|
| Terminal-Bench 4 | GPT-6-astra | **57.1%** · **$3.34** | Codex 54.6% · $6.13 |
| | Claude Opus 5.5 | **61.9%** · **$3.38** | Claude Code 54.9% · $4.91 |
| | Gemini 4 Carbon | **57.1%** · **$8.76** | Gemini CLI 49.5% · $13.72 |
| Terminal-Bench Science | GPT-6-astra | **63.8%** · **$8.54** | Codex 58.1% · $12.99 |
| | Claude Opus 5.5 | **55.2%** · **$8.16** | Claude Code 54.3% · $12.86 |
| Agents' Last Exam | GPT-6-astra | **67.5%** · **$2.06** | Codex 63.6% · $4.64 |
| | Claude Opus 5.5 | **66.5%** · **$1.20** | Claude Code 62.2% · $2.29 |
| OSWorld 2.1 | GPT-6-astra | **76.2%** · **$4.51** | Codex 68.3% · $15.33 |
| | Claude Opus 5.5 | **80.1%** · **$2.09** | Claude Code 74.9% · $4.47 |
| AutomationBench | GPT-6-astra | **49.5%** · **$0.61** | Codex 44.8% · $0.89 |
| | Claude Opus 5.5 | **54.4%** · **$0.19** | Claude Code 47.9% · $0.27 |

With lower-tier models the order reverses; Freehand is designed for frontier models. See
[docs/benchmarks.md](docs/benchmarks.md) for benchmark reproduction details.

## Models and providers

| Provider | How to sign in |
|---|---|
| OpenAI (default) | `freehand login` with a ChatGPT Plus or Pro plan, or `freehand login openai` with an API key |
| Google Gemini API | `freehand login gemini` with a [Google AI Studio](https://aistudio.google.com/apikey) key (`GEMINI_API_KEY`, defaults to `gemini-2.5-flash`) |
| Google Account (OAuth) | `freehand login google --client-id <ID>` (or `FREEHAND_GOOGLE_CLIENT_ID`, or enter your Google Cloud Desktop OAuth client ID in the Desktop UI) |
| Google Vertex AI | `pip install 'freehand-ai[vertex]'` and `gcloud auth application-default login`, then `freehand login vertex` or `freehand login vertex-claude` |
| Anthropic | `freehand login anthropic`, then `freehand --provider anthropic` |
| GitHub Copilot (experimental) | [Install the optional SDK](docs/copilot.md), then `freehand login copilot` |
| Amazon Bedrock | `freehand login bedrock` (Claude) or `freehand login bedrock-openai` |
| Azure OpenAI / Foundry Claude | `freehand login azure` or `freehand login azure-claude` |
| Any OpenAI-compatible API | `freehand --provider openai-chat --api-base <url> --api-key-env <VAR>` |
| Gateways (e.g. LiteLLM) | [docs/gateway.md](docs/gateway.md) |

> Note: Google consumer subscriptions (such as Google AI Pro) are billed separately from Gemini API / Google Cloud
> quotas. A Google AI Studio API key includes a free tier on supported models such as `gemini-2.5-flash`.

`/model` switches the model — and the provider with it — inside a running session.

## Security

Freehand is a local tool that acts with your permissions. It has no sandbox and no approval prompt: you draw the
boundary around Freehand, and inside it every decision is the model's.

- Commands run as you, with your files, network, credentials and environment variables.
- For code you do not trust, use a container or VM: [docs/container.md](docs/container.md).
- Repository content is untrusted input. `AGENTS.md` and project skills load only in folders you have trusted.
- No telemetry. Freehand talks only to the model service and MCP servers you configure (in the web and desktop
  interfaces, public web links in replies also load site favicons from Google's favicon service; see
  [docs/security.md](docs/security.md)).

The full model, including undo, local files and the browser interface, is in [docs/security.md](docs/security.md). To
report a vulnerability, see [SECURITY.md](SECURITY.md).

## Development

```bash
git clone https://github.com/ZHEEZL/FreeHand-windows.git && cd FreeHand-windows
uv sync --extra dev
uv run pyflakes src tests .github/scripts
uv run pytest -q tests/test_windows.py
```

For the full local core check (3 parallel shards):

```bash
uv run --no-sync python .github/scripts/ci.py parallel --shards 3 -- uv run --no-sync pytest -q --suite=core
```

The code layout and rules for changes are in [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

<!-- agentopt-series:start -->
## 🧭 AgentOpt Series

Freehand is part of the **AgentOpt** series from Microsoft Research. Each project tackles one part of an agent system: its skills, its training environments, the evaluator that judges it, or the harness it runs in. Projects are listed by release date.

| Project | What it does | Paper | Code | Project page |
|---|---|---|---|---|
| SkillLens | Studies what makes model-generated skills useful, from experience to extraction to use | [arXiv](https://arxiv.org/abs/2605.23899) | [Code](https://github.com/microsoft/SkillLens) | [Project page](https://microsoft.github.io/SkillLens/) |
| SkillOpt | Trains reusable natural-language skills for frozen agents | [arXiv](https://arxiv.org/abs/2605.23904) | [Code](https://github.com/microsoft/SkillOpt) | [Project page](https://microsoft.github.io/SkillOpt/) |
| Resource2Skill | Distills human tutorials and resources into executable agent skills | [arXiv](https://arxiv.org/abs/2606.29538) | [Code](https://github.com/microsoft/Resource2Skill) | [Project page](https://microsoft.github.io/Resource2Skill/) |
| EnvOpt | Builds the training environments an agent needs | [arXiv](https://arxiv.org/abs/2611.41901) | [Code](https://github.com/microsoft/EnvOpt) | [Project page](https://microsoft.github.io/EnvOpt/) |
| EvalOpt | Evolves evaluators for open-ended tasks from human feedback | [arXiv](https://arxiv.org/abs/2612.02431) | [Code](https://github.com/microsoft/EvalOpt) | [Project page](https://microsoft.github.io/EvalOpt/) |
| **Freehand** (upstream) | An agent harness that leaves the decisions to the model | [arXiv](https://arxiv.org/abs/2612.02442) | [Code](https://github.com/microsoft/FreeHand) | [Project page](https://microsoft.github.io/FreeHand/) |

More AgentOpt projects are on the way. Overview: [AgentOpt series page](https://microsoft.github.io/SkillOpt/agentopt/).
<!-- agentopt-series:end -->

## Citation

If you find Freehand useful in your research, please cite the original Microsoft Research paper:

```bibtex
@article{zeng2026freehand,
  title  = {Freehand: The Bitter Lesson Comes to Agent Harnesses},
  author = {Zeng, Zezi and Zhao, Yuke and Tian, Muzhao and Yang, Yifan and Dai, Qi and Liu, Bei and Qiu, Kai
            and Luo, Zhaoxin and Li, Ji and Fu, Rao and Castro, Carlos and Fu, Shengyu and Zhuang, Bohan
            and Zhu, Jihua and Luo, Chong},
  journal = {arXiv preprint arXiv:2612.02442},
  year   = {2026}
}
```

## Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of Microsoft
trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or imply Microsoft
sponsorship. Any use of third-party trademarks or logos are subject to those third-party's policies.

Freehand is not affiliated with or endorsed by OpenAI, Anthropic or Google. ChatGPT, Codex, Claude, Claude Code,
Gemini and Gemini CLI are trademarks of their owners and are named here only to describe compatibility.

## License

MIT. See [LICENSE](LICENSE).
