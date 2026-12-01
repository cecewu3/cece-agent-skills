# Tavily tool options

Choose an existing authorized channel. The upstream CLI supports keyless Search and Extract up to a service rate limit. The official remote MCP server supports OAuth or configured credentials depending on the client. Availability of the CLI's keyless mode does not establish that an MCP connection is present. No client installation, credential or connector configuration is included in this skill.

## Search and Extract

- CLI commands use hyphenated flags. In the API/MCP schema, the search depth is `search_depth` and a domain list is `include_domains`. The equivalent CLI flags are `--depth` and `--include-domains`; multiple domains use a comma-separated list. Search deeply for substantive questions; a simpler lookup can use the default depth. Ten initial results are usually enough to decide what to read.
- For an existing MCP tool, one example set of Search arguments is `{"query":"WCAG 2.2 target size minimum exceptions","search_depth":"advanced","max_results":10,"include_domains":["w3.org"]}`. For Extract, use `{"urls":["https://www.w3.org/TR/WCAG22/"]}` if its schema accepts an array. Check the tool contract for the current connector.
- On the CLI, `tvly extract "https://www.w3.org/TR/WCAG22/"` reads a whole page. Add `--query` for a narrow passage, or `--extract-depth advanced` for a page that relies on JavaScript or contains a hard-to-read table. Review failed URLs individually. Upstream supports extracting up to 20 URLs per request; select only the sources needed.
- Keep search results in the response unless the task needs saved evidence. The CLI's `-o` option saves a native result JSON to a task-approved location. A rewritten summary or pasted excerpt is a derived note; preserve the source URL and identify the material saved.

The W3C example in the entry point can be used on an existing CLI or repeated manually with a search engine and the public W3C page. Compare both the size and the exceptions in section 2.5.8; section 2.5.5 specifies a different conformance criterion. [W3C WCAG 2.2, section 2.5.8](https://www.w3.org/TR/WCAG22/#target-size-minimum)

## Map or Crawl

Use `tavily_map` / `tvly map` for URL discovery within a known site. Start from the relevant docs subdomain or section, describe the page sought, limit depth and result count, and Extract the matching page. Map returns links, so its results alone do not establish what a page says.

Use `tavily_crawl` / `tvly crawl` when the user needs content from multiple pages in a particular site section. Inspect real site paths first. Set a path filter such as `select_paths`, an explicit limit, and instructions for the requested content. Start at depth 1 with a small batch (about 20 pages or fewer), inspect coverage and failed results, then expand only within the requested scope. Both operations require authorized access. For a one-page lookup without these capabilities, a domain-restricted search followed by opening the page can suffice.

For other fields, run `tvly search --help` or `tvly extract --help` on the installed CLI, or consult the server's published schema. [Tavily CLI](https://github.com/tavily-ai/cli) · [Search API](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Map API](https://docs.tavily.com/documentation/api-reference/endpoint/map) · [Crawl API](https://docs.tavily.com/documentation/api-reference/endpoint/crawl)
