SOLR_URL = "http://localhost:8983/solr/mycollection"
SOLR_BATCH_SIZE = 100

ITEM_PIPELINES = {
    "praxearch.pipelines.PraxearchPipeline": 300,
}

BOT_NAME = "praxearch"

SPIDER_MODULES = ["praxearch.spiders"]
NEWSPIDER_MODULE = "praxearch.spiders"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 2
CONCURRENT_REQUESTS_PER_DOMAIN = 1

# Depth-limited crawling
DEPTH_LIMIT = 3

FEED_EXPORT_ENCODING = "utf-8"
