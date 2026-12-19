# Local research corpus

Download the full-text PDFs from the sources below or through authorized institutional access. Save them under these exact filenames in this directory before building the API image and indexing the corpus.

| Filename | Publication and authorized source | Rights notes |
| --- | --- | --- |
| `9789240084278-eng.pdf` | World Health Organization (2023), *Mental Health Gap Action Programme (mhGAP) guideline for mental, neurological and substance use disorders*, third edition. [Official publication and download](https://www.who.int/publications/i/item/9789240084278). | The publication's copyright page states [CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/). Follow attribution, noncommercial and share-alike terms as applicable, and check third-party content. [Copyright page](https://iris.who.int/bitstream/handle/10665/374250/9789240084278-eng.pdf#page=4). |
| `podat-3rdEd-508.pdf` | National Institute on Drug Abuse (2018), *Principles of Drug Addiction Treatment: A Research-Based Guide*, third edition. [Official archived PDF](https://archives.nida.nih.gov/sites/default/files/podat-3rdEd-508.pdf). | The [AHRQ resource listing](https://integrationacademy.ahrq.gov/resources/7161) identifies the publication as public domain. Credit NIDA and check any separately attributed material. |
| `CD015673.pdf` | Cochrane (2025), *Combined pharmacological and psychosocial interventions for alcohol use disorder*, CD015673. [PubMed Central](https://pmc.ncbi.nlm.nih.gov/articles/PMC11924338/) · [PubMed record](https://pubmed.ncbi.nlm.nih.gov/40110869/) · [Publisher DOI](https://doi.org/10.1002/14651858.CD015673.pub2). | Copyright © 2025 The Cochrane Collaboration, published by John Wiley & Sons. Follow the article's current access and reuse terms. Access to the article alone does not grant blanket redistribution rights. |

PDF files and the embedding model cache are intentionally excluded from Git. The repository's MIT code license does not apply to these research publications, the text extracted from them, or any third-party model. Before submitting document excerpts to a remote model provider, check the relevant source terms and the provider's data-use policy. Keep patient-identifying, private and otherwise restricted documents outside this directory.

If a PDF is added after the API image was built, rebuild that service before ingestion. From the repository root

```bash
docker compose up --build -d api
docker compose exec api python -m backend.retrieval_cli embed
```

The database stores extracted passages and embeddings in the local Docker volume. The research source endpoint serves known local PDFs for citation inspection. Keep this application bound to localhost for classroom use.
