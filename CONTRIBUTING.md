# Contributing

Contributions are welcome from any native Swift and Metal game. A focused correction, a small
runnable fixture, or a lesson with a reproducible failure is a good starting point.

## Report a problem

Open a [GitHub issue](https://github.com/DeeStiz/ios-metal-game-skills/issues) and include the skill
or script, what you expected, what happened, and the smallest example that reproduces it.
For a tool or version issue, include the relevant Xcode, OS, Python, or agent version. Paste the
relevant excerpt of the log and remove private paths, identifiers, and credentials.

## Propose a change

1. Check the [skill index](README.md#skills) for the closest topic. Keep the main `SKILL.md`
   focused, aiming for about 200 lines. Put longer walkthroughs and fixtures in the skill's
   `references/`, `scripts/`, or fixture folder.
2. Describe the failure, the mechanism, and the check that catches it. Include measurements and
   their setup when available. Use generic names and synthetic inputs, with private project,
   device, and account identifiers removed. Link to primary sources for platform API or
   version claims.
3. Run the checks that exercise your change and open a focused pull request against `main`.
   Include the commands and outcomes in the PR, with the device or toolchain where relevant.
   Report Simulator observations as functional or visual evidence. Use a physical-device
   Release run for frame-time and thermal claims.

## Run repository checks

Use Python 3.14 or newer. Select a supported interpreter before creating the virtual environment.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 scripts/validate_skills.py
python3 -m unittest discover -s tests -v
```

For changes to the Swift test runner, run `python3 tests/swift_integration.py` on macOS with Xcode.
For a runnable example, also run the exact command in the skill from a clean or temporary setup.
See the [repository guide](AGENTS.md) for skill structure and [LICENSE](LICENSE) for licensing.
