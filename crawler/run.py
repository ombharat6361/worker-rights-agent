"""
Generates crawler-resolved.yml with real credentials from .env and runs the Docker crawler.
"""
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

ES_URL = os.environ["ES_URL"]
ES_API_KEY = os.environ["ES_API_KEY"]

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
      - https://labour.gov.in/code-wages
      - https://labour.gov.in/employees-provident-fund
      - https://labour.gov.in/socialsecurity/general-overview
      - https://labour.gov.in/organizationsofmole/employees-provident-fund-organisation-epfo
      - https://labour.gov.in/en/statutory-organisations

  - url: https://esic.gov.in
    seed_urls:
      - https://esic.gov.in
      - https://esic.gov.in/contribution
      - https://esic.gov.in/information-benefits

  - url: https://www.epfo.gov.in
    seed_urls:
      - https://www.epfo.gov.in

  - url: https://karbwwb.karnataka.gov.in
    seed_urls:
      - https://karbwwb.karnataka.gov.in/en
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
