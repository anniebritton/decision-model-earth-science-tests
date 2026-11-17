# Security

## Reporting a Vulnerability

Security problems should be reported privately through GitHub's private vulnerability reporting (the **Security** tab, then **Report a vulnerability**), rather than in a public issue.

## API Keys

The repository never requires a committed key, since every script reads `GEMINI_API_KEY` from the environment or from a `.env` file that git ignores.
Anyone who finds a key in the history or in an issue should report it privately so that it can be revoked.
