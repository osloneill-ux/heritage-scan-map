# Data sources

Where the map's records come from, how each one may be collected, and what we owe it.
Last reviewed: 20 December 2026. Terms change, so re-read a source's terms before scaling up a collector.

The map is an index. It stores metadata and a link for each scan and never copies scan files,
thumbnails or descriptions unless the licence allows it and the row records that (see GROUND-RULES.md).

## Status key

- **In use**: a collector exists and runs.
- **Next**: an official API or open data feed exists; collector not yet written.
- **Hand-pick**: add entries one at a time by hand. No automated collection.
- **Ask first**: terms unclear or restrictive; write to the owner before collecting.
- **Gazetteer**: not scans, but used to name and place sites.

## Scan sources

| Source | Status | How | Licence of the metadata | Licence of the scans | Notes |
|---|---|---|---|---|---|
| Open Heritage 3D | In use | DataCite REST API, DOI prefixes `10.26301` and `10.34946` (`collectors/datacite.py openheritage3d`) | CC0 (DataCite) | Set per dataset by the contributor: mostly CC BY-NC variants, some CC BY 4.0, some restricted | 655 DOIs, 617 with coordinates (20 Dec 2026). The openheritage3d.org website runs a bot check, so never collect from the website itself; DataCite is the route. |
| DataCite (all repositories) | In use | DataCite REST API keyword search (`collectors/datacite.py search`) | CC0 | Varies per record | Covers Zenodo, the Archaeology Data Service, university repositories and others. Results go to `data/candidates/` for review. Most records have no coordinates. |
| Sketchfab | In use (hand-picked; candidates kept private) | Data API v3 search, category `cultural-heritage-history` (`collectors/sketchfab.py`) | Sketchfab terms | Per model: CC licences, Standard, Editorial, or none (view only) | Metadata and links only. Terms of Use s.5 bar collecting content to make it "available to others to use, download or copy". Embeds must use the unaltered Sketchfab viewer. Candidates are kept in the private repository. Historic Environment Scotland: 59 building and site models picked by hand from its 576 (the rest are mostly museum objects) and linked, all at HES Properties in Care. 55 are view only on Sketchfab. |
| Zenodo | Covered by DataCite | Zenodo DOIs come through the DataCite search | CC0 (via DataCite) | Per record | Tested December 2026: the REST API's `bounds` map-area filter is ignored (a Wales box returns the same totals as the whole world), so a separate Zenodo collector adds nothing. |
| Smithsonian 3D | Next | 3D API `/api/v1.0/content/file/search` | Open Access | Open Access (CC0) | Mostly museum objects, not buildings; low priority for a site map. |
| Europeana | Next | Search API with a free key; filter to 3D type | CC0 metadata | Rights statement per item | Thousands of European institutions; only some 3D items are buildings or sites. |
| Archaeology Data Service | In use (hand-reviewed, 63 collections) | DataCite search of prefix 10.5284 for scan words, then licence, citation and location read from each ADS collection page (robots.txt allows this; go slowly) | Per collection | Per collection | 46 added: 13 'Tracing the Past' vault laser scans (11 CC BY 4.0; Norton Priory and Norwich CC BY-NC 4.0), and 33 building, monument and object surveys (12 CC BY 4.0, 21 OGL v3.0, mostly HS2 building recording). Excavation archives with only trench photogrammetry are left out. Some older collection pages return Forbidden to scripts; never work around this, list them in `data/candidates/ads_check_by_hand.csv` and check them by hand in a browser. Older collections use the ADS Terms of Use and Access (`ads-terms`: research, learning and teaching with credit, no selling); link only. Wrecks and caves are generalised. Scotland: the 10 ACCORD community 3D collections (2014) are added; Maeshowe's runes (10.5284/1050103, CC BY 4.0) are RTI imaging, not 3D, so left out. DataCite's licence field can differ from the ADS page, so the ADS page wins. |
| Historic Environment Scotland: trove.scot (formerly Canmore) | Do not use | None. Canmore was switched off on 24 June 2025 and replaced by trove.scot | Content: per item, mostly personal and educational use only | — | trove.scot's terms (section 8, December 2026) ban any bot, scraper or automated access, and the site has a bot check. Link to trove.scot place pages by hand only. HES's own 3D models are published on Sketchfab (about 570 models), and the Scottish Ten Orkney scans are already in the Open Heritage 3D import. |
| SuperSplat (superspl.at) | Hand-pick | Scene pages only | — | Per scene; check each | Its robots.txt allows scene pages but disallows `/api/` and the `/s` viewer. Terms page could not be read; confirm before embedding. Strong source of heritage splats. |
| Kompakkt | Hand-pick | Public instance at kompakkt.de | — | Per object | Open-source heritage viewer and repository with point clouds and splats. |
| FUNES 3DGS collection | Hand-pick | Project pages | — | Check | Small curated set of archaeological splats. |
| Polycam Explore | Ask first | — | — | Per capture | Has a public map of captures by location. Terms could not be checked. |
| Luma AI, Scaniverse, other splat apps | Ask first | — | — | Per capture | Check terms and whether captures are public. |
| Scan the World (MyMiniFactory) | Ask first | — | — | Per model | Aimed at 3D printing objects rather than survey data. |
| Direct contributors | Hand-pick | Contribution form (planned) | — | Chosen by the contributor | Ask contributors to pick an open licence and confirm they hold the rights. |

