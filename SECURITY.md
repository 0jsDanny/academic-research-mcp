# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.0.x` (`main`) | :white_check_mark: |

## Reporting a Vulnerability

Please **do not** open a public issue for security vulnerabilities.

Send details privately to **0jsdanny@gmail.com** with:
- A description of the vulnerability and affected file/tool.
- Steps to reproduce or a proof of concept.
- Suggested mitigation, if known.

You will receive an acknowledgment within 72 hours and updates as a fix is prepared.

## Notes on Credentials & Network Access

- Never commit cookies (e.g., `ANNAS_ARCHIVE_COOKIE`), API keys, or local `.env` files.
- When running this MCP server with AI agents, treat downloaded PDFs and external API payloads as untrusted input.
