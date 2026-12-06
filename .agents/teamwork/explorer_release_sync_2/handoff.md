# Handoff Report — `explorer_release_sync_2` (Hard Handoff)

**Core Summary:** `make check` fails on exactly 1 of 28 tests (`tests/test_fuv_macros.py::test_monografia_is_in_sync_with_the_tcc_deliverable`) due to a single stale/divergent file, `monografia/04-figuras/tab_uncertainty_quantification.tex`, which was overwritten on `2026-11-01` by `scripts/run_uncertainty_analysis.py` while `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` (`2026-10-12`) remained the authoritative deliverable copy (and neither tree actually `\input`s that file). Adding `models/f3_c16/` (180 files, `7.4M`, currently untracked/unignored) and `backups/` (`160M`, currently only in `.git/info/exclude`) to `.gitignore`, plus creating MIT-licensed `CITATION.cff` and `.zenodo.json` adapted from `../IC/`, completes Milestone 2 cleanly.

---

## 1. Observation

### 1.1 `make check` Execution and Exact Failure
- **Command run:** `make check` in `/home/marques/Área de trabalho/2026.2/TCC`
- **Makefile (`Makefile:1-16`):**
  - Target `exports` runs `.venv/bin/python -m scripts.$m` for `export_fuv_macros`, `export_artigo_I_artifacts`, `export_eaai_artifacts`, and `export_springer_brief_artifacts`.
  - Target `check` depends on `exports`, then runs `.venv/bin/pytest tests/test_truth_json.py tests/test_fuv_macros.py tests/test_artigo_I_artifacts.py tests/test_eaai_artifacts.py tests/test_springer_brief_artifacts.py -q`.
- **Result:** Exit code `2`, `1 failed, 27 passed in 4.21s`:
  ```text
  FAILED tests/test_fuv_macros.py::test_monografia_is_in_sync_with_the_tcc_deliverable
  AssertionError: PosixPath('04-figuras/tab_uncertainty_quantification.tex')
  At index 544 diff: b'5' != b'4'
  make: *** [Makefile:11: check] Erro 1
  ```
- **Note on side effects:** Running `make check` regenerated gitignored artifacts inside `Entregas-finais/` (e.g., `fuv-v21.tex` with 582 macros, `springer_brief_numbers.tex` with 1290 macros, 21 tables, 5 listings); `git status --porcelain` showed the exact same 54 modified tracked files before and after `make check`.

### 1.2 Sync Mechanism & Exact Drift on `tab_uncertainty_quantification.tex`
- **Test asserting sync (`tests/test_fuv_macros.py:46-55`):**
  ```python
  src, dst = Path("Entregas-finais/03-TCC-Graduacao-UESC"), Path("monografia")
  files = [p.relative_to(src) for p in src.rglob("*") if p.is_file() and (p.suffix in {".tex", ".cls"} or p.name == "Main.pdf")]
  for f in files:
      assert (dst / f).read_bytes() == (src / f).read_bytes(), f
  assert (dst / "TCC_CubeSat_Auxetico_ABNT.pdf").read_bytes() == (src / "Main.pdf").read_bytes()
  ```
- **Comprehensive tree diff (`diff -rq Entregas-finais/03-TCC-Graduacao-UESC/ monografia/`):**
  - Zero other `.tex` or `.cls` files differ between `src` and `dst` (all other diffs are LaTeX `.aux`/`.log`/`.toc`/`.fls`/`.fdb_latexmk` build files or extra files present only in `monografia/` such as `.backup_pre_sync_2026-10-18.tgz`, `05-tabelas/`, `06-quadros/`, `07-Códigos/`, `PARAMETROS_CANONICOS.md`, `template_overleaf/`).
  - PDF checksums (`sha256sum`): `Entregas-finais/03-TCC-Graduacao-UESC/Main.pdf`, `monografia/Main.pdf`, and `monografia/TCC_CubeSat_Auxetico_ABNT.pdf` are byte-for-byte identical (`f097b2a0658d3d05c3db48fbb626993923ef959dd5c91dfe11b9f4d2cd737391`, `601K`, mtime `2026-11-01 10:44`).