## Gazetteers (to name and place sites)

| Source | How | Licence | Attribution |
|---|---|---|---|
| Wikidata | SPARQL query service, used by `collectors/wikidata_sites.py` | CC0 | None required. Matches located scans to named heritage sites within 1 km and gives names in many languages, coordinates and heritage IDs, such as P1459 Cadw Building ID. Matches go to `data/candidates/site_matches.csv`; only close matches that are clearly the same place are applied, and each is marked 'check'. A match is held back for a person to review if it shares only general words such as 'farm' or 'church', covers less than half of the item's own name, is an event, road or object rather than a place, is a different church denomination, or looks like the village around a named building. `tests/test_wikidata_rule.py` checks the rule against matches already reviewed by hand. Run one lookup at a time: three at once hit Wikidata's rate limit, and the script stops when that happens. The 'Match sites on Wikidata' GitHub Action runs it slowly and opens a pull request. |
| HES National Record of the Historic Environment (site points) | HES portal downloads and Atom feed (`inspire.hes.scot`), an official feed | OGL v3.0 | "Contains Historic Environment Scotland and Ordnance Survey data © Historic Environment Scotland © Crown copyright and database right [year]" | Not yet used. Over 300,000 Scottish site points with names and record links; a candidate gazetteer for Scottish sites, as Cadw is for Wales. |
| HES Properties in Care (site points) | HES INSPIRE download feed, `inspire.hes.scot/AtomService/DATA/pic.zip` (official) | OGL v3.0 | "Contains Historic Environment Scotland data © Historic Environment Scotland Scottish Charity No. SC045925 [year]" | In use: places the HES Sketchfab models at the 336 sites HES looks after (47 used, site IDs `hes-pic…`). Coordinates converted from British National Grid. |
| Cadw listed buildings and scheduled monuments (Wales) | DataMapWales WFS | Open Government Licence v3.0 | "Designated Historic Asset GIS Data, The Welsh Historic Environment Service (Cadw), [date received], licensed under the Open Government Licence" |
| National Monuments Record of Wales (RCAHMW) | DataMapWales layer, updated quarterly | Open Government Licence v3.0 | "This site data is from the National Monuments Record of Wales (NMRW), produced by the Royal Commission on the Ancient and Historical Monuments of Wales (RCAHMW). © Crown Database Right: RCAHMW, licensed under the Open Government Licence 3.0." |
| National Heritage List for England | Historic England ArcGIS FeatureServer, updated daily (British National Grid) | Open Government Licence | Follow the Open Data Hub terms |
| OpenStreetMap | Basemap via OpenFreeMap | ODbL | "© OpenStreetMap contributors", always visible |

## References

- DataCite metadata is CC0: https://support.datacite.org/docs/harvesting-datacite-doi-metadata
- DataCite REST API: https://support.datacite.org/docs/api
- Open Heritage 3D FAQ: https://openheritage3d.org/faq
- Open Heritage 3D example record and citation format: https://doi.org/10.34946/D6JK5H
- Sketchfab Terms of Use: https://sketchfab.com/terms
- Sketchfab Data API v3: https://sketchfab.com/developers/data-api/v3
- Zenodo REST API: https://developers.zenodo.org/
- Smithsonian 3D API: https://3d-api.si.edu/api-docs/
- Europeana APIs: https://pro.europeana.eu/page/api-rest-console
- Europeana 3D content tiers: https://europeana.atlassian.net/wiki/spaces/EF/pages/3270115340/ContentTier+2-4+3D+type
- Archaeology Data Service APIs: https://www.re3data.org/repository/r3d100000006
- SuperSplat publishing: https://developer.playcanvas.com/user-manual/supersplat/publishing/
- SuperSplat robots.txt: https://superspl.at/robots.txt
- Kompakkt: https://kompakkt.de/ and https://github.com/Kompakkt/Repo
- Polycam Explore: https://poly.cam/llms.txt
- Cadw listed buildings on DataMapWales: https://datamap.gov.wales/layers/inspire-wg:Cadw_ListedBuildings
- RCAHMW open data: https://rcahmw.gov.uk/were-making-our-site-database-available-under-an-open-government-licence/
- NMRW terrestrial sites metadata: https://datamap.gov.wales/layers/geonode:rcahmw_nmrw_terrestrialsites_rcahmw_bng/metadata_detail
- Historic England NHLE API: https://www.api.gov.uk/he/national-heritage-list-for-england-nhle/
- Historic England Open Data Hub terms: https://historicengland.org.uk/terms/website-terms-conditions/open-data-hub/
- Wikidata Cadw Building ID: https://www.wikidata.org/wiki/Property:P1459
