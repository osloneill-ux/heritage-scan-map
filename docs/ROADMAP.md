# Roadmap

1. **Now:** data structure, Open Heritage 3D import (617 mapped scans), 63 hand-reviewed Archaeology Data Service scan collections, Wikidata site matching, DataCite and Sketchfab candidate lists with shortlists, a monthly refresh pull request, the map interface.
2. **Interface:** Terracotta Sunlit Studio design in `site/` (search, type filters, map layers, scan panel, Sketchfab viewer, credits). Next: share links per site and a page per site.
3. **Review:** work through the candidates, starting with UK and Welsh entries, and add sites from Wikidata, Cadw and RCAHMW.
4. **More sources:** Europeana 3D (needs a free API key), more ADS collections, Smithsonian, hand-picked SuperSplat and Kompakkt scenes.
5. **Bilingual:** English and Welsh interface; site names in local languages from Wikidata.
6. **Contributions:** a form for scan owners to submit their own scans and choose a licence.
7. **Hosting:** live since 20 December 2026 at https://heritage-scan-map.osl-oneill-492.workers.dev/. A Cloudflare Worker serves `site/`, as for Planning Map Cymru, and redeploys on each merge to `main`. Next: a custom domain.
8. **Later:** STAC export, footprints for large sites, PMTiles if the index reaches many thousands of points.
