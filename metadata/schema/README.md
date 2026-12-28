# DCAT-US 3.0 JSON Schema (copy)

This folder holds a copy of the DCAT-US 3.0 JSON Schema definitions from GSA:

- **Source:** [github.com/GSA/dcat-us](https://github.com/GSA/dcat-us), folder `jsonschema/definitions/`
- **Version:** commit [`a1dbaa0`](https://github.com/GSA/dcat-us/tree/a1dbaa040bab275abefc6df4fb77ed2ca18d920f/jsonschema/definitions), October 6, 2026
- **License:** CC0 1.0. The schema is a work of the United States Government, and it is in the public domain.

QDT did not change these files. The program [`metadata/build_dcat.py`](../build_dcat.py) uses them to examine [`metadata/dcat-us.json`](../dcat-us.json). With a local copy, the test does not need a network connection.

To use a newer version of the schema, replace the files in `dcat-us-3.0.0/definitions/` with the files from a newer commit. Then change the commit in this file, and run the tests.
