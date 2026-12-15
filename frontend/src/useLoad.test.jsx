import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, test } from 'vitest'
import useLoad from './useLoad.js'

const FIRST = 'first'
const SECOND = 'second'
const REASON = 'no answer'

// a load whose answers the test gives, in any order
function slowLoad() {
  const calls = []
  const load = (arg) => new Promise((resolve, reject) => {
    calls.push({ arg, resolve, reject })
  })
  return { calls, load }
}

// what the hook gives, without reload
function shown({ result }) {
  return { data: result.current.data, error: result.current.error }
}

// some loads, like the form, take no arg
test.each([FIRST, undefined])('gives the data once it comes: %s', async (given) => {
  const { calls, load } = slowLoad()
  const hook = renderHook(() => useLoad(load, given))
  expect(shown(hook)).toEqual({ data: null, error: null })
  expect(hook.result.current.loading).toBe(true)
  expect(calls.map(({ arg }) => arg)).toEqual([given])
  await act(async () => calls[0].resolve(FIRST))
  expect(shown(hook)).toEqual({ data: FIRST, error: null })
})

test.each([FIRST, undefined])('gives the reason when it fails: %s', async (given) => {
  const { calls, load } = slowLoad()
  const hook = renderHook(() => useLoad(load, given))
  await act(async () => calls[0].reject(new Error(REASON)))
  expect(shown(hook)).toEqual({ data: null, error: REASON })
})

test('shows nothing old while the answer for a new arg is on its way', async () => {
  const { calls, load } = slowLoad()
  const hook = renderHook(({ arg }) => useLoad(load, arg), { initialProps: { arg: FIRST } })
  await act(async () => calls[0].resolve(FIRST))
  hook.rerender({ arg: SECOND })
  expect(shown(hook)).toEqual({ data: null, error: null })
  expect(hook.result.current.loading).toBe(true)
})

test('a load that fails does not show the data of another arg', async () => {
  const { calls, load } = slowLoad()
  const hook = renderHook(({ arg }) => useLoad(load, arg), { initialProps: { arg: FIRST } })
  await act(async () => calls[0].resolve(FIRST))
  hook.rerender({ arg: SECOND })
  await act(async () => calls[1].reject(new Error(REASON)))
  expect(shown(hook)).toEqual({ data: null, error: REASON })
})

test.each(['resolve', 'reject'])('ignores an answer that comes too late: %s', async (how) => {
  const { calls, load } = slowLoad()
  const hook = renderHook(({ arg }) => useLoad(load, arg), { initialProps: { arg: FIRST } })
  hook.rerender({ arg: SECOND })
  await act(async () => calls[1].resolve(SECOND))
  await act(async () => calls[0][how](new Error(REASON)))
  expect(shown(hook)).toEqual({ data: SECOND, error: null })
})

test('reload asks again and keeps the old data until then', async () => {
  const { calls, load } = slowLoad()
  const hook = renderHook(() => useLoad(load, FIRST))
  await act(async () => calls[0].resolve(FIRST))
  expect(hook.result.current.loading).toBe(false)
  act(() => hook.result.current.reload())
  await waitFor(() => expect(calls).toHaveLength(2))
  expect(shown(hook)).toEqual({ data: FIRST, error: null })
  expect(hook.result.current.loading).toBe(true)
  await act(async () => calls[1].resolve(SECOND))
  expect(shown(hook)).toEqual({ data: SECOND, error: null })
  expect(hook.result.current.loading).toBe(false)
})

test('a reload that fails keeps the old data and gives the reason', async () => {
  const { calls, load } = slowLoad()
  const hook = renderHook(() => useLoad(load, FIRST))
  await act(async () => calls[0].resolve(FIRST))
  act(() => hook.result.current.reload())
  await act(async () => calls[1].reject(new Error(REASON)))
  expect(shown(hook)).toEqual({ data: FIRST, error: REASON })
  expect(hook.result.current.loading).toBe(false)
})
