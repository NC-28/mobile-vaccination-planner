import { Fragment } from 'react'
import { Cell, Row, Table } from '../components/Table.jsx'
import Title from '../components/Title.jsx'
import { DOSES_PER_SITE, FEMA_PLAYBOOK } from '../limits.js'
import { DATA_LEAD } from '../pageWords.js'
import { DATA } from '../pages.js'
import { COPYRIGHT } from '../streets.js'

export const SOURCES_TABLE = 'Sources'
// the columns of the table
const WHAT = 'What'
const FROM = 'From'
const AS_OF = 'As of'
const HOW_MANY = 'How many'
const OSM = { name: '© OpenStreetMap contributors', url: COPYRIGHT }
const NCES_LOCATIONS = 'https://nces.ed.gov/programs/edge/Geographic/SchoolLocations'

// where each number comes from. the counts are those of README.md, the dates those of the data's own READMEs
export const SOURCES = [
  {
    what: 'Areas and their people',
    from: [{ name: 'US Census Bureau, Centers of Population', url: 'https://www.census.gov/geographies/reference-files/2020/geo/2020-centers-population.html' }],
    asOf: '2020 Census',
    count: '5,411 areas',
  },
  {
    what: 'Vaccination sites',
    from: [
      {
        name: "Medicare's drug plan networks",
        url: 'https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/monthly-prescription-drug-plan-formulary-and-pharmacy-network-information',
      },
      { name: 'the federal provider registry (NPPES)', url: 'https://download.cms.gov/nppes/NPI_Files.html' },
    ],
    asOf: 'November 18, 2026 for the networks, December 14, 2026 for the registry',
    count: '4,674 pharmacies in New York, and those of the other states',
  },
  {
    what: 'Public schools',
    from: [
      { name: 'National Center for Education Statistics, school locations', url: NCES_LOCATIONS },
      {
        name: 'its school characteristics',
        url: 'https://nces.ed.gov/opengis/rest/services/K12_School_Locations/EDGE_ADMINDATA_PUBLICSCH_2425/MapServer/1',
      },
    ],
    asOf: 'The school year 2025-26, published December 11, 2026, and the characteristics of 2024-25',
    count: '4,831',
  },
  {
    what: 'Colleges',
    from: [
      { name: 'National Center for Education Statistics, college locations', url: NCES_LOCATIONS },
      { name: 'its directory of colleges', url: 'https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip' },
    ],
    asOf: '2025-26, published September 25, 2026, and the directory of 2024',
    count: '305',
  },
  {
    what: 'Libraries',
    from: [
      {
        name: 'Institute of Museum and Library Services, Public Libraries Survey',
        url: 'https://www.imls.gov/research-evaluation/surveys/public-libraries-survey-pls',
      },
    ],
    asOf: 'The survey of 2024',
    count: '1,055',
  },
  {
    what: 'City, town and village halls',
    from: [{ name: 'US Geological Survey, The National Map', url: 'https://carto.nationalmap.gov/arcgis/rest/services/structures/MapServer' }],
    asOf: 'December 20, 2026, when it was downloaded. Its records are from 2018 to 2026',
    count: '1,220',
  },
  { what: 'Community centers', from: [OSM], asOf: 'December 20, 2026', count: '535' },
  { what: 'Streets behind the maps', from: [OSM], asOf: 'Today', count: "None. They're only to look at, and no number depends on them" },
]

// each source, what it gives, how old it is and how many
export function SourcesTable() {
  return (
    <Table label={SOURCES_TABLE} head={[WHAT, FROM, AS_OF, HOW_MANY]}>
      {SOURCES.map(({ what, from, asOf, count }) => (
        <Row key={what}>
          <Cell name>{what}</Cell>
          <Cell label={FROM}>
            {from.map(({ name, url }, i) => (
              <Fragment key={url}>
                {i > 0 && ' and '}
                <a href={url}>{name}</a>
              </Fragment>
            ))}
          </Cell>
          <Cell label={AS_OF}>{asOf}</Cell>
          <Cell label={HOW_MANY}>{count}</Cell>
        </Row>
      ))}
    </Table>
  )
}

// where the numbers come from, how old they are, and what they can't tell you
function DataPage() {
  return (
    <article className="text-page data-page">
      <Title>{DATA.title}</Title>
      <p className="lead">{DATA_LEAD}</p>

      <h2>Sources</h2>
      <SourcesTable />

      <h2>What the numbers leave out</h2>
      <ul>
        <li>Distances are straight lines. A river or a hill in between doesn&apos;t count, and the way by road is longer.</li>
        <li>The people are those of the 2020 Census, and each area is one point.</li>
        <li>
          Vaccination sites are the pharmacies in Medicare&apos;s drug plan networks, with their names and addresses from the
          federal provider registry. Tribal and Indian Health Service pharmacies are among them, though they serve their own
          patients, not everyone. Hospital and mail-order pharmacies are left out, and so are those only for long-term care, and a
          pharmacy that no drug plan has in its network. Doctors&apos; offices and clinics without a pharmacy aren&apos;t in the data,
          and neither is a pharmacy whose address none of the tools could place.
        </li>
        <li>Nobody has checked that each pharmacy is open today, or which vaccines it gives.</li>
        <li>Nobody has asked the candidate sites either. A school may say no. None of the loaded places has opening hours.</li>
        <li>
          {`Every loaded candidate site counts as big enough for ${DOSES_PER_SITE} doses a day. That's `}
          <a href={FEMA_PLAYBOOK}>FEMA&apos;s planning figure for a mobile clinic</a>
          {', not a fact about the building.'}
        </li>
        <li>
          Reaching an area isn&apos;t vaccinating everyone in it. An area counts as reached when a clinic comes within the radius for a
          day, even if it has fewer doses than the area has people.
        </li>
        <li>The app measures how far away people are. It doesn&apos;t know who needs a vaccine, or who wants one.</li>
        <li>Each campaign is planned by itself. Two can send out the same mobile unit on the same day.</li>
        <li>A few places are listed under the wrong county in the sources.</li>
        <li>Most names come in capitals, and the app writes them normally. A few abbreviations may look wrong.</li>
      </ul>

      <h2>Credits</h2>
      <p>
        {'Community centers, streets and the positions of some pharmacies: © OpenStreetMap contributors, available under the '}
        <a href={OSM.url}>Open Database License</a>.
      </p>
      <p>Typefaces: Montserrat and Public Sans, both under the SIL Open Font License.</p>
    </article>
  )
}

export default DataPage
