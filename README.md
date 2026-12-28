<p align="center">
  <img src="docs/logo.png" alt="Praxearch" width="320">
</p>

<p align="center">
  <strong>A search engine for educational clinical cases.</strong><br>
  Type a symptom, a title or a diagnosis, and get matching cases with links to the original pages.
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#evaluation">Evaluation</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="docs/praxearch-presentation.pdf">Slides</a>
</p>

![Praxearch search results for "neck mass"](docs/screenshot.png)

<p align="center"><em>The cases in this screenshot are made up.</em></p>

Built by **Chada Serrid** and **Entessar Bayasseh** for CpE 421, Information Retrieval and Organization, at Kuwait University (Spring 2026), supervised by Dr. Mohamed Allaho and Eng. Maryam Aljame. The slides are in [docs/praxearch-presentation.pdf](docs/praxearch-presentation.pdf).

## How it works

```mermaid
flowchart LR
  A["UPMC Pathology<br>and OSCEGen"] --> B["Crawler<br>(Scrapy)"]
  B --> C[("Index<br>(Apache Solr)")]
  C <--> D["Search page<br>(Flask)"]
```

1. **Crawler** (`crawler/`): a Scrapy spider visits [UPMC Pathology](https://path.upmc.edu/cases/dxindex.html) and [OSCEGen](https://oscegen.com/free-cases), cleans the text and extracts each case's diagnosis. It follows `robots.txt` and waits between requests.
2. **Index**: cases are sent to Apache Solr in batches. The case URL is the document ID, so crawling again doesn't create duplicates.
3. **Search page** (`search_app/`): a Flask app that queries Solr. Matches in the title count most, then the diagnosis, then the case text.

The search page highlights matched words, filters by final diagnosis, and sorts by relevance or diagnosis.

## Evaluation

Measured during the course on the original version:

| Test | Mean precision at 1 | Mean precision at 10 |
|---|---|---|
| Main evaluation | 0.83 | 0.34 |
| Comparison with Google Programmable Search (10 queries) | 0.90 | 0.46 |

In the comparison, both engines tied at rank 1 and Praxearch scored higher from rank 2 to rank 10. The main limit is the small number of cases indexed.

The search page in this repository was rebuilt later from the original design, so its ranking may differ from the version measured here.

## Run it

You need Python 3.10 or newer and Apache Solr with a collection called `mycollection`.

```bash
pip install -r requirements.txt
```

Start Solr, then collect the cases:

```bash
cd crawler
scrapy crawl praxearch_cases
```

Start the search page:

```bash
cd search_app
python app.py
```

Open http://localhost:5000.

If your Solr collection has another address, set the `SOLR_URL` environment variable for the search page, and change `SOLR_URL` in `crawler/praxearch/settings.py` for the crawler.

## Solr fields

| Field | Contents |
|---|---|
| `id` | Case URL |
| `px_title_text` | Title |
| `px_content_text` | Case text |
| `px_finaldiagnosis_text` | Diagnosis, searchable |
| `px_finaldiagnosis_exact1` | Diagnosis, exact value |
| `px_source_exact` | Website the case came from |
| `px_url_exact` | Link to the original case |

## Notes

- For study only, not medical advice.
- Case texts belong to their original websites and are not included in this repository.
- The page uses the Poppins font (licence in `search_app/static/fonts/LICENSE`).
