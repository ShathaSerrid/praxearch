import pysolr
from itemadapter import ItemAdapter


class PraxearchPipeline:

    def __init__(self, solr_url, batch_size):
        self.solr_url = solr_url
        self.batch_size = batch_size
        self.items_batch = []
        self.solr = None

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            solr_url=crawler.settings.get("SOLR_URL"),
            batch_size=crawler.settings.getint("SOLR_BATCH_SIZE", 100)
        )

    def open_spider(self, spider):
        self.solr = pysolr.Solr(
            self.solr_url,
            always_commit=True,
            timeout=10
        )

    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        diagnosis = adapter.get("px_finaldiagnosis_text", "")
        url = adapter.get("px_url_exact", "")

        if not diagnosis:
            spider.logger.warning(f"Skipped item with empty diagnosis: {url}")
            return item

        solr_document = {
            "id": url,
            "px_title_text": adapter.get("px_title_text", ""),
            "px_content_text": adapter.get("px_content_text", ""),
            "px_finaldiagnosis_text": diagnosis,
            "px_finaldiagnosis_exact1": adapter.get("px_finaldiagnosis_exact1", ""),
            "px_source_exact": adapter.get("px_source_exact", ""),
            "px_url_exact": url
        }

        self.items_batch.append(solr_document)

        if len(self.items_batch) >= self.batch_size:
            self.upload_batch()

        return item

    def close_spider(self, spider):
        if self.items_batch:
            self.upload_batch()

    def upload_batch(self):
        self.solr.add(self.items_batch)
        self.items_batch = []
