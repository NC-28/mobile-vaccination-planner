import { Link } from 'react-router-dom'
import { MAP_LINK } from '../components/ErrorPage.jsx'
import Title from '../components/Title.jsx'
import { HOME, MAP, NOT_FOUND_TITLE } from '../pages.js'

function NotFoundPage({ as }) {
  return (
    <div className="text-page">
      <Title as={as} tab="Page not found">{NOT_FOUND_TITLE}</Title>
      <p>The address may have a typo.</p>
      <p className="actions">
        <Link className="button main" to={MAP.path}>{MAP_LINK}</Link>
        <Link to={HOME.path}>Go to the first page</Link>
      </p>
    </div>
  )
}

export default NotFoundPage
