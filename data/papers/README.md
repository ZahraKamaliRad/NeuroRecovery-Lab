# Local research corpus

The application expects these PDFs in this directory before the Docker image is built:

- `9789240084278-eng.pdf`
- `CD015673.pdf`
- `podat-3rdEd-508.pdf`

PDFs are excluded from Git because redistribution permissions may vary. Obtain each file from its publisher or other authorized source and confirm its applicable terms before using or sharing it. Keep the filenames above or update the ingestion manifest/configuration accordingly. Then rebuild the API image and run the ingestion command from the root setup guide.

This directory marker is tracked so a clean checkout includes the expected directory. Do not add private, patient-identifying, or otherwise restricted documents here.
