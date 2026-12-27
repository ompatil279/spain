# 002 • Eixample survey boundary and holdouts

## Why these streets

[Barcelona City Council](https://www.barcelona.cat/capitalmundialarquitectura/ca/espai/placa-cosell-de-cent-girona) identifies this pedestrian-priority square. The chosen anchor is [shared footway node 11142084213](https://www.openstreetmap.org/node/11142084213), 41.3949996 N, 2.1709084 E on ways 1201763787 and 1201763788. It replaces a preliminary station-based estimate. A point in the square is more useful than a metro stop for a walking route.

An odd 3 × 3 selection cannot be symmetric round a four-way junction without cutting blocks. Include the four adjoining blocks, extend towards Roger de Llúria for the Consell approach and València for the Girona exit. Cross Roger de Llúria, Bruc, Girona and Bailèn with Diputació, Consell de Cent, Aragó and València. The sixteen shared street junctions define nine whole review cells. Average coincident street-name clusters at split junctions, then connect adjacent centres. These inferred boundaries divide street space for acquisition. Do not use as building outlines, surveyed curbs or routing edges.

A trial tracing individual road branches folded back at split junctions and failed validity checks. The final approach retains actual network links for walking and tests block topology separately. See [map](../../geospatial/pilot.svg) and [GeoJSON](../../geospatial/pilot.geojson).

## Network envelope

Keep six candidate gate nodes in a separate rectangular buffer inside the acquired extent. Directed way order suggests these movements. Confirm restrictions beyond each boundary before injecting demand. No routing across the square for motor through traffic.

|Gate|Junction|Candidate movement|
|---|---|---|
|G1|Pau Claris × Aragó|Aragó outbound towards lower street numbers|
|G2|Bruc × Mallorca|Bruc inbound towards València|
|G3|Sant Joan × Aragó|Aragó inbound towards Bailèn|
|G4|Gran Via × Girona|Gran Via outbound towards Tetuan|
|G5|Gran Via × Roger de Llúria|Roger de Llúria inbound towards Diputació|
|G6|Pau Claris × Diputació|Pau Claris outbound towards Gran Via|

The 2026-12-26 OSM XML request was reduced after the larger box exceeded 50,000 nodes. The offline ODbL subset preserves 913 ways and 2,920 referenced nodes. It omits relations, personal edit metadata and unrelated layers. Revisit turn restrictions in 04 before traffic. The snapshot date describes retrieval, not a field visit.

## Plan against built evidence

The [July 2022 plan](https://media-edg.barcelona.cat/wp-content/uploads/2022/07/01193331/Eixos-Verds_juliol22.pdf) proposes pedestrian priority, bidirectional shared cycling, regulated loading and interrupted motor access. [ARA, 12 July 2023](https://www.ara.cat/societat/barcelona/sorra-furgonetes-descarregant-limits-terrasses-debut-superilla-l-eixample_1_4753390.html) documents the new square and delivery vehicles. [Betevé](https://beteve.cat/societat/queixes-sorra-placa-superilla-eixample/) reports loose surface material. The [ICGC WMS](https://www.icgc.cat/en/Geoinformation-and-Maps/Online-services-Geoservices/WMS-Orthoimages/WMS-Territorial-Orthophoto) image shows a light central surface with trees, connected diagonally to streets. The 25 cm pixel sample at J reports a flight window of 18–28 June 2025. Do not extrapolate that window to the entire mosaic. The image cannot establish today's access hours or curb heights.

|Open issue|Evidence and disposition|
|---|---|
|S1 curb continuity|Canopy and shadow obscure ramps. Measure lips, slopes and tactile paving at all four approaches before collision work.|
|S2 Bruc crossing|Way 1192962000 says uncontrolled, node 30242867 indicates signals. Obtain dated views of both approaches and locate poles.|
|S3 Aragó crossing|Way 1185524854 says uncontrolled, nodes 11012432319 and 30243249 indicate signals. Resolve cycle and main carriageway phases separately.|
|S4 permissions|Ways 1112878635 and 1112878637 indicate one-way living streets, reverse cycling and 10 km/h. Delivery evidence grants no permission. Block motor trips pending sign, permit and time-window checks.|
|S5 reference quality|Replace or corroborate uncertain image picks with independent measured control for any sub-metre claim. No signal or timing inference from paint.|

## Route and references

From A near Bruc follow Consell northeast, turn at J after 150 m and continue northwest on Girona past Aragó to B. Dijkstra uses shared OSM nodes and eligible two-way pedestrian links, trimming the first and last segment by interpolation. This demonstrates graph connectivity only. Verify ramps, construction, crossing protection, storefront access and obstructions on foot before 06. The later real-time minute uses a shorter section.

- P01–P10 in inputs/orthophoto.json are manual ground-image picks on an independent raster. Never fit with them. Pixel centres use a top-left zero-based index, 0.25 m sampling, ETRS89 / UTM 31N. EPSG:25831 applies to this source. Decimal places describe pixel arithmetic only. The imagery has unknown absolute error here. Occlusion and changing paint require a second review, particularly P03, P04 and P10. Reobserve matching physical targets before calculating residuals.
- H1–H10 are supplementary Commons landmark cues with unknown precision. Object coordinates cannot establish a camera pose.
- C1–C6 in inputs/review.json link six CC BY-SA images with credits, date and lens metadata. C1–4 document historic Forn Sarret details before the redesign. C5 covers Aragó during works and C6 covers Casa Fabra. No licensed pixels copied from these pages. Use original links for review. Reconfirm current façades and acquire matched views at eye height with focal equivalent, height, true heading and position for 09. Excluded the implausible 41.386759 N plaque photo tag. No matched camera or visual pass yet.

## Rights

Street data and derived street geometry © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). Keep this notice and provide the adapted street database under ODbL on distribution. ICGC territorial orthophoto 2025 and derived image checks under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cropped and annotated by URBANX. Preserve separate source layers and credits. All other register links are references unless a checksum and permissions are recorded. Null means no acquired bytes or unknown date. The three datos.gob.es catalogue requests returned 503. Confirm terms and versions before import. Review distribution independently before release.
