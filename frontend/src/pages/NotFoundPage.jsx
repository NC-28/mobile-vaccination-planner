import { Link } from 'react-router-dom'
import { MAP_LINK } from '../components/ErrorPage.jsx'
import Title from '../components/Title.jsx'
import { HOME, MAP, NOT_FOUND } from '../pages.js'

function NotFoundPage({ as }) {
  return (
    <div className="text-page">
      <Title as={as} tab={NOT_FOUND.title}>{NOT_FOUND.heading}</Title>
      <p className="lead">{NOT_FOUND.lead}</p>
      <p className="actions">
        <Link className="button main" to={MAP.path}>{MAP_LINK}</Link>
        <Link to={HOME.path}>Go to the first page</Link>
      </p>
    </div>
  )
}

export default NotFoundPage