- **Timestamps and byte diff of `tab_uncertainty_quantification.tex`:**
  - `monografia/04-figuras/tab_uncertainty_quantification.tex`: mtime `2026-11-01 11:06:23.383525621 -0300`, size `1310` bytes (exact same second as `reports/uncertainty_quantification_flight_report.json` at `2026-11-01 11:06:23.382468442 -0300`).
  - `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex`: mtime `2026-10-12 17:43:00.483446393 -0300`, size `1307` bytes.
  - Root cause (`scripts/run_uncertainty_analysis.py:300-305`):
    ```python
    mono_fig_dir = root_dir / "monografia" / "04-figuras"
    if mono_fig_dir.exists():
        tex_path = mono_fig_dir / "tab_uncertainty_quantification.tex"
    ```
    When `run_uncertainty_analysis.py` was run on `2026-11-01`, it wrote only to `monografia/04-figuras/tab_uncertainty_quantification.tex` (with degenerate surrogate outputs: `650.0~Hz`, `1.8~MPa`, `+186.446`, `15.44~G_rms`, `T=1.095`, `D=0.000`, contradicting its own hardcoded status strings `-79,5% Atenuação` and `-13,8~dB`), while leaving `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` (`646.7~Hz`, `189.0~MPa`, `+0.285`, `2.89~G_rms`, `T=0.205`, `D=0.120`) untouched.
  - Usage check (`grep -rn "tab_uncertainty_quantification\|incerteza_monte_carlo_voo" Entregas-finais/ monografia/`): returns only line 5 (`\label{tab:incerteza_monte_carlo_voo}`) inside the two files themselves; neither manuscript `\input`s `tab_uncertainty_quantification.tex`.

### 1.3 `.gitignore`, `.git/info/exclude`, `LICENSE`, and `models/`
- **`.gitignore` (`TCC/.gitignore:1-119`):**
  - Lines 111–118 ignore `monografia_tcc_final.pdf`, `monografia_tcc_v8.pdf`, `Entregas-finais/`, `monografia/`, `reports/apresentacao_banca_tcc.{pdf,pptx,tex}`.
  - Neither `models/f3_c16/` nor `backups/` is listed in `.gitignore`.
  - `git check-ignore -v models/f3_c16/ backups/ models/surrogate_ensemble/ models/physics_guided_surrogate.pt` reports `.git/info/exclude:18:backups/\tbackups/` and nothing for `models/f3_c16/`.
- **`models/` inventory (`du -sh`, `ls -la`, `git ls-files models/`):**
  | Path | Size | Files | Git Status | Keep Tracked? |
  |---|---:|---:|---|---|
  | `models/cad/` | `19M` | 8 (`.step`, `.stl`) | Tracked (8 files in `git ls-files`) | Yes (already tracked) |
  | `models/f3_c16/` | `7.4M` | 180 (`90 .pt` + `90 .json`, 41K–84K `.pt`) | Untracked (`?? models/f3_c16/`), unignored | **No** — add `models/f3_c16/` to `.gitignore` |
  | `models/surrogate_ensemble/` | `884K` | 20 (`member_00..09.{pt,json}`) | Tracked (modified in working tree) | **Yes** |
  | `models/physics_guided_surrogate.pt` | `84K` (`84269` B) | 1 | Tracked (modified in working tree) | **Yes** |
  | `models/surrogate_scaler.json` | `4.0K` (`666` B) | 1 | Tracked (modified in working tree) | **Yes** |
  | **Total `models/`** | **`27M`** | **210** | — | — |
- **`backups/`:** `160M` (currently ignored only locally via `.git/info/exclude:18`; to be archived to `../_arquivo_TCC/backups_antigos/` in M1 and added to `.gitignore` in M2).
- **`LICENSE` (`LICENSE:1-22`):** `MIT License`, `Copyright (c) 2026 Gabriel Marques de Andrade`.

