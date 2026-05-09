"""
Generates crawler.yml with real credentials from .env and runs the Docker crawler.
"""
import os
import subprocess
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

ES_URL = os.environ["ES_URL"]
ES_API_KEY = os.environ["ES_API_KEY"]

# Strip port from URL for the host field
host = ES_URL.rstrip("/")
if host.endswith(":443"):
    host = host[:-4]

config = f"""output_sink: elasticsearch
output_index: worker-rights-docs

elasticsearch:
  host: {host}
  port: 443
  api_key: {ES_API_KEY}
  pipeline_enabled: false

max_crawl_depth: 2

domains:
  - url: https://labour.karnataka.gov.in
    seed_urls:
      - https://labour.karnataka.gov.in

  - url: https://labour.gov.in
    seed_urls:
      - https://labour.gov.in

  - url: https://www.esic.gov.in
    seed_urls:
      - https://www.esic.gov.in

  - url: https://www.epfo.gov.in
    seed_urls:
      - https://www.epfo.gov.in

  - url: https://bocwwb.karnataka.gov.in
    seed_urls:
      - https://bocwwb.karnataka.gov.in
"""

crawler_dir = Path(__file__).parent
resolved_config = crawler_dir / "crawler-resolved.yml"
resolved_config.write_text(config)
print(f"Config written to {resolved_config}")

subprocess.run([
    "docker", "run",
    "-v", f"{crawler_dir}:/config",
    "docker.elastic.co/integrations/crawler:latest",
    "jruby", "bin/crawler", "crawl", "/config/crawler-resolved.yml",
], check=True)
