import { useSyncExternalStore } from 'react'

// who is logged in on this computer: {username, token}, as the API gives it, or
// null for a visitor. it's in the browser's storage, so it stays after a reload
// and is the same in every tab
export const ACCOUNT_KEY = 'account'

// the text in the storage, and what it says. react needs the same object every
// time, until it changes
let saved = null
let account = null
// false if the browser blocks the storage or it's full. then a login lasts until
// the page closes
let canSave = true
// whether the last login ended by itself
let ended = false
const listeners = new Set()

function parse(text) {
  try {
    const { username, token } = JSON.parse(text)
    return username && token ? { username, token } : null
  } catch {
    return null
  }
}

export function getAccount() {
  if (!canSave) {
    return account
  }
  try {
    const text = localStorage.getItem(ACCOUNT_KEY)
    if (text !== saved) {
      saved = text
      account = parse(text)
    }
  } catch {
    canSave = false
  }
  return account
}

// log in, or log out with null. why says if the login ended by itself
export function setAccount(next, why = {}) {
  account = next
  saved = next && JSON.stringify(next)
  ended = why.ended ?? false
  try {
    if (next) {
      localStorage.setItem(ACCOUNT_KEY, saved)
    } else {
      localStorage.removeItem(ACCOUNT_KEY)
    }
    canSave = true
  } catch {
    canSave = false
  }
  listeners.forEach((listener) => listener())
}

function subscribe(listener) {
  listeners.add(listener)
  // only other tabs cause this event
  window.addEventListener('storage', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', listener)
  }
}

// the account, for a component that shows something else once it changes
export function useAccount() {
  return useSyncExternalStore(subscribe, getAccount)
}

// whether to say that the login has ended, until the person logs in again
export function useLoginEnded() {
  return useSyncExternalStore(subscribe, () => ended)
}
