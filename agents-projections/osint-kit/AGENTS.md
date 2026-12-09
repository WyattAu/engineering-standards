# AGENTS.md — osint-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: Estate MCP OSINT server (mcp-kit-core native): keyless network-recon subset of the third-party osint server's 37 - dns_lookup/reverse, whois (slim), cert_transparency, subdomains_cert, wayback, http_headers, security_headers_audit, ip_info, bgp_asn_info; keyed sources (shodan/virustotal/securitytrails/censys) land when keys are provisioned via the key-file pattern. 0.2.0 added 6 keyless tools (rdap_lookup with redirect-following, tls_cert_check via openssl, email_security_audit SPF/DMARC/DKIM with spoofing-risk findings, redirect_chain, sitemap_fetch for SEO recon, security_txt RFC 9116 discovery) - all live-verified (github.com cert + security.txt, example.com RDAP, wyattau.dev SPF finding). 0.3.1 added 4 more (seo_meta_audit title/description/canonical/OG/H1H2 audit with regex-free extraction, dns_propagation across Cloudflare/Google/Quad9 with SET-based consistency [ordered comparison false-alarmed on reordered Cloudflare pairs], github_repo_recon + github_user_recon keyless API) and FIXED A MAJOR bounded() BUG: stdout/stderr were read only after child exit, so outputs larger than the 64 KB pipe buffer deadlocked the child (blocked writing) until the deadline fired - readers now drain concurrently on threads; full HTML pages (144-169 KB) from seo_meta_audit hit exactly this and now audit 3/3 reliably. 24 tools at 0.3.1.

| Registry | |
|---|---|
| area | dx |
| status | infra |
| crates.io | none published |

**Canon**: validation ladder and invariants live in engineering-standards/
AGENTS.md; fleet rules in ~/.config/opencode/instructions/; key pattern
in the estate-keys skill. Dogfood before writing: `gh search code --owner WyattAu`.
<!-- gen-agents-md v1 managed: end -->

<!-- hand-authored: preserved on regeneration -->
## Hard rules

- (repo-specific rules; what would break if an agent ignored them?)

## Known traps

- (lessons that cost real debugging time)
<!-- end hand-authored -->
