# Tavily Search provenance

This edition adapts `skills/core/tavily-search` and its setup, Map and Crawl references from Tavily's skills repository at commit `ec39437f3b4abe9b3ae52604f2c95cb852927ce6`. The original MIT license and copyright notice for Alpha AI Technologies Inc dba Tavily are included verbatim. [Pinned upstream skill](https://github.com/tavily-ai/skills/tree/ec39437f3b4abe9b3ae52604f2c95cb852927ce6/skills/core/tavily-search) · [License](LICENSE)

The adaptation keeps the distinctions between Search, Extract, Map and Crawl, keyless CLI limits, domain filters and original-source checks. It adds bilingual guidance, examples for different disciplines, explicit handling for conflicting evidence, and a manual or alternate-tool route. Local tool selection belongs to the user and their client. The package includes Markdown guidance and the license; it contains no runtime hooks, client configuration or captured search results.
