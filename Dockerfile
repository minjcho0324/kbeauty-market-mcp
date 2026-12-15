# Container for hosts that run an MCP server over stdio (Glama, Docker, any container scheduler).
# The server is Apify's actors-mcp-server, exposing the two K-beauty Actors as tools.
FROM node:20-slim

# Apify API token (https://console.apify.com/account/integrations)
ENV APIFY_TOKEN=""

# Keep npx quiet and cache the package at build time so startup is fast.
ENV npm_config_yes=true
RUN npx --yes @apify/actors-mcp-server --help >/dev/null 2>&1 || true

ENTRYPOINT ["npx", "--yes", "@apify/actors-mcp-server", \
  "--actors", "seoul_data_lab~kbeauty-margin-trend-intel,seoul_data_lab~cosme-japan-kbeauty-monitor,seoul_data_lab~korea-pulse-mcp"]
