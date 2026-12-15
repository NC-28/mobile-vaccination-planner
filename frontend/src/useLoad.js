import { useCallback, useEffect, useState } from 'react'

const NOTHING_YET = { data: null, error: null }

// the answer, if there is one and it's for this arg
function answerFor(arg, answer) {
  return answer && answer.arg === arg ? answer : NOTHING_YET
}

// loads what a page shows: calls load(arg) when the page opens, when arg
// changes, and on reload(). load has to be the same function every time.
// loading is true until the latest answer is in, even if there's older data
function useLoad(load, arg) {
  const [answer, setAnswer] = useState(null)
  const [round, setRound] = useState(0)

  useEffect(() => {
    // an answer that comes after a newer request is ignored
    let latest = true
    load(arg).then(
      (data) => latest && setAnswer({ arg, round, data, error: null }),
      // if a reload fails, keep what was there
      (error) => latest && setAnswer((last) => ({
        arg, round, data: answerFor(arg, last).data, error: error.message,
      })),
    )
    return () => { latest = false }
  }, [load, arg, round])

  const reload = useCallback(() => setRound((n) => n + 1), [])
  // until the answer for a new arg comes, there's none
  const { data, error, round: answered } = answerFor(arg, answer)
  return { data, error, loading: answered !== round, reload }
}

export default useLoad
