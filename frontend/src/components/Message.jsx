import Icon from './Icon.jsx'

// says that something needs attention, or went wrong with error. alert is for one that comes after an
// action, so that it's read out
function Message({ error, alert, children }) {
  return (
    <div className={error ? 'message error' : 'message'} role={alert ? 'alert' : undefined}>
      <Icon name="alert" size={20} />
      <div className="message-text">{children}</div>
    </div>
  )
}

export default Message
