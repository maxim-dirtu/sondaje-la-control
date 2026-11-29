"""Internal prototype dashboard (T-030): a static site generated from the pipeline output.

The site reads the CSV tables that the metric commands write to ``build/`` and the canonical
registries and provenance files under ``data/``. It never computes a metric itself.
"""
