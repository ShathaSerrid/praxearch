import scrapy


class PraxearchItem(scrapy.Item):
    title = scrapy.Field()
    content = scrapy.Field()
    finaldiagnosis = scrapy.Field()
    url = scrapy.Field()
    source = scrapy.Field()
    px_title_text = scrapy.Field()
    px_content_text = scrapy.Field()
    px_finaldiagnosis_text = scrapy.Field()
    px_finaldiagnosis_exact1 = scrapy.Field()
    px_source_exact = scrapy.Field()
    px_url_exact = scrapy.Field()