### 1.4 Sibling `IC` Templates (`../IC/`)
- **`/home/marques/Área de trabalho/2026.2/IC/CITATION.cff` (18 lines):**
  - `cff-version: 1.2.0`
  - `message: "If you use this software, please cite it as below."`
  - `title`, `type: software`, `version: "v2.0.0-jpc"  # placeholder: ...`, `date-released: "2026-XX-XX"  # placeholder: ...`, `doi: "10.5281/zenodo.XXXXXXX"  # placeholder: ...`, `# license: ...` (commented only because IC had no `LICENSE` yet), `authors` (`family-names`, `given-names`, `orcid` URL, `affiliation`), `repository-code`.
- **`/home/marques/Área de trabalho/2026.2/IC/.zenodo.json` (15 lines):**
  - Keys: `title`, `upload_type` (`"software"`), `version`, `description`, `keywords`, `creators` (`name` as `"Family, Given"`, `affiliation`, `orcid` bare ID `"0009-0008-8868-5100"`), `related_identifiers` (`identifier`, `relation: "isSupplementTo"`, `scheme: "url"`).
- **`/home/marques/Área de trabalho/2026.2/IC/.gitignore` (84 lines):**
  - Uses grouped section headers (`# ========================`), ignores Python/venv/caches, IDE/system, `*.pdf`, LaTeX temporaries, `archive/`, logs, `*.pkl`, with explicit `!` whitelist exceptions at bottom. `TCC/.gitignore` already uses a compatible structure; only `models/f3_c16/` and `backups/` need to be appended (plus optional hygiene if desired, without unignoring `Entregas-finais/` or `monografia/`).

### 1.5 `TCC` Project Metadata & Authoritative Facts for `CITATION.cff` / `.zenodo.json`
- **Remote (`git remote -v`):** `https://github.com/Marques-svnt/tcc-cubesats.git` -> `https://github.com/Marques-svnt/tcc-cubesats`.
- **`pyproject.toml:6-11`:** `name = "cubesat-auxetic-optimization"`, `version = "3.0.0"`, `description = "1U CubeSat Auxetic Cellular Chassis Optimization & NASA GEVS Qualification (100% Open-Source Stack)"`.
- **Authors (verified across `Entregas-finais/02-Artigos-Cientificos/02-Aerospace-Science-and-Technology-Elsevier/submission_ast/main.tex:40-47` and `03-Engineering-Applications-of-AI-Elsevier/main.tex:27-34` and `Entregas-finais/03-TCC-Graduacao-UESC/01-elementos-pre-textuais/1-Inf.Capa-FolhaRosto.tex:8-30`):**
  1. Gabriel Marques de Andrade — ORCID `0009-0008-8868-5100` (`https://orcid.org/0009-0008-8868-5100`), affiliation `State University of Santa Cruz (UESC)`.
  2. Nila C. F. L. Medeiros (full name in TCC: `Nila Cecília de Faria Lopes Medeiros`), affiliation `State University of Santa Cruz (UESC)`.
- **Funding / AEB guardrail:** Zero mentions of funding, grants, or AEB anywhere in `CITATION.cff` or `.zenodo.json`. Also avoid banned legacy numbers/phrases from `test_springer_brief_artifacts.py` (`116.0`, `-12.6`, `GSFC-STD-7000A`, `Candidate 28`, `#28`, `CalculiX` as primary, etc.) in metadata descriptions.

---

## 2. Logic Chain

