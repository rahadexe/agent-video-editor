# Security Policy

Agent Video Editor is designed as a **local-first, zero-telemetry, asset-free** open-source video editing pipeline.

## Security Design Guarantees

1. **No Bundled Personal Media or Secrets:**
   The repository contains source code, agent instructions, and scripts only. Local user assets (`engine/public/assets/`), recordings (`inputs/`), projects (`projects/`), renders (`outputs/`), caches (`work/`), and environment variables (`.env`) are strictly ignored by `.gitignore`.
2. **Safe Process Execution:**
   All FFmpeg, FFprobe, and system tool invocations use argument lists (`subprocess.run([...])`) with zero `shell=True`, zero `os.system`, and zero `eval`/`exec` calls.
3. **Path Traversal Protection:**
   `scripts/pipeline.py` validates asset destination paths (`--name`) to ensure files stay strictly inside the target vault category directory and rejects absolute paths or `..` segments.
4. **Restricted Outbound API URLs:**
   `skills/raw-cut/scripts/rawcut.py` validates outbound transcription endpoints to allow only `https://` URLs (or `http://localhost` / `http://127.0.0.1` for local inference servers), blocking `file://` and arbitrary schemes.
5. **Zero Secret Logging:**
   `scripts/setup_doctor.py` and `skills/raw-cut/scripts/rawcut.py` never print, log, or persist API keys (not even partial prefixes) to stdout or cache files.
6. **Patched Dependencies:**
   `engine/package.json` tracks patched Remotion 4 releases (`4.0.547+`) with zero high or critical known vulnerabilities.

## User Best Practices

- Keep all API keys (`GEMINI_API_KEY`, `RAWCUT_API_KEY`) strictly in `.env` or OS environment variables. Never commit `.env`.
- Run `npm audit` inside `engine/` periodically when updating Remotion packages.
- Only run Remotion Studio (`npm run studio`) on localhost (default) on trusted networks.
- Before pushing changes to a public fork, verify `git status` shows no personal media or `.env` files.

## Reporting a Vulnerability

If you discover a security vulnerability in any script, skill, or configuration in this repository:

1. **Do not** open a public issue containing exploit details or exposed secrets.
2. Use GitHub's **Private Vulnerability Reporting** (Security tab -> Report a vulnerability) on this repository, or contact the repository maintainer directly.
3. Include a clear description, affected file path, and steps to reproduce. We aim to acknowledge reports promptly and ship a fix as quickly as possible.
