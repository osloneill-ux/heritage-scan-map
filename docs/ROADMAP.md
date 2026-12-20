# Roadmap

1. **Now:** data structure, Open Heritage 3D import (617 mapped scans), 53 hand-reviewed Archaeology Data Service scan collections, Wikidata site matching, DataCite and Sketchfab candidate lists with shortlists, a monthly refresh pull request, placeholder map.
2. **Interface:** replace `site/index.html` with the proper design (to follow). Keep the data file and attribution.
3. **Review:** work through the candidates, starting with UK and Welsh entries, and add sites from Wikidata, Cadw and RCAHMW.
4. **More sources:** Europeana 3D (needs a free API key), more ADS collections, Smithsonian, hand-picked SuperSplat and Kompakkt scenes.
5. **Bilingual:** English and Welsh interface; site names in local languages from Wikidata.
6. **Contributions:** a form for scan owners to submit their own scans and choose a licence.
7. **Hosting:** Cloudflare Worker serving `site/`, as for Planning Map Cymru. Not set up yet; nothing is live.
8. **Later:** STAC export, footprints for large sites, PMTiles if the index reaches many thousands of points.