1. **Authoritative sync direction (`Entregas-finais/03-TCC-Graduacao-UESC` $\rightarrow$ `monografia`):**
   - `tests/test_fuv_macros.py:48` sets `src = Path("Entregas-finais/03-TCC-Graduacao-UESC")` and `dst = Path("monografia")`.
   - `scripts/export_fuv_macros.py:19` writes `fuv-v21.tex` into `src`, and `CHANGELOG.md` documents `Entregas-finais/03-TCC-Graduacao-UESC/` as the maintained FUV v3.0 deliverable.
   - `monografia/04-figuras/tab_uncertainty_quantification.tex` diverged only because `scripts/run_uncertainty_analysis.py:300-302` targeted `monografia/04-figuras` when run on `2026-11-01`, producing internally inconsistent values (`15.44 G_rms` / `T=1.095` next to hardcoded `-79,5% Atenuação` / `-13,8~dB`), whereas `src`'s copy (`2026-10-12`) has consistent values (`2.89 G_rms`, `T=0.205`) and neither manuscript `\input`s the file.
   - Since `diff -rq` and `sha256sum` confirm no other `.tex`, `.cls`, or `Main.pdf` file differs, copying `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` over `monografia/04-figuras/tab_uncertainty_quantification.tex` resolves the sole failure in `make check` (`28 passed`) without modifying any manuscript prose or scientific numbers in the authoritative deliverable.
2. **`.gitignore` updates:**
   - `models/f3_c16/` contains 180 ablation checkpoint files (`7.4M`) currently showing as untracked in `git status`; `backups/` (`160M`) is only excluded locally in `.git/info/exclude`, not in the versioned `.gitignore`. Adding both to `.gitignore` keeps `models/f3_c16/` local for Zenodo archiving while preventing accidental commit and keeping `git status --porcelain` clean after `backups/` is moved to `../_arquivo_TCC/`.
3. **Metadata (`CITATION.cff` & `.zenodo.json`):**
   - `TCC/LICENSE` is MIT (unlike `IC`, which had no `LICENSE` yet), so `license: MIT` should be included in `CITATION.cff` (and `"license": "MIT"` in `.zenodo.json`), alongside placeholders `version: "v3.0"`, `date-released: "2026-XX-XX"`, `doi: "10.5281/zenodo.XXXXXXX"`, both UESC authors, `https://github.com/Marques-svnt/tcc-cubesats`, and zero funding/AEB mentions.

---

## 3. Caveats

- `make check` was executed in read-only survey capacity; no files were edited by this agent. Note that `Makefile`'s `exports` target overwrites generated `.tex`/`.pdf` figure/table outputs inside gitignored `Entregas-finais/` directories from `truth.json` (which matches current `HEAD`+working-tree state, since `git status` did not change).
- This survey did not inspect `git diff` of modified `.py`/`.json`/`.csv` files for commit grouping (handled by `explorer_release_git_3`), nor inventory the non-sync clutter files for `../_arquivo_TCC/` (handled by `explorer_release_workspace_1`).
- In `.zenodo.json`, `IC/.zenodo.json` omitted `"license"` only because `IC` had no `LICENSE` file; Zenodo's official schema accepts `"license": "MIT"`, which aligns with R2 ("license matching `LICENSE`").

---

## 4. Conclusion & Concrete Recommendations for M2

1. **Fix `make check` sync drift (without touching prose/numbers):**
   - Copy `Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex` $\rightarrow$ `monografia/04-figuras/tab_uncertainty_quantification.tex` (e.g., `cp Entregas-finais/03-TCC-Graduacao-UESC/04-figuras/tab_uncertainty_quantification.tex monografia/04-figuras/tab_uncertainty_quantification.tex`).
2. **Update `.gitignore`:**
   - Append a section ignoring `models/f3_c16/` and `backups/`:
     ```gitignore
     # --- Ablation Checkpoints & Local Backups (kept out of Git history) ---
     models/f3_c16/
     backups/
     ```
   - Keep `models/surrogate_ensemble/`, `models/physics_guided_surrogate.pt`, `models/surrogate_scaler.json`, and `models/cad/` tracked.
