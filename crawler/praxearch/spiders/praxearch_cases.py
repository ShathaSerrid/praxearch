import scrapy
import re
from praxearch.items import PraxearchItem


class PraxearchCasesSpider(scrapy.Spider):
    name = "praxearch_cases"

    allowed_domains = ["path.upmc.edu", "oscegen.com"]

    start_urls = [
        "https://path.upmc.edu/cases/dxindex.html",
        "https://oscegen.com/free-cases"
    ]

    def clean_text(self, text):
        if not text:
            return ""
        return " ".join(text.split())

    def parse(self, response):
        if "path.upmc.edu" in response.url:
            yield from self.parse_upmc_index(response)

        elif "oscegen.com" in response.url:
            yield from self.parse_oscegen_index(response)

    # =========================
    # UPMC CRAWLING
    # =========================

    def parse_upmc_index(self, response):
        for link in response.css("a"):
            href = link.css("::attr(href)").get()

            if not href:
                continue

            full_url = response.urljoin(href)

            if "/cases/case" in full_url and full_url.endswith(".html"):
                yield response.follow(
                    full_url,
                    callback=self.parse_upmc_case
                )

    def parse_upmc_case(self, response):
        title = response.css("h1::text").get()

        if not title:
            title = response.css("title::text").get()

        title = self.clean_title(title)

        text_parts = response.css(
            "body p::text, "
            "body li::text, "
            "body td::text, "
            "body th::text, "
            "body h1::text, "
            "body h2::text, "
            "body h3::text"
        ).getall()

        content = " ".join(
            self.clean_text(part)
            for part in text_parts
            if self.clean_text(part)
        )

        content = self.clean_content(content)

        diagnosis_link = response.xpath(
            '//a[contains(translate(normalize-space(text()), '
            '"ABCDEFGHIJKLMNOPQRSTUVWXYZ", '
            '"abcdefghijklmnopqrstuvwxyz"), "diagnosis")]/@href'
        ).get()

        if not diagnosis_link:
            diagnosis_link = response.xpath(
                '//a[contains(translate(normalize-space(text()), '
                '"ABCDEFGHIJKLMNOPQRSTUVWXYZ", '
                '"abcdefghijklmnopqrstuvwxyz"), "discussion")]/@href'
            ).get()

        if diagnosis_link:
            yield response.follow(
                response.urljoin(diagnosis_link),
                callback=self.parse_upmc_diagnosis_page,
                meta={
                    "title": title,
                    "content": content,
                    "case_url": response.url
                }
            )
        else:
            self.logger.warning(f"No diagnosis/discussion link found: {response.url}")

    def parse_upmc_diagnosis_page(self, response):
        title = response.meta.get("title", "")
        content = response.meta.get("content", "")
        case_url = response.meta.get("case_url", response.url)

        lines = [
            self.clean_text(line)
            for line in response.xpath("//body//text()").getall()
            if self.clean_text(line)
        ]

        finaldiagnosis = self.extract_upmc_final_diagnosis(lines)

        if not finaldiagnosis:
            self.logger.warning(f"No UPMC diagnosis found: {response.url}")
            return

        yield self.build_item(
            title=title,
            content=content,
            finaldiagnosis=finaldiagnosis,
            url=case_url,
            source="UPMC Pathology"
        )

    def extract_upmc_final_diagnosis(self, lines):
        stop_words = [
            "discussion",
            "comment",
            "references",
            "case presentation",
            "clinical history",
            "microscopic description",
            "gross description"
        ]

        for i, line in enumerate(lines):
            lower = line.lower()

            if "final diagnosis" in lower or "pathologic diagnosis" in lower:
                diagnosis = re.sub(
                    r".*?(final diagnosis|pathologic diagnosis)\s*[:\-–]*\s*",
                    "",
                    line,
                    flags=re.IGNORECASE
                )

                diagnosis = self.clean_diagnosis(diagnosis)

                if self.is_valid_diagnosis(diagnosis):
                    return diagnosis

                collected = []

                for next_line in lines[i + 1:i + 6]:
                    next_lower = next_line.lower()

                    if any(stop in next_lower for stop in stop_words):
                        break

                    collected.append(next_line)

                diagnosis = self.clean_diagnosis(" ".join(collected))

                if self.is_valid_diagnosis(diagnosis):
                    return diagnosis

        return ""

    # =========================
    # OSCEGEN CRAWLING
    # =========================

    def parse_oscegen_index(self, response):
        for link in response.css("a"):
            href = link.css("::attr(href)").get()

            if not href:
                continue

            full_url = response.urljoin(href)

            if "oscegen.com" in full_url and "/free-cases" in full_url:
                if full_url.rstrip("/") != "https://oscegen.com/free-cases":
                    yield response.follow(
                        full_url,
                        callback=self.parse_oscegen_case
                    )

    def parse_oscegen_case(self, response):
        title = response.css("h1::text").get()

        if not title:
            title = response.css("title::text").get()

        title = self.clean_text(title)

        lines = [
            self.clean_text(line)
            for line in response.xpath("//body//text()").getall()
            if self.clean_text(line)
        ]

        page_text = " ".join(lines)

        finaldiagnosis = self.extract_oscegen_diagnosis(lines)

        if not finaldiagnosis:
            self.logger.warning(f"No OSCEGen diagnosis found: {response.url}")
            return

        content = self.clean_oscegen_content(page_text)

        yield self.build_item(
            title=title,
            content=content,
            finaldiagnosis=finaldiagnosis,
            url=response.url,
            source="OSCEGen"
        )

    def extract_oscegen_diagnosis(self, lines):
        for line in lines:
            lower = line.lower()

            if lower.startswith("diagnosis:"):
                return self.clean_diagnosis(line.split(":", 1)[1])

            if lower.startswith("primary diagnosis:"):
                return self.clean_diagnosis(line.split(":", 1)[1])

            if "final diagnosis:" in lower:
                return self.clean_diagnosis(line.split(":", 1)[1])

        return ""

    # =========================
    # SHARED HELPERS
    # =========================

    def build_item(self, title, content, finaldiagnosis, url, source):
        item = PraxearchItem()

        item["px_title_text"] = self.clean_text(title)
        item["px_content_text"] = self.clean_text(content)
        item["px_finaldiagnosis_text"] = self.clean_text(finaldiagnosis)
        item["px_finaldiagnosis_exact1"] = self.clean_text(finaldiagnosis)
        item["px_source_exact"] = source
        item["px_url_exact"] = url

        return item

    def clean_title(self, title):
        title = self.clean_text(title)
        title = title.replace("UPMC Pathology", "")
        title = title.replace("University of Pittsburgh", "")
        title = title.strip(" |-")
        return title

    def clean_content(self, content):
        content = self.clean_text(content)

        noise_phrases = [
            "Home",
            "About Us",
            "For Patients",
            "School of Medicine",
            "Health Sciences Portal",
            "Faculty Development",
            "Pathology as a Career",
            "Training in Pathology",
            "PathConsult",
            "CME",
            "Online Conferences",
            "Feedback",
            "Disclaimer"
        ]

        for phrase in noise_phrases:
            content = content.replace(phrase, "")

        return self.clean_text(content)

    def clean_oscegen_content(self, content):
        content = self.clean_text(content)

        stop_phrases = [
            "Want more?",
            "Generate and iterate",
            "Visit app",
            "Sign in",
            "Log in"
        ]

        for phrase in stop_phrases:
            index = content.find(phrase)

            if index != -1:
                content = content[:index]

        return self.clean_text(content)

    def clean_diagnosis(self, diagnosis):
        diagnosis = self.clean_text(diagnosis)

        diagnosis = re.sub(
            r"final diagnosis\s*[:\-–]*",
            "",
            diagnosis,
            flags=re.IGNORECASE
        )

        diagnosis = re.sub(
            r"pathologic diagnosis\s*[:\-–]*",
            "",
            diagnosis,
            flags=re.IGNORECASE
        )

        diagnosis = re.sub(
            r"primary diagnosis\s*[:\-–]*",
            "",
            diagnosis,
            flags=re.IGNORECASE
        )

        diagnosis = re.split(
            r"\bDiscussion\b|\bComment\b|\bReferences\b|\bEvidence\b",
            diagnosis,
            flags=re.IGNORECASE
        )[0]

        return diagnosis.strip(" .:-–")

    def is_valid_diagnosis(self, diagnosis):
        if not diagnosis:
            return False

        words = diagnosis.split()

        if len(words) > 25:
            return False

        bad_values = [
            "diagnosis",
            "final diagnosis",
            "pathologic diagnosis",
            "discussion",
            "case",
            "references"
        ]

        if diagnosis.lower() in bad_values:
            return False

        return True
