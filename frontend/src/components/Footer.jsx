// help for people who need a vaccine, and what this site is. without a list, since tests count the
// list items of the map page
function Footer() {
  return (
    <footer>
      <div className="foot">
        <div>
          <h2>Looking for a vaccine?</h2>
          <p>This site only plans clinics.</p>
          <p>
            New York City:{' '}
            <a href="https://www.nyc.gov/site/doh/services/immunization-clinics.page">immunization clinics</a>
          </p>
          <p>
            Everywhere else in New York State:{' '}
            <a href="https://www.health.ny.gov/contact/contact_information/">your county's health department</a>
          </p>
        </div>
        <p className="small">
          A personal project. It isn't a government site and gives no medical advice.
        </p>
      </div>
    </footer>
  )
}

export default Footer
