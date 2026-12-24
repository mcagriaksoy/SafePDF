# SafePDF Zero-Copyright Sample Assets

All files in this folder were generated programmatically from scratch using `PyMuPDF` and `Pillow` with zero copyrighted content (`CC0` / Public Domain) for local end-to-end verification of all SafePDF operations:

- `sample_document.pdf`: 3-page PDF containing sample text, an embedded raster graphic (`compress` / `to_jpg`), metadata (`extract_info` / `sanitize`), a text annotation + form widget (`flatten`), and a redaction token `CONFIDENTIAL-TEST-TOKEN` (`redact`).
- `sample_extra.pdf`: 1-page PDF used as the second input for `merge` and `watch_folder` tests.
- `sample_image.jpg`: Geometric raster image for `jpg_to_pdf`.
- `sample_stamp.png`: Transparent RGBA stamp for `sign`.

Run the full automated operation suite from the repository root:

```bash
.venv/bin/python -m unittest SafePDF.test.test_all_operations -v
```