3. **Create `CITATION.cff` at repo root:**
   ```yaml
   cff-version: 1.2.0
   message: "If you use this software, please cite it as below."
   title: "tcc-cubesats: structural optimization, finite-element qualification, and physics-guided surrogate modeling of a 1U CubeSat AlSi10Mg re-entrant cellular chassis"
   type: software
   version: "v3.0"  # placeholder: set to the tag that is deposited on Zenodo
   date-released: "2026-XX-XX"  # placeholder: release date of that tag
   doi: "10.5281/zenodo.XXXXXXX"  # placeholder: assigned by Zenodo on deposit
   license: MIT
   authors:
     - family-names: "Marques de Andrade"
       given-names: "Gabriel"
       orcid: "https://orcid.org/0009-0008-8868-5100"
       affiliation: "State University of Santa Cruz (UESC)"
     - family-names: "Medeiros"
       given-names: "Nila C. F. L."
       affiliation: "State University of Santa Cruz (UESC)"
   repository-code: "https://github.com/Marques-svnt/tcc-cubesats"
   ```
4. **Create `.zenodo.json` at repo root:**
   ```json
   {
     "title": "tcc-cubesats: structural optimization, finite-element qualification, and physics-guided surrogate modeling of a 1U CubeSat AlSi10Mg re-entrant cellular chassis",
     "upload_type": "software",
     "version": "v3.0",
     "license": "MIT",
     "description": "Open-source computational framework, finite-element homogenization and random-vibration qualification scripts (scikit-fem, Code_Aster, Gmsh), Bloch-Floquet dispersion solver, physics-guided residual neural network (PG-ResNet) ensemble, Bayesian/evolutionary optimization benchmarks, CAD geometries, and canonical truth.json data artifacts for a 1U AlSi10Mg CubeSat chassis with re-entrant cellular side panels. See README.md for reproduction steps.",
     "keywords": [
       "CubeSat 1U",
       "re-entrant honeycomb",
       "periodic homogenization",
       "random vibration",
       "spectral fatigue",
       "physics-guided neural network",
       "multi-objective optimization",
       "laser powder bed fusion",
       "AlSi10Mg",
       "reproducibility"
     ],
     "creators": [
       {
         "name": "Marques de Andrade, Gabriel",
         "affiliation": "State University of Santa Cruz (UESC)",
         "orcid": "0009-0008-8868-5100"
       },
       {
         "name": "Medeiros, Nila C. F. L.",
         "affiliation": "State University of Santa Cruz (UESC)"
       }
     ],
     "related_identifiers": [
       {
         "identifier": "https://github.com/Marques-svnt/tcc-cubesats",
         "relation": "isSupplementTo",
         "scheme": "url"
       }
     ]
   }
   ```

---

## 5. Verification Method

After Milestone 2 applies the recommendations above, independently verify with:
1. `make check` $\rightarrow$ must exit `0` with `28 passed`.
2. `git ls-files models/f3_c16` $\rightarrow$ must return empty, and `git check-ignore -v models/f3_c16/ backups/` $\rightarrow$ must match `.gitignore`.
3. `.venv/bin/python -c "import yaml, json, pathlib; c = yaml.safe_load(pathlib.Path('CITATION.cff').read_text()); z = json.loads(pathlib.Path('.zenodo.json').read_text()); assert c['license'] == 'MIT' and z['license'] == 'MIT'; text = pathlib.Path('CITATION.cff').read_text() + pathlib.Path('.zenodo.json').read_text(); assert not any(w in text.lower() for w in ('aeb', 'funding', 'grant', 'fapesp', 'cnpq', 'capes'))"` $\rightarrow$ must exit `0`.
4. **Invalidation conditions:** Any further edits to `.tex`/`.cls`/`Main.pdf` in `Entregas-finais/03-TCC-Graduacao-UESC/` without mirroring to `monografia/`, or re-running `scripts/run_uncertainty_analysis.py` (which writes directly to `monografia/04-figuras/tab_uncertainty_quantification.tex`), will re-break `make check`.
