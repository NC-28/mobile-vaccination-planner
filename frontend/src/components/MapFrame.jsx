// where the lines of the squares meet the edge, from 0 to 1
function ticks(pieces) {
  return [...new Set(pieces.flatMap(({ from, to }) => [from, to]))].filter((at) => at > 0 && at < 1)
}

const percent = (part) => `${part * 100}%`
const middle = ({ from, to }) => percent((from + to) / 2)

// the edge of a map, with the letters and numbers of its squares. across and down have a piece for each
// square, { from, to, text }, as parts of the whole
function MapFrame({ across, down, children }) {
  return (
    <div className="frame">
      {children}
      <svg className="edge" aria-hidden="true">
        {ticks(across).map((at, i) => <line key={i} x1={percent(at)} x2={percent(at)} y2="8" />)}
        {ticks(down).map((at, i) => <line key={i} y1={percent(at)} y2={percent(at)} x2="8" />)}
        {/* the two other sides, counted from the far corner */}
        <svg y="100%">{ticks(across).map((at, i) => <line key={i} x1={percent(at)} x2={percent(at)} y2="-8" />)}</svg>
        <svg x="100%">{ticks(down).map((at, i) => <line key={i} y1={percent(at)} y2={percent(at)} x2="-8" />)}</svg>
        {across.filter(({ text }) => text).map((piece) => (
          <text key={piece.text} x={middle(piece)} y="20">{piece.text}</text>
        ))}
        {down.filter(({ text }) => text).map((piece) => (
          <text key={piece.text} x="15" y={middle(piece)} dy="5">{piece.text}</text>
        ))}
      </svg>
    </div>
  )
}

export default MapFrame
